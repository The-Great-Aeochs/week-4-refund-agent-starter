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

## Use OpenAI or OpenRouter

To use a hosted model, add one of these sets of values to your local `.env`. Replace the placeholder with the key for that provider.

**OpenAI**

```dotenv
MODEL_PROVIDER=openai
OPENAI_API_KEY=your-openai-key
OPENAI_MODEL=gpt-4.1-mini
```

**OpenRouter**

```dotenv
MODEL_PROVIDER=openrouter
OPENROUTER_API_KEY=your-openrouter-key
OPENROUTER_MODEL=openai/gpt-4.1-mini
```

Run `python app.py` after editing `.env`. The **Model** menu starts on your configured provider. You can also use `--model openai` or `--model openrouter` to override the default for a CLI run.

For OpenRouter, choose a model that supports tool calling. The two hosted options send sample order requests and tool results to the selected service and may incur usage charges. Keep your key in the local `.env`. [OpenRouter model information](https://openrouter.ai/openai/gpt-4.1-mini)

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
python -m refund_agent run transient-timeout --profile baseline
python -m refund_agent run transient-timeout --profile fixed
```

[Verification cases](docs/VERIFICATION.md) · [Instructor plan](docs/TEACHING.md) · [Decision log](DECISIONS.md)

## Homework

Use the traces you collected to build a small [evaluation pipeline for the refund agent](docs/HOMEWORK.md).
