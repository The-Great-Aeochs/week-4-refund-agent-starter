# Coding-agent handoff

Read [README.md](README.md), [AGENTS.md](AGENTS.md), and [DECISIONS.md](DECISIONS.md) first. This is a working Gradio app that runs a refund request through a bounded agent loop, mock tools, a recommendation, and a trace.

## Ask before building

Ask the learner these questions and wait for unresolved answers:

1. **Which observability backend do you want to use?** Offer the built-in local recorder, LangSmith, Langfuse, or another tool the learner names.
2. **Which stage and one feature should we build first?** Start with Stage 1 to instrument or improve trace inspection. Stage 2 covers the policy-lookup retry or the eligibility validation.

For a hosted backend, confirm the project, endpoint or region, and approved synthetic fields before exporting. Explain the tradeoffs briefly. Record the learner's explicit decisions in [DECISIONS.md](DECISIONS.md) and reuse them later. Inspect the code, start the app, and run baseline cases while choices are pending.

## Stage 1 — observe and diagnose

Read [the Stage 1 skill](skills/stage-1-observability/SKILL.md) and reproduce [the first incident](docs/STAGE-1-START.md). Agree on one trace improvement and demonstrate it with order 104 through the same Gradio app.

## Stage 2 — improve reliability

Read [the Stage 2 skill](skills/stage-2-reliability/SKILL.md). Choose either a bounded retry for a read-only policy call or a policy-based validation of the agent's proposed decision. Demonstrate the one agreed feature before starting another.

Use the **Baseline** run for the before comparison and the **Fixed** run to check the expected behavior. Keep both versions available and implement the agreed change in a separate profile or branch. Run the same sample order before and after the change. Use [VERIFICATION.md](docs/VERIFICATION.md) to choose a second case that checks for regressions. Show the learner the result and the trace span that explains it.
