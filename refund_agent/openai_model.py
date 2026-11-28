"""OpenAI Responses API adapter for the workshop's three agent actions."""

import json
import os

from openai import APIError, OpenAI

from .agent import ModelError


DEFAULT_MODEL = "gpt-4.1-mini"
INSTRUCTIONS = (
    "You are a refund support agent in a classroom simulation. "
    "Use the order and policy lookup tools before making a recommendation. "
    "Use the age returned by lookup_order and the active window returned by lookup_policy. "
    "An order at the cutoff is eligible. Use the recommend tool to propose approve or deny."
)
TOOLS = [
    {
        "type": "function",
        "name": name,
        "description": description,
        "strict": True,
        "parameters": {
            "type": "object",
            "properties": properties,
            "required": list(properties),
            "additionalProperties": False,
        },
    }
    for name, description, properties in (
        ("lookup_order", "Read the sample order's age.", {}),
        ("lookup_policy", "Read the active refund policy and its version.", {}),
        (
            "recommend",
            "Propose the refund decision using the order and policy observations.",
            {"recommendation": {"type": "string", "enum": ["approve", "deny"]}},
        ),
    )
]
TOOL_NAMES = {tool["name"] for tool in TOOLS}


class OpenAIModel:
    def __init__(self, order_id, client=None, model=None):
        self.name = model or os.getenv("OPENAI_MODEL") or DEFAULT_MODEL
        self.client = client
        self.history = [{"role": "user", "content": f"Can I get a refund for sample order {order_id}?"}]
        self.pending_call = None

    @staticmethod
    def configured_client():
        key = os.getenv("OPENAI_API_KEY", "").strip()
        if not key:
            raise ModelError("missing_api_key")
        return OpenAI(
            api_key=key, base_url="https://api.openai.com/v1", timeout=15, max_retries=0
        )

    def __call__(self, observations, trace_fields):
        if self.client is None:
            self.client = self.configured_client()
        if self.pending_call:
            name, call_id = self.pending_call
            self.history.append({
                "type": "function_call_output",
                "call_id": call_id,
                "output": json.dumps(observations[name]),
            })

        try:
            response = self.client.responses.create(
                model=self.name,
                instructions=INSTRUCTIONS,
                input=self.history,
                tools=TOOLS,
                tool_choice="required",
                parallel_tool_calls=False,
                max_output_tokens=256,
                store=False,
            )
        except APIError as error:
            trace_fields["api_error_type"] = type(error).__name__
            status = getattr(error, "status_code", None)
            if status is not None:
                trace_fields["http_status"] = status
            reason = "openai_auth" if status in (401, 403) else "openai_request_failed"
            raise ModelError(reason) from None

        trace_fields["response_model"] = response.model
        if response.usage:
            trace_fields["input_tokens"] = response.usage.input_tokens
            trace_fields["output_tokens"] = response.usage.output_tokens
        calls = [item for item in response.output if item.type == "function_call"]
        if response.status != "completed" or len(calls) != 1:
            raise ModelError("invalid_model_response")
        call = calls[0]
        if call.name not in TOOL_NAMES:
            raise ModelError("invalid_model_action")
        try:
            arguments = json.loads(call.arguments)
        except (ValueError, TypeError):
            raise ModelError("invalid_model_arguments") from None

        if call.name == "recommend":
            if (
                not isinstance(arguments, dict)
                or arguments.keys() != {"recommendation"}
                or arguments["recommendation"] not in ("approve", "deny")
            ):
                raise ModelError("invalid_model_arguments")
        elif arguments != {}:
            raise ModelError("invalid_model_arguments")

        self.history.append({
            "type": "function_call",
            "name": call.name,
            "call_id": call.call_id,
            "arguments": call.arguments,
        })
        self.pending_call = (call.name, call.call_id)
        return call.name, arguments
