# Refund Agent — Week 4 starter

Submit a sample refund request in Gradio and compare two runs side by side. The trace shows which tools the agent called, what they returned, and how the final recommendation was checked.

**Give your coding agent [BUILD.md](BUILD.md).**

```text
Read BUILD.md and follow it. Ask me which observability backend, stage, and first
feature to work on. Clarify unresolved choices and wait before implementing.
```

## Set up

Use Python 3.12. From the repository root:

```sh
python3.12 -m venv .venv
source .venv/bin/activate
python -m pip install -r requirements.lock.txt
cp .env.example .env
python -m refund_agent doctor
```

On Windows, use `py -3.12 -m venv .venv`, `.venv\Scripts\activate`, and `copy .env.example .env`. Change `GRADIO_SERVER_PORT` in `.env` if port 7860 is occupied.

## Run Qwen locally

Install [Ollama](https://ollama.com/download) and make sure its local server is running. If your installation does not start the server automatically, run `ollama serve` in a separate terminal. Download the model once:

```sh
ollama pull qwen3:4b-instruct-2507-q4_K_M
```

Qwen3-4B is an Apache 2.0 model with native tool calling. This quantized download is about 2.5 GB. Gradio defaults to **Ollama · local Qwen tool calls**. The agent sends its synthetic order and tool results to Ollama at `127.0.0.1:11434`. After the model is installed, the lab runs locally without an API key. [Model card](https://ollama.com/library/qwen3:4b-instruct-2507-q4_K_M)

```sh
python app.py
```

Open [the Gradio app](http://127.0.0.1:7860), select **order 105**, and click **Compare runs**. The baseline stops after the simulated timeout. The fixed version retries the policy lookup. Expand a span to see what happened, or open either **trace JSON** panel for the full record.

Qwen calls the lookup tools natively. Once both results are available, Ollama constrains the shape of Qwen's proposed decision to a JSON object with an `approve` or `deny` value. The fixed profile independently checks that value against the real tool results. [Ollama structured outputs](https://docs.ollama.com/capabilities/structured-outputs)

```sh
python -m refund_agent run transient-timeout --profile fixed --model ollama
```

## Try the offline demo

Run `python app.py` and choose **Offline demo** in the **Model** menu. It uses preset model responses and needs no model download or API key. On **order 104**, the baseline uses an outdated refund window and recommends approval. The fixed version checks the current policy and recommends denial. When you run Qwen on the same order, it may recommend denial in both versions.

## Use OpenAI as the model

Set `OPENAI_API_KEY` in your local `.env`, restart the app, and select **OpenAI · live tool calls**. You can set the model with `OPENAI_MODEL`. API requests may incur usage charges.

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

All modes use sample orders and a simulated policy service. The baseline makes one policy lookup attempt and returns the model's proposal when it has both tool results. The fixed version retries a timed-out lookup once and checks the final recommendation against policy.

## Choose a workshop stage

- **Stage 1 — observability.** Inspect a failing run and choose built-in local tracing, LangSmith, Langfuse, or another backend. [Stage 1 start](docs/STAGE-1-START.md) · [Stage 1 skill](skills/stage-1-observability/SKILL.md)
- **Stage 2 — reliability.** Implement one retry or refund eligibility improvement, then run the same sample order before and after your change. [Stage 2 skill](skills/stage-2-reliability/SKILL.md)

The app includes local tracing and a **Fixed** version you can use to check your work. Hosted tracing integrations are optional exercises.

## Verify

```sh
python -m unittest discover -s tests -v
python -m refund_agent run outside-window --profile baseline
python -m refund_agent run outside-window --profile fixed
```

[Verification cases](docs/VERIFICATION.md) · [Instructor plan](docs/TEACHING.md) · [Decision log](DECISIONS.md)
