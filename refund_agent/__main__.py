"""Run a fixture, check the environment, or open the Gradio workshop."""

import argparse
import json
import sys
from importlib.metadata import PackageNotFoundError, version

from .agent import PROFILES, SCENARIOS, run_agent


def doctor():
    if sys.version_info[:2] != (3, 12):
        print("Use Python 3.12 for the verified classroom setup.", file=sys.stderr)
        return 1
    try:
        print(f"Python {sys.version.split()[0]}; Gradio {version('gradio')}; python-dotenv {version('python-dotenv')}")
        from app import create_app
    except (ImportError, PackageNotFoundError) as error:
        print(f"App dependencies unavailable: {error}. Install requirements.txt.", file=sys.stderr)
        return 1
    create_app()
    print("Gradio UI loads. All sample orders use local fixtures.")
    return 0


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    commands = parser.add_subparsers(dest="command", required=True)
    run = commands.add_parser("run", help="Print one scenario and its trace as JSON.")
    run.add_argument("scenario", choices=SCENARIOS)
    run.add_argument("--profile", choices=PROFILES, default="baseline")
    commands.add_parser("doctor", help="Check the Python and Gradio environment.")
    serve = commands.add_parser("serve", help="Launch the Gradio UI.")
    serve.add_argument("--port", type=int)
    args = parser.parse_args()

    if args.command == "run":
        print(json.dumps(run_agent(args.scenario, args.profile), indent=2))
    elif args.command == "doctor":
        return doctor()
    else:
        from app import main as launch_app

        launch_app(["--port", str(args.port)] if args.port is not None else [])
    return 0


if __name__ == "__main__":
    sys.exit(main())
