# Verify the workshop

Run `python -m unittest discover -s tests -v`, then open the Gradio app in **Scripted classroom replay** and compare the following cases.

| Sample order | Baseline | Fixed |
| --- | --- | --- |
| 104 · 45 days | Completed, wrongly recommends approve, evaluation fails | Completed, recommends deny, evaluation passes |
| 105 · One policy timeout | One failed attempt, manual review | First attempt fails, retry succeeds, recommends approve |
| 106 · Persistent policy timeout | One failed attempt, manual review | Exactly two failed attempts, manual review |
| 101 · Eligible | Approve | Approve |
| 107 · At 30 days | Approve | Approve |
| 108 · At 31 days | Approve | Deny |

For order 104, inspect `lookup_policy`, the last `model_decision`, and `validate_eligibility`. For orders 105 and 106, expand the trace JSON and compare the status and parent ID on each `lookup_policy` attempt. Manual review is the expected result for order 106, so evaluation passes even though execution failed.

For **Ollama · local Qwen tool calls**, pull the model and repeat orders 104, 105, and 106. Confirm the trace shows actual model responses and token counts. A `queued_tool_call` means the model requested both lookups in one response. The agent executes them in sequence. The baseline proposal on order 104 can vary. The fixed profile validates it when both tools supplied evidence, retries the policy read once for order 105, and defers if both attempts time out on order 106.

The classroom model tag is `qwen3:4b-instruct-2507-q4_K_M`, manifest ID `0edcdef34593`. The comparison runs two agent profiles, so CPU-only inference can take longer than the scripted replay.

[Example trace record](trace-record.example.json) captures an actual local Qwen run for order 105. Inspect the first failed policy attempt, the successful retry, and the model's final recommendation. Gradio displays new runs in the same format under **Fixed trace JSON**.
