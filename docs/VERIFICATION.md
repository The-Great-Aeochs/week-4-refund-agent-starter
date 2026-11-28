# Verify the workshop

Run `python -m unittest discover -s tests -v`, then open the Gradio app and compare the following cases.

| Sample order | Baseline | Fixed |
| --- | --- | --- |
| 104 · 45 days | Completed, wrongly recommends approve, evaluation fails | Completed, recommends deny, evaluation passes |
| 105 · One policy timeout | One failed attempt, manual review | First attempt fails, retry succeeds, recommends approve |
| 106 · Persistent policy timeout | One failed attempt, manual review | Exactly two failed attempts, manual review |
| 101 · Eligible | Approve | Approve |
| 107 · At 30 days | Approve | Approve |
| 108 · At 31 days | Approve | Deny |

For order 104, inspect `lookup_policy`, the last `model_decision`, and `validate_eligibility`. For orders 105 and 106, expand the trace JSON and compare the status and parent ID on each `lookup_policy` attempt. Manual review is the expected result for order 106, so evaluation passes even though execution failed.
