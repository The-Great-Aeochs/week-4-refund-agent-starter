import json
import unittest

import httpx

from refund_agent.agent import run_agent
from refund_agent.ollama_model import OllamaModel


class OllamaIntegration(unittest.TestCase):
    def test_batches_tool_calls_and_sends_evidence_to_the_model(self):
        requests = []

        def respond(request):
            self.assertEqual(request.url.host, "127.0.0.1")
            self.assertNotIn("Authorization", request.headers)
            requests.append(json.loads(request.content))
            lookup = len(requests) == 1
            calls = [("lookup_order", {"order_id": "104"}), ("lookup_policy", {"order_id": "104"})]
            return httpx.Response(200, json={
                "model": "qwen3:4b-instruct-2507-q4_K_M",
                "done": True,
                "message": {
                    "role": "assistant",
                    "content": "" if lookup else '{"recommendation":"approve"}',
                    "tool_calls": [
                        {"function": {"name": name, "arguments": arguments}}
                        for name, arguments in calls
                    ] if lookup else [],
                },
                "prompt_eval_count": 150,
                "eval_count": 15,
            })

        with httpx.Client(transport=httpx.MockTransport(respond)) as client:
            run = run_agent("outside-window", "fixed", OllamaModel(104, client=client))
        self.assertEqual(run["recommendation"], "deny")
        self.assertEqual(run["model_recommendation"], "approve")
        self.assertEqual(len(requests), 2)
        self.assertEqual(
            [tool["function"]["name"] for tool in requests[0]["tools"]],
            ["lookup_order", "lookup_policy"],
        )
        for tool in requests[0]["tools"]:
            self.assertEqual(tool["function"]["parameters"]["required"], ["order_id"])
        self.assertNotIn("tools", requests[1])
        self.assertEqual(requests[1]["format"]["properties"]["recommendation"]["enum"], ["approve", "deny"])
        outputs = [message for message in requests[1]["messages"] if message["role"] == "tool"]
        self.assertEqual([message["tool_name"] for message in outputs], ["lookup_order", "lookup_policy"])
        self.assertEqual(json.loads(outputs[0]["content"])["age_days"], 45)
        self.assertEqual(json.loads(outputs[1]["content"])["window_days"], 30)
        decisions = [span["attributes"] for span in run["spans"] if span["name"] == "model_decision"]
        self.assertTrue(decisions[1]["queued_tool_call"])
        self.assertEqual(decisions[2]["input_tokens"], 150)

    def test_missing_model_reports_failure_without_scripted_fallback(self):
        def respond(request):
            return httpx.Response(404, json={"error": "model not found"})

        with httpx.Client(transport=httpx.MockTransport(respond)) as client:
            run = run_agent("outside-window", "fixed", OllamaModel(104, client=client))
        self.assertEqual(run["stop_reason"], "ollama_model_missing")
        self.assertEqual(run["recommendation"], "review")
        self.assertFalse(run["evaluation"]["passed"])
        self.assertEqual(len([span for span in run["spans"] if span["name"] == "lookup_order"]), 0)
