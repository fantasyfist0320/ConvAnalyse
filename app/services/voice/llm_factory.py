import importlib
import os
from typing import Any, Optional

from app.core.config import settings


def create_llm(provider: Optional[str] = None, model: Optional[str] = None) -> Any:
    """Create a Pipecat LLM service based on configuration."""
    provider_name = (provider or settings.VOICE_LLM_PROVIDER).lower()

    configs = {
        "openai": {
            "service": "pipecat.services.openai.llm.OpenAILLMService",
            "api_key_env": "OPENAI_API_KEY",
            "default_model": "gpt-4o",
        },
        "anthropic": {
            "service": "pipecat.services.anthropic.llm.AnthropicLLMService",
            "api_key_env": "ANTHROPIC_API_KEY",
            "default_model": "claude-3-5-sonnet-latest",
        },
        "google": {
            "service": "pipecat.services.google.llm.GoogleLLMService",
            "api_key_env": "GOOGLE_API_KEY",
            "default_model": "gemini-2.0-flash-exp",
        },
        "aws": {
            "service": "pipecat.services.aws.llm.AWSBedrockLLMService",
            "api_key_env": None,
            "default_model": "us.anthropic.claude-3-5-sonnet-20241022-v2:0",
            "region": os.getenv("AWS_REGION", settings.AWS_REGION),
        },
    }

    config = configs.get(provider_name)
    if not config:
        available = ", ".join(sorted(configs.keys()))
        raise ValueError(f"Unsupported LLM provider: {provider_name}. Available: {available}")

    module_path, class_name = config["service"].rsplit(".", 1)
    module = importlib.import_module(module_path)
    service_class = getattr(module, class_name)

    api_key = None
    if config["api_key_env"]:
        api_key = os.getenv(config["api_key_env"], getattr(settings, config["api_key_env"], ""))
        if not api_key:
            raise ValueError(f"Missing API key for provider {provider_name}: {config['api_key_env']}")

    selected_model = model or settings.VOICE_LLM_MODEL or config["default_model"]

    if provider_name == "aws":
        region = config.get("region", settings.AWS_REGION)
        return service_class(model=selected_model, region=region)

    return service_class(api_key=api_key, model=selected_model)
