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

The model is scripted and chooses actions from tool observations. The order and policy services are simulated. The agent returns a recommendation using synthetic data, so the failure is reproducible and the local app requires no account, model download, or API key.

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
