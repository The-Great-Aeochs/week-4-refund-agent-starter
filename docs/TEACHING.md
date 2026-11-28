# Sunday coding class

## 90-minute plan

| Time | Activity | Evidence to look for |
| --- | --- | --- |
| 0–15 min | Run order #104 in the baseline. Ask learners why it says approve. | The model used 60 days, the policy allowed 30, and the order was 45 days old. |
| 15–30 min | Use the prompt in [README](../README.md) with a coding agent. Choose an observability backend and add or inspect spans for one complete run. | One trace groups the model decisions, mock tools, and evaluation. |
| 30–55 min | Reproduce the one-time policy timeout. Add a two-attempt limit with a short delay between attempts. | Attempt 1 fails, attempt 2 succeeds, and the run completes. A persistent timeout stops at two attempts. |
| 55–80 min | Revisit order #104. Validate the model's proposal with the order age and the policy returned by the tools. | The model still proposes approval, the final recommendation is deny, and the evaluation passes. |
| 80–90 min | Verify the controls and compare traces. | Eligible orders still pass, the 30-day boundary is inclusive, and missing policy data leads to manual review. |

Run locally before class with `python3 -m unittest discover -s tests -v` and `python app.py`. Use the fixed profile as the reference or fallback during class.

Use **Scripted classroom replay** for the answer key below. With **OpenAI live mode** configured, start with order #105 to demonstrate a reproducible tool timeout under real model calls. Ask students to inspect the real model proposal before comparing it to the fixed recommendation.

## Demo answer key

| Scenario | Baseline | Fixed |
| --- | --- | --- |
| #104, 45 days old | Completed, approves, evaluation fails | Completed, denies after validation, evaluation passes |
| #105, 10 days old, first policy call times out | Failed, one attempt, manual review, evaluation fails | Completed, timeout then success, approves, evaluation passes |
| #106, 10 days old, policy stays unavailable | Failed, one attempt, manual review, evaluation passes | Failed, two attempts, manual review, evaluation passes |
| #101, 10 days old | Approves | Approves |
| #107, 30 days old | Approves | Approves |
| #108, 31 days old | Approves | Denies |

For #106, a passing evaluation means the agent correctly deferred the decision when the policy was unavailable. The failed execution and child spans still show the incident. The timeout is injected at the mock service boundary as a client timeout exception. The reference uses fixed backoff for repeatability, and retries only the read-only policy call.

Close by asking each learner to point to the evidence for their fix in the trace and name the regression case they would keep.
