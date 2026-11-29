"""Run a sample order, check the environment, or open the Gradio workshop."""

import argparse
import json
import sys
from importlib.metadata import PackageNotFoundError, version

from .agent import PROFILES, SCENARIOS, run_agent
from .providers import MODELS, default_model_provider, load_settings


def doctor():
    if sys.version_info[:2] != (3, 12):
        print("Use Python 3.12 for the verified classroom setup.", file=sys.stderr)
        return 1
    try:
        print(f"Python {sys.version.split()[0]}; Gradio {version('gradio')}; OpenAI SDK {version('openai')}")
        from app import create_app
    except (ImportError, PackageNotFoundError) as error:
        print(f"App dependencies unavailable: {error}. Install requirements.txt.", file=sys.stderr)
        return 1
    try:
        create_app()
    except ValueError as error:
        print(error, file=sys.stderr)
        return 1
    print(f"Gradio UI loads. Default model provider: {default_model_provider()}.")
    return 0


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    commands = parser.add_subparsers(dest="command", required=True)
    run = commands.add_parser("run", help="Print one scenario and its trace as JSON.")
    run.add_argument("scenario", choices=SCENARIOS)
    run.add_argument("--profile", choices=PROFILES, default="baseline")
    run.add_argument("--model", choices=MODELS, help="Override MODEL_PROVIDER for this run.")
    commands.add_parser("doctor", help="Check the Python and Gradio environment.")
    serve = commands.add_parser("serve", help="Launch the Gradio UI.")
    serve.add_argument("--port", type=int)
    args = parser.parse_args()
    load_settings()

    if args.command == "run":
        try:
            model_class = MODELS[args.model or default_model_provider()]
        except ValueError as error:
            parser.error(str(error))
        model = model_class(SCENARIOS[args.scenario].order_id)
        result = run_agent(args.scenario, args.profile, model)
        print(json.dumps(result, indent=2))
        if result["stop_reason"] not in ("finished", "policy_timeout"):
            return 1
    elif args.command == "doctor":
        return doctor()
    else:
        from app import main as launch_app

        launch_app(["--port", str(args.port)] if args.port is not None else [])
    return 0


if __name__ == "__main__":
    sys.exit(main())
