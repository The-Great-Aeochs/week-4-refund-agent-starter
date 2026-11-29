# Start with order 105

Launch `python app.py` with [local Qwen or a configured hosted model](../README.md). Select **Order #105 · One policy timeout** and click **Compare runs**.

1. Which model action led to the policy lookup?
2. What error appears on the first lookup attempt? What did the baseline do next?
3. In the fixed run, find the retry delay and the second attempt. What policy data did Qwen receive after the retry?
4. Find Qwen's recommendation and the eligibility check. How do the trace and evaluation explain the difference between the two runs?

To inspect the same fields in the terminal, run `python -m refund_agent run transient-timeout --profile fixed`. The [recorded Qwen trace](trace-record.example.json) shows what a successful retry looks like.
