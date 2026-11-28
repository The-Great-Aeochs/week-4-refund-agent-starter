# Start with order 104

Launch `python app.py`, select **Scripted classroom replay** and **Order #104 · Outside window**, and click **Compare runs**. Read the baseline before looking at the fixed panel.

1. Did execution finish? Did the recommendation pass evaluation?
2. What order age did `lookup_order` return?
3. What window did `lookup_policy` return, and what value did the final `model_decision` use?
4. Where would you put the eligibility validation? What should the trace show when it overrides the proposal?

For a text-only reproduction, run `python -m refund_agent run outside-window --profile baseline`. The CLI prints the same fields the Gradio trace panel uses. You can also inspect the [recorded baseline trace](recorded-policy-failure.json).
