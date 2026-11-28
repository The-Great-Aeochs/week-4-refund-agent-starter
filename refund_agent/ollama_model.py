"""Run the workshop's tool loop with a local Ollama model."""

import json
import os

import httpx

from .agent import ModelError
from .model_tools import FUNCTIONS, validate_arguments


DEFAULT_MODEL = "qwen3:4b-instruct-2507-q4_K_M"
CHAT_URL = "http://127.0.0.1:11434/api/chat"
OLLAMA_FUNCTIONS = [
    {
        **function,
        "parameters": {
            "type": "object",
            "properties": {"order_id": {"type": "string", "description": "The sample order number."}},
            "required": ["order_id"],
            "additionalProperties": False,
        },
    }
    for function in FUNCTIONS
    if function["name"] != "recommend"
]
RECOMMENDATION_SCHEMA = next(
    function["parameters"] for function in FUNCTIONS if function["name"] == "recommend"
)
LOOKUP_INSTRUCTIONS = (
    "You are a refund support agent in a classroom simulation. "
    "Call the available order and policy tools and wait for their results."
)
DECISION_INSTRUCTIONS = (
    "Recommend a decision for the sample refund using the tool results. "
    "Compare the order age in days with the refund window in days. "
    "Recommend approve if the age is within the window, including the cutoff day. "
    "Otherwise recommend deny. Return your decision in the recommendation field."
)


class OllamaModel:
    def __init__(self, order_id, client=None, model=None):
        self.order_id = str(order_id)
        self.name = model or os.getenv("OLLAMA_MODEL") or DEFAULT_MODEL
        self.client = client
        self.history = [
            {"role": "system", "content": LOOKUP_INSTRUCTIONS},
            {"role": "user", "content": f"Can I get a refund for sample order {order_id}?"},
        ]
        self.queued_calls = []
        self.awaiting_results = []

    def __call__(self, observations, trace_fields):
        if self.queued_calls:
            trace_fields["queued_tool_call"] = True
            return self.queued_calls.pop(0)

        for name in self.awaiting_results:
            self.history.append({
                "role": "tool",
                "tool_name": name,
                "content": json.dumps(observations[name]),
            })
        self.awaiting_results = []

        functions = [function for function in OLLAMA_FUNCTIONS if function["name"] not in observations]
        messages = self.history
        if not functions:
            messages = [{"role": "system", "content": DECISION_INSTRUCTIONS}, *messages[1:]]
        request = {
            "model": self.name,
            "messages": messages,
            "stream": False,
            "think": False,
            "options": {"temperature": 0, "num_ctx": 2048, "num_predict": 128},
        }
        if functions:
            request["tools"] = [{"type": "function", "function": function} for function in functions]
        else:
            request["format"] = RECOMMENDATION_SCHEMA
        try:
            if self.client is None:
                response = httpx.post(CHAT_URL, json=request, timeout=90, trust_env=False)
            else:
                response = self.client.post(CHAT_URL, json=request)
            response.raise_for_status()
        except httpx.HTTPStatusError as error:
            trace_fields["http_status"] = error.response.status_code
            reason = "ollama_model_missing" if error.response.status_code == 404 else "ollama_request_failed"
            raise ModelError(reason) from None
        except httpx.RequestError as error:
            trace_fields["api_error_type"] = type(error).__name__
            raise ModelError("ollama_unavailable") from None

        try:
            data = response.json()
            trace_fields["response_model"] = data.get("model", self.name)
            trace_fields["input_tokens"] = data.get("prompt_eval_count", 0)
            trace_fields["output_tokens"] = data.get("eval_count", 0)
            trace_fields["done_reason"] = data.get("done_reason", "")
            message = data["message"]
            if not data["done"]:
                raise ModelError("invalid_model_response")
            if not functions:
                arguments = json.loads(message["content"])
                validate_arguments("recommend", arguments)
                return "recommend", arguments
            calls = message.get("tool_calls") or []
            if not calls:
                raise ModelError("invalid_model_response")
            actions = [
                (item["function"]["name"], item["function"]["arguments"])
                for item in calls
            ]
        except (AttributeError, KeyError, TypeError, ValueError):
            raise ModelError("invalid_model_response") from None

        available = {function["name"] for function in functions}
        for name, arguments in actions:
            if not isinstance(name, str) or name not in available:
                raise ModelError("invalid_model_action")
            if (
                not isinstance(arguments, dict)
                or set(arguments) - {"order_id"}
                or str(arguments.get("order_id", self.order_id)) != self.order_id
            ):
                trace_fields["invalid_tool"] = name
                raise ModelError("invalid_model_arguments")
            available.remove(name)

        self.awaiting_results = [name for name, _ in actions]
        self.queued_calls = actions[1:]
        trace_fields["tool_calls"] = self.awaiting_results
        self.history.append(message)
        return actions[0]
