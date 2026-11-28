"""Run a bounded, tool-calling refund agent against synthetic services."""

from dataclasses import asdict, dataclass
from time import sleep

from .tracing import Trace


@dataclass(frozen=True)
class Scenario:
    order_id: int
    age_days: int
    policy_timeouts: int
    expected: str


SCENARIOS = {
    "eligible": Scenario(101, 10, 0, "approve"),
    "outside-window": Scenario(104, 45, 0, "deny"),
    "transient-timeout": Scenario(105, 10, 1, "approve"),
    "persistent-timeout": Scenario(106, 10, 2, "review"),
    "at-cutoff": Scenario(107, 30, 0, "approve"),
    "just-outside": Scenario(108, 31, 0, "deny"),
}
PROFILES = ("baseline", "fixed")
POLICY = {"version": "refund-policy-v1", "window_days": 30}
MAX_MODEL_STEPS = 3
BACKOFF_SECONDS = 0.025


class ModelError(Exception):
    """A safe stop reason for failures in the model step."""


class MockTools:
    def __init__(self, scenario):
        self.scenario = scenario

    def lookup_order(self):
        sleep(0.015)
        return {"order_id": self.scenario.order_id, "age_days": self.scenario.age_days}

    def lookup_policy(self, attempt):
        sleep(0.025)
        if attempt <= self.scenario.policy_timeouts:
            # Simulate a downstream client reporting a timeout. No network is used.
            raise TimeoutError("Mock policy service timed out")
        return POLICY.copy()


def scripted_model(observations, _trace_fields):
    """Choose an action from the observations so every class sees the same bug."""
    if "lookup_order" not in observations:
        return "lookup_order", {}
    if "lookup_policy" not in observations:
        return "lookup_policy", {}

    order = observations["lookup_order"]
    policy = observations["lookup_policy"]
    # Deliberate bug: the model remembers a stale 60-day rule.
    window_days_used = 60
    proposed = "approve" if order["age_days"] <= window_days_used else "deny"
    return "recommend", {
        "recommendation": proposed,
        "window_days_used": window_days_used,
        "policy_version_seen": policy["version"],
    }


def lookup_policy(tools, trace, max_attempts):
    with trace.span("policy_lookup", max_attempts=max_attempts):
        for attempt in range(1, max_attempts + 1):
            try:
                with trace.span("lookup_policy", attempt=attempt) as fields:
                    result = tools.lookup_policy(attempt)
                    fields.update(result)
                    return result
            except TimeoutError:
                if attempt == max_attempts:
                    raise
                with trace.span("retry_backoff", next_attempt=attempt + 1):
                    sleep(BACKOFF_SECONDS)


def validate_recommendation(proposal, observations, trace):
    order = observations["lookup_order"]
    policy = observations["lookup_policy"]
    with trace.span("validate_eligibility", policy_version=policy["version"]) as fields:
        allowed = order["age_days"] <= policy["window_days"]
        verified = "approve" if allowed else "deny"
        fields.update(
            proposed=proposal,
            verified=verified,
            age_days=order["age_days"],
            window_days=policy["window_days"],
            overrode_proposal=proposal != verified,
        )
        return verified


def run_agent(scenario_name, profile, model=None):
    if scenario_name not in SCENARIOS or profile not in PROFILES:
        raise ValueError("Choose a valid scenario and profile.")

    scenario = SCENARIOS[scenario_name]
    model_name = model.name if model is not None else "scripted-refund-v1"
    decide = model if model is not None else scripted_model
    tools = MockTools(scenario)
    trace = Trace()
    observations = {}
    recommendation = "review"
    proposal = None
    execution_status = "completed"
    stop_reason = "finished"
    max_attempts = 2 if profile == "fixed" else 1

    with trace.span("refund_agent", scenario=scenario_name, profile=profile, model=model_name) as root:
        try:
            for step in range(1, MAX_MODEL_STEPS + 1):
                with trace.span("model_decision", model=model_name, step=step) as fields:
                    action, details = decide(observations, fields)
                    fields.update(action=action, **details)
                    if action in observations:
                        raise ModelError("repeated_tool_call")
                    if action == "recommend" and observations.keys() != {"lookup_order", "lookup_policy"}:
                        raise ModelError("missing_tool_evidence")

                if action == "lookup_order":
                    with trace.span("lookup_order") as fields:
                        observations[action] = tools.lookup_order()
                        fields.update(observations[action])
                elif action == "lookup_policy":
                    observations[action] = lookup_policy(tools, trace, max_attempts)
                elif action == "recommend":
                    proposal = details["recommendation"]
                    recommendation = (
                        validate_recommendation(proposal, observations, trace)
                        if profile == "fixed"
                        else proposal
                    )
                    break
                else:
                    raise RuntimeError(f"Unsupported agent action: {action}")
            else:
                execution_status = "failed"
                stop_reason = "step_limit"
        except TimeoutError:
            execution_status = "failed"
            stop_reason = "policy_timeout"
        except ModelError as error:
            execution_status = "failed"
            stop_reason = str(error)

        passed = recommendation == scenario.expected and stop_reason in ("finished", "policy_timeout")
        with trace.span("evaluate_recommendation") as fields:
            fields.update(expected=scenario.expected, actual=recommendation, passed=passed)

        # The root span records execution failure, independently of evaluation.
        root.update(execution_status=execution_status, stop_reason=stop_reason, evaluation_passed=passed)

    if execution_status == "failed":
        trace.spans[0].status = "error"

    outcome = "deferred" if recommendation == "review" else ("correct" if passed else "incorrect")
    return {
        "trace_id": trace.id,
        "scenario": scenario_name,
        "profile": profile,
        "order_id": scenario.order_id,
        "model": model_name,
        "execution_status": execution_status,
        "task_outcome": outcome,
        "stop_reason": stop_reason,
        "model_recommendation": proposal,
        "recommendation": recommendation,
        "evaluation": {"expected": scenario.expected, "passed": passed},
        "spans": [asdict(span) for span in trace.spans],
    }
