# Sunday coding class

## 90-minute plan

| Time | Activity | Evidence to look for |
| --- | --- | --- |
| 0–15 min | Run order #105 with local Qwen. Inspect the baseline before opening the fixed trace. | Qwen requested a policy lookup. The first attempt timed out and the baseline deferred to manual review. |
| 15–30 min | Use the prompt in [README](../README.md) with a coding agent. Choose an observability backend and add or inspect spans for one complete run. | One trace links model decisions, tool calls, and the evaluation. |
| 30–55 min | Reproduce the one-time timeout and implement a bounded retry for the policy read. | Attempt one fails and attempt two succeeds on #105. Order #106 stops after two failed attempts. |
| 55–80 min | Run order #104. Check Qwen's recommendation against the order age and the policy returned by the tools. | The fixed run recommends denial. If Qwen also proposed denial, trace how validation confirms the proposal. |
| 80–90 min | Verify the policy boundary and compare traces. | Day 30 stays eligible, day 31 falls outside the window, and missing policy data leads to manual review. |

Before class, start Ollama, pull the model, and run order #105 once. Use [VERIFICATION.md](VERIFICATION.md) for the scenario checks and the [recorded Qwen trace](trace-record.example.json) when discussing a run together.

For #106, a passing evaluation means the agent correctly deferred when the policy was unavailable. The failed execution and tool spans still show the incident. The simulated service raises a timeout on a read-only policy call. The Fixed run retries that call once after a short delay.

Close by asking each learner to point to the span that shows the effect of their change and name the regression case they would keep.
