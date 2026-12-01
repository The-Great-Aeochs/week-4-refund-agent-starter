# Homework — Evaluate the refund agent

Use what you observed in class or captured in your traces to build a small, repeatable evaluation.

1. **Choose three cases.** Include a normal request, a lookup that times out once, and a lookup that keeps timing out. Write the expected recommendation for each case before running the evaluation. Use the refund policy and your observations to justify each expectation.
2. **Build a command that runs the evaluation.** Run the same cases against Baseline and Fixed with the same model. Report **recommendation accuracy** (correct recommendations divided by cases run) and one metric from the traces, such as **median run time** or **recovery rate after a one-time timeout**. Count manual review as correct when the case expects it.
3. **Share what you learned.** Submit the command, a small Baseline vs. Fixed results table, and one finding tied to a specific trace.

Use [the verification cases](VERIFICATION.md) or [the recorded Qwen trace](trace-record.example.json) if you need a starting point.
