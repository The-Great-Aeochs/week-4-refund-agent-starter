"""Model choices shared by Gradio and the command line."""

import os
from pathlib import Path

from dotenv import load_dotenv

from .ollama_model import OllamaModel
from .openai_model import OpenAIModel, OpenRouterModel


ROOT = Path(__file__).resolve().parents[1]
MODELS = {"ollama": OllamaModel, "openai": OpenAIModel, "openrouter": OpenRouterModel}


def load_settings():
    load_dotenv(ROOT / ".env")


def default_model_provider():
    provider = os.getenv("MODEL_PROVIDER", "").strip().lower() or "ollama"
    if provider not in MODELS:
        raise ValueError("Set MODEL_PROVIDER to ollama, openai, or openrouter.")
    return provider
