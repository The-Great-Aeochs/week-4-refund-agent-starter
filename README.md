# Refund Agent — Week 4 starter

A working Gradio app for the Week 4 coding class. Submit a sample refund request, follow the agent's model decisions and tool calls, and compare an intentionally faulty baseline with a fixed reference.

**Give your coding agent [BUILD.md](BUILD.md).**

```text
Read BUILD.md and follow it. Ask me which observability backend, stage, and first
feature to work on. Clarify unresolved choices and wait before implementing.
```

## Run

Use Python 3.12. From the repository root:

```sh
python3.12 -m venv .venv
source .venv/bin/activate
python -m pip install -r requirements.lock.txt
cp .env.example .env
python -m refund_agent doctor
python app.py
```

On Windows, use `py -3.12 -m venv .venv`, `.venv\Scripts\activate`, and `copy .env.example .env`. Change `GRADIO_SERVER_PORT` in `.env` if port 7860 is occupied.

Open [the Gradio app](http://127.0.0.1:7860), choose order **104**, and click **Compare runs**. Read the recommendations first, then locate the relevant spans. Each result includes a full trace under its JSON accordion.

## Run with a real model

Set `OPENAI_API_KEY` in your local `.env` and restart the app. Choose **OpenAI · live tool calls**. The default model is `gpt-4.1-mini`, configurable with `OPENAI_MODEL`. Requests go to the OpenAI Responses API and may incur usage charges. The app sends a synthetic order request and synthetic tool results. Keep the key in your local environment.

Start with **order 105** to see the retry. The model chooses when to call the tools and proposes a decision using the evidence. The injected policy timeout is reproducible. On order 104, a live model may correctly recommend denial in both profiles. Compare the actual proposal and the fixed profile's eligibility validation span.

```sh
python -m refund_agent run transient-timeout --profile fixed --model openai
```

## How a request runs

```mermaid
flowchart LR
  A[Gradio refund request] --> B[Bounded agent loop]
  B --> C[Mock order and policy tools]
  C --> B
  B --> D[Model recommendation]
  D --> E[Fixed profile validates eligibility]
  D --> F[Baseline returns proposal]
  E --> G[Evaluation and trace]
  F --> G
```

Both modes use simulated order and policy services. **Scripted classroom replay** reproduces the stale-policy mistake on order 104 and requires no key. **OpenAI live mode** records actual model decisions, latency, and token usage alongside the synthetic tool calls.

- **Stage 1 — observability.** Inspect a failing run and choose vanilla local tracing, LangSmith, Langfuse, or another backend. [Stage 1 start](docs/STAGE-1-START.md) · [Stage 1 skill](skills/stage-1-observability/SKILL.md)
- **Stage 2 — reliability.** Add a bounded retry or validate refund eligibility, then prove the change against the same fixture. [Stage 2 skill](skills/stage-2-reliability/SKILL.md)

Vanilla tracing and both reference fixes ship with the app. Hosted integrations are learner-selected exercises. Traces are held in memory for the current run and only sent elsewhere if a hosted backend is added.

## Verify

```sh
python -m unittest discover -s tests -v
python -m refund_agent run outside-window --profile baseline
python -m refund_agent run outside-window --profile fixed
```

[Verification cases](docs/VERIFICATION.md) · [Instructor plan](docs/TEACHING.md) · [Decision log](DECISIONS.md)
