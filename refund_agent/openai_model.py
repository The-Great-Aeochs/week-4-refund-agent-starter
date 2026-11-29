"""Responses API adapters for the workshop's three agent actions."""

import json
import os

from openai import APIError, Omit, OpenAI

from .agent import ModelError
from .model_tools import FUNCTIONS, INSTRUCTIONS, validate_arguments


TOOLS = [{"type": "function", "strict": True, **function} for function in FUNCTIONS]


class OpenAIModel:
    provider = "openai"
    key_env = "OPENAI_API_KEY"
    model_env = "OPENAI_MODEL"
    default_model = "gpt-4.1-mini"
    base_url = "https://api.openai.com/v1"
    client_options = {}
    request_options = {}

    def __init__(self, order_id, client=None, model=None):
        self.name = model or os.getenv(self.model_env, "").strip() or self.default_model
        self.client = client
        self.history = [{"role": "user", "content": f"Can I get a refund for sample order {order_id}?"}]
        self.pending_call = None

    def configured_client(self):
        key = os.getenv(self.key_env, "").strip()
        if not key:
            raise ModelError("missing_api_key")
        return OpenAI(
            api_key=key, base_url=self.base_url, timeout=15, max_retries=0,
            **self.client_options,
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
                **self.request_options,
            )
        except APIError as error:
            trace_fields["api_error_type"] = type(error).__name__
            status = getattr(error, "status_code", None)
            if status is not None:
                trace_fields["http_status"] = status
            reason = "auth" if status in (401, 403) else "request_failed"
            reason = f"{self.provider}_{reason}"
            raise ModelError(reason) from None

        trace_fields["response_model"] = response.model
        if response.usage:
            trace_fields["input_tokens"] = response.usage.input_tokens
            trace_fields["output_tokens"] = response.usage.output_tokens
        if response.status != "completed":
            raise ModelError("invalid_model_response")
        calls = [item for item in (response.output or []) if item.type == "function_call"]
        if len(calls) != 1:
            raise ModelError("invalid_model_response")
        call = calls[0]
        try:
            arguments = json.loads(call.arguments)
        except (ValueError, TypeError):
            raise ModelError("invalid_model_arguments") from None

        validate_arguments(call.name, arguments)

        self.history.append({
            "type": "function_call",
            "name": call.name,
            "call_id": call.call_id,
            "arguments": call.arguments,
        })
        self.pending_call = (call.name, call.call_id)
        return call.name, arguments


class OpenRouterModel(OpenAIModel):
    provider = "openrouter"
    key_env = "OPENROUTER_API_KEY"
    model_env = "OPENROUTER_MODEL"
    default_model = "openai/gpt-4.1-mini"
    base_url = "https://openrouter.ai/api/v1"
    # OpenAI-specific organization and project settings are not used by OpenRouter.
    client_options = {"default_headers": {"OpenAI-Organization": Omit(), "OpenAI-Project": Omit()}}
    request_options = {"extra_body": {"provider": {"require_parameters": True}}}
