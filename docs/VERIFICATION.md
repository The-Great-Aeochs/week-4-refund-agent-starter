# Verify the workshop

Run `python -m unittest discover -s tests -v` for the automated checks. Start Ollama, open Gradio, and choose **Ollama · local Qwen tool calls** for the comparisons below.

| Sample order | What to check |
| --- | --- |
| 105 · One policy timeout | The baseline stops after one attempt and defers to manual review. The fixed run retries once, receives the policy, and recommends approval. |
| 106 · Persistent timeout | The baseline stops after one failed attempt. The fixed run stops after two. Both defer to manual review. |
| 104 · 45 days old | The fixed run checks the proposal against the 30-day window and recommends denial. Qwen can also recommend denial in the baseline. |
| 101 · 10 days old | The fixed run approves an eligible order. |
| 107 · At 30 days | The fixed run includes day 30 in the refund window. |
| 108 · At 31 days | The fixed run recommends denial. |

For orders 105 and 106, compare the status and parent ID of each `lookup_policy` attempt. For order 104, inspect `lookup_order`, `lookup_policy`, the final `model_decision`, and `validate_eligibility`. Manual review is expected on order 106, so evaluation passes even though execution failed.

Model spans report the actual model and token usage. A span with `queued_tool_call` means Qwen requested both lookups in one response. The agent executes them in sequence.

The classroom model tag is `qwen3:4b-instruct-2507-q4_K_M`, manifest ID `0edcdef34593`. CPU-only inference may take a few minutes for a side-by-side comparison.

[Example trace record](trace-record.example.json) captures a local Qwen run for order 105. Gradio displays new runs in the same format under **Fixed trace JSON**.
