"""Launch the Week 4 refund agent and its Gradio trace inspector."""

import argparse
import json
import os
import re
from html import escape
from pathlib import Path

import gradio as gr

from refund_agent.agent import SCENARIOS, run_agent
from refund_agent.providers import MODELS, default_model_provider, load_settings


SCENARIOS_BY_ORDER = {str(scenario.order_id): name for name, scenario in SCENARIOS.items()}
ORDER_NUMBER = re.compile(r"(?<!\w)(\d+)(?!\w)")
STYLESHEET = Path(__file__).with_name("refund_agent") / "workshop.css"
SCENARIO_LABELS = {
    "eligible": "Eligible order",
    "outside-window": "Outside the refund window",
    "transient-timeout": "One policy timeout",
    "persistent-timeout": "Repeated policy timeouts",
    "at-cutoff": "At the 30-day cutoff",
    "just-outside": "One day past the cutoff",
}


def scenario_for_question(question):
    order_numbers = ORDER_NUMBER.findall(question or "")
    if len(order_numbers) != 1 or order_numbers[0] not in SCENARIOS_BY_ORDER:
        raise ValueError("Enter one sample order number, or choose an example below.")
    return SCENARIOS_BY_ORDER[order_numbers[0]]


def describe(run):
    evaluation = "Pass" if run["evaluation"]["passed"] else "Fail"
    proposal = run["model_recommendation"] or "None"
    return (
        f"**Recommendation:** {run['recommendation']}  ·  **Evaluation:** {evaluation}\n\n"
        f"**Execution:** {run['execution_status']}  ·  **Task outcome:** {run['task_outcome']}\n\n"
        f"**Model proposal:** {proposal}  ·  **Expected:** {run['evaluation']['expected']}\n\n"
        f"**Model:** {run['model']}\n\n"
        f"**Stop reason:** {run['stop_reason'].replace('_', ' ')}"
    )


def format_trace_time(milliseconds):
    if milliseconds >= 1000:
        return f"{milliseconds / 1000:.1f} s"
    return f"{milliseconds:g} ms"


def trace_details(run):
    rows = []
    depths = {}
    for span in run["spans"]:
        depth = depths.get(span["parent_id"], -1) + 1
        depths[span["id"]] = depth
        status = "Error" if span["status"] == "error" else "OK"
        timing = format_trace_time(span["duration_ms"])
        offset = format_trace_time(span["start_ms"])
        details = escape(json.dumps(span["attributes"], indent=2))
        rows.append(
            f'<details class="trace-span" style="--span-depth: {depth}">'
            '<summary class="trace-row">'
            f'<code class="trace-name">{escape(span["name"])}</code>'
            f'<span class="trace-duration" title="Duration: {span["duration_ms"]:g} ms">{timing}</span>'
            f'<span class="trace-status trace-status-{status.lower()}">{status}</span>'
            '</summary>'
            f'<div class="trace-offset">Start +{offset}</div><pre>{details}</pre>'
            '</details>'
        )
    return '<div class="trace-list">' + "".join(rows) + "</div>"


def compare_runs(question, model_mode="ollama"):
    try:
        scenario = scenario_for_question(question)
    except ValueError as error:
        return (str(error), "", "", None, "", "", None)

    model_class = MODELS.get(model_mode)
    if model_class is None:
        return ("Choose a model mode.", "", "", None, "", "", None)
    key_env = getattr(model_class, "key_env", None)
    if key_env and not os.getenv(key_env, "").strip():
        message = f"Set {key_env} in the local .env and restart the app."
        return (message, "", "", None, "", "", None)

    order_id = SCENARIOS[scenario].order_id
    baseline = run_agent(scenario, "baseline", model_class(order_id))
    fixed = run_agent(scenario, "fixed", model_class(order_id))
    heading = f"Order #{order_id} · {SCENARIO_LABELS[scenario]}"
    if baseline["stop_reason"] in ("ollama_unavailable", "ollama_model_missing"):
        heading += " — start Ollama and check that the configured model is installed."
    return (
        heading,
        describe(baseline), trace_details(baseline), baseline,
        describe(fixed), trace_details(fixed), fixed,
    )


def create_app():
    with gr.Blocks(title="Refund Agent Workshop", analytics_enabled=False) as demo:
        gr.Markdown(
            "# Refund Agent Workshop\n"
            "Compare how a refund agent handles the same request before and after a fix.",
            elem_classes=["workshop-header"],
        )
        with gr.Row(elem_classes=["workshop-layout"]):
            with gr.Column(scale=1, min_width=260, elem_classes=["request-panel"]):
                gr.Markdown("## Request")
                examples = gr.Dropdown(
                    choices=[
                        (
                            f"Order #{case.order_id} · {SCENARIO_LABELS[name]}",
                            f"Can I get a refund for order {case.order_id}?",
                        )
                        for name, case in SCENARIOS.items()
                    ],
                    label="Sample requests",
                    elem_id="sample-requests",
                    value="Can I get a refund for order 105?",
                    interactive=True,
                )
                question = gr.Textbox(
                    value="Can I get a refund for order 105?",
                    label="Refund request",
                    placeholder="Ask about a sample order",
                    lines=2,
                )
                examples.input(lambda sample: sample or "", examples, question, api_visibility="private")
                model_mode = gr.Dropdown(
                    choices=[
                        ("Ollama · local Qwen tool calls", "ollama"),
                        ("OpenAI · live tool calls", "openai"),
                        ("OpenRouter · live tool calls", "openrouter"),
                    ],
                    value=default_model_provider(),
                    label="Model",
                    interactive=True,
                )
                compare = gr.Button("Compare runs", variant="primary")
                gr.Markdown("Local models may take a few minutes.", elem_classes=["request-hint"])

            with gr.Column(scale=3, min_width=310, elem_classes=["comparison-panel"]):
                gr.Markdown("## Run comparison")
                result = gr.Markdown(
                    "No comparison yet.",
                    elem_classes=["comparison-status"],
                )
                outputs = [result]
                with gr.Row(elem_classes=["profile-grid"]):
                    for title, description, profile in (
                        ("Baseline", "Tries the policy lookup once.", "baseline"),
                        ("Fixed", "Retries the lookup and checks eligibility.", "fixed"),
                    ):
                        with gr.Column(min_width=305, elem_classes=["profile-card", f"profile-{profile}"]):
                            gr.Markdown(f"### {title}\n{description}", elem_classes=["profile-heading"])
                            summary = gr.Markdown(elem_classes=["profile-summary"])
                            with gr.Accordion("Trace spans", open=True, elem_classes=["trace-accordion"]):
                                trace = gr.HTML()
                            with gr.Accordion(f"{title} trace JSON", open=False, elem_classes=["trace-accordion"]):
                                trace_json = gr.JSON(label=f"{title} trace")
                            outputs.extend([summary, trace, trace_json])
        inputs = [question, model_mode]
        compare.click(compare_runs, inputs, outputs, api_name="compare", show_progress_on=[result])
        question.submit(
            compare_runs, inputs, outputs, api_visibility="private", show_progress_on=[result]
        )
    return demo


def main(argv=None):
    load_settings()
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--port", type=int, default=os.getenv("GRADIO_SERVER_PORT", "7860"))
    args = parser.parse_args(argv)
    try:
        demo = create_app()
    except ValueError as error:
        parser.error(str(error))
    demo.launch(
        server_name="127.0.0.1",
        server_port=args.port,
        share=False,
        ssr_mode=False,
        theme=gr.themes.Soft(
            primary_hue="indigo", neutral_hue="slate", font=["system-ui", "sans-serif"]
        ).set(block_title_background_fill="transparent", block_title_background_fill_dark="transparent"),
        css_paths=[STYLESHEET],
        footer_links=["api"],
    )


if __name__ == "__main__":
    main()
