import json
import unittest
from functools import partial
from unittest.mock import patch

import httpx
from openai import OpenAI

from app import compare_runs
from refund_agent.agent import run_agent
from refund_agent.openai_model import OpenAIModel, OpenRouterModel


class ResponsesIntegration(unittest.TestCase):
    def run_with_simulated_responses(self, scenario, profile, calls, model_class=OpenAIModel):
        requests = []

        def respond(request):
            if model_class is OpenRouterModel:
                self.assertEqual(str(request.url), "https://openrouter.ai/api/v1/responses")
                self.assertEqual(request.headers["Authorization"], "Bearer router-test-key")
                self.assertNotIn("OpenAI-Organization", request.headers)
                self.assertNotIn("OpenAI-Project", request.headers)
            requests.append(json.loads(request.content))
            step = len(requests) - 1
            name, arguments = calls[step]
            return httpx.Response(200, json={
                "id": f"resp_{step}",
                "object": "response",
                "created_at": 0,
                "model": "gpt-4.1-mini-fixture",
                "status": "completed",
                "output": [{
                    "type": "function_call",
                    "id": f"fc_{step}",
                    "call_id": f"call_{step}",
                    "status": "completed",
                    "name": name,
                    "arguments": json.dumps(arguments),
                }],
                "usage": {
                    "input_tokens": 50,
                    "input_tokens_details": {"cached_tokens": 0},
                    "output_tokens": 10,
                    "output_tokens_details": {"reasoning_tokens": 0},
                    "total_tokens": 60,
                },
            })

        settings = {
            "OPENAI_API_KEY": "openai-test-key",
            "OPENAI_MODEL": "gpt-4.1-mini",
            "OPENAI_ORG_ID": "test-organization",
            "OPENAI_PROJECT_ID": "test-project",
            "OPENROUTER_API_KEY": "router-test-key",
            "OPENROUTER_MODEL": "openai/gpt-4.1-mini",
        }
        with httpx.Client(transport=httpx.MockTransport(respond)) as http_client:
            with patch.dict("os.environ", settings), patch(
                "refund_agent.openai_model.OpenAI", side_effect=partial(OpenAI, http_client=http_client)
            ):
                result = run_agent(scenario, profile, model_class(104))
        return result, requests

    def test_tool_outputs_flow_to_the_model_and_validation_can_override_it(self):
        result, requests = self.run_with_simulated_responses("outside-window", "fixed", [
            ("lookup_policy", {}),
            ("lookup_order", {}),
            ("recommend", {"recommendation": "approve"}),
        ])
        self.assertEqual(result["model_recommendation"], "approve")
        self.assertEqual(result["recommendation"], "deny")
        self.assertEqual(len(requests), 3)
        self.assertTrue(all(not request["store"] for request in requests))
        evidence = [item for item in requests[-1]["input"] if item.get("type") == "function_call_output"]
        self.assertEqual([item["call_id"] for item in evidence], ["call_0", "call_1"])
        self.assertEqual(json.loads(evidence[0]["output"])["window_days"], 30)
        self.assertEqual(json.loads(evidence[1]["output"])["age_days"], 45)
        model_spans = [span for span in result["spans"] if span["name"] == "model_decision"]
        self.assertEqual(model_spans[-1]["attributes"]["input_tokens"], 50)
        self.assertEqual(model_spans[-1]["attributes"]["response_model"], "gpt-4.1-mini-fixture")

    def test_tool_retries_are_bounded_before_returning_to_the_model(self):
        calls = [
            ("lookup_policy", {}),
            ("lookup_order", {}),
            ("recommend", {"recommendation": "approve"}),
        ]
        for scenario, profile, attempts, stop, request_count in (
            ("transient-timeout", "baseline", ["error"], "policy_timeout", 1),
            ("transient-timeout", "fixed", ["error", "ok"], "finished", 3),
            ("persistent-timeout", "fixed", ["error", "error"], "policy_timeout", 1),
        ):
            with self.subTest(scenario=scenario, profile=profile):
                result, requests = self.run_with_simulated_responses(scenario, profile, calls)
                policy = [span["status"] for span in result["spans"] if span["name"] == "lookup_policy"]
                self.assertEqual(policy, attempts)
                self.assertEqual(result["stop_reason"], stop)
                self.assertEqual(len(requests), request_count)

    def test_early_recommendation_fails_closed(self):
        result, requests = self.run_with_simulated_responses(
            "persistent-timeout", "fixed", [("recommend", {"recommendation": "approve"})]
        )
        self.assertEqual(len(requests), 1)
        self.assertEqual(result["recommendation"], "review")
        self.assertEqual(result["stop_reason"], "missing_tool_evidence")
        self.assertFalse(result["evaluation"]["passed"])

    def test_live_mode_requires_a_configured_key(self):
        with patch.dict("os.environ", {"OPENAI_API_KEY": ""}):
            result = compare_runs("Can I get a refund for order 104?", "openai")
        self.assertIn("OPENAI_API_KEY", result[0])
        self.assertIsNone(result[6])

    def test_openrouter_uses_its_own_settings_and_completes_the_tool_loop(self):
        result, requests = self.run_with_simulated_responses("outside-window", "fixed", [
            ("lookup_order", {}),
            ("lookup_policy", {}),
            ("recommend", {"recommendation": "deny"}),
        ], model_class=OpenRouterModel)
        self.assertEqual(result["model"], "openai/gpt-4.1-mini")
        self.assertTrue(result["evaluation"]["passed"])
        self.assertEqual(len(requests), 3)
        self.assertTrue(all(request["provider"]["require_parameters"] for request in requests))
        self.assertEqual(requests[-1]["input"][-1]["type"], "function_call_output")

    def test_openrouter_does_not_use_an_openai_key(self):
        with patch.dict("os.environ", {"OPENAI_API_KEY": "openai-test-key", "OPENROUTER_API_KEY": ""}):
            result = compare_runs("Can I get a refund for order 104?", "openrouter")
        self.assertIn("OPENROUTER_API_KEY", result[0])
        self.assertIsNone(result[6])
