---
name: stage-1-observability
description: Diagnose the refund agent and instrument one run in the learner's chosen observability backend.
---

Reproduce [order 104](../../docs/STAGE-1-START.md) in Gradio. Ask which backend to integrate and what one feature to demonstrate. For a hosted choice, confirm the project and approved synthetic fields with the learner before exporting.

- **Vanilla local.** Extend the existing recorder in `refund_agent/tracing.py` and add or expose fields in the Gradio trace inspector. A small first feature is displaying policy version and retry count next to the run summary.
- **LangSmith.** Use manual `trace` contexts or `@traceable` with nested runs. Keep a handled timeout visible on its child run. Verify that traces are delivered before a short-lived CLI run exits. [Official instrumentation guide](https://docs.langchain.com/langsmith/annotate-code)
- **Langfuse.** Nest `start_as_current_observation()` contexts, use separate observations for policy attempts, and flush the client at the end of short CLI runs. [Official instrumentation guide](https://langfuse.com/docs/observability/sdk/instrumentation)
- **Other backend.** Confirm how it represents a run, nested spans, errors, and evaluation before integrating it.

Verify a root run and child spans for model actions, order lookup, policy lookup, and evaluation. Show the failed policy attempt when the timeout fixture runs. Keep execution status and evaluation separate. Use the provider's actual UI for hosted verification.
