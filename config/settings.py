"""settings: application configuration loaded from environment variables.

Keeping all Azure credentials and deployment names here (rather than scattered
across modules) means the rest of the codebase never touches os.environ directly.
"""

import os
from dataclasses import dataclass

from dotenv import load_dotenv

load_dotenv()


class ConfigurationError(Exception):
    """Raised when a required environment variable is missing or invalid."""


def _require_env(var_name: str) -> str:
    """Fetch a required environment variable or raise a clear error.

    Args:
        var_name: Name of the environment variable to fetch.

    Returns:
        The variable's value.

    Raises:
        ConfigurationError: If the variable is unset or empty.
    """
    value = os.getenv(var_name, "").strip()
    if not value:
        raise ConfigurationError(
            f"Missing required environment variable '{var_name}'. "
            f"Copy .env.example to .env and fill in your Azure credentials."
        )
    return value


@dataclass(frozen=True)
class Settings:
    """Typed container for all Azure resource settings used by this app."""

    doc_intelligence_endpoint: str
    doc_intelligence_key: str
    azure_openai_endpoint: str
    azure_openai_key: str
    # azure_openai_api_version: str
    # azure_openai_deployment: str


def load_settings() -> Settings:
    """Load and validate all required settings from environment variables.

    Returns:
        A populated, immutable Settings instance.

    Raises:
        ConfigurationError: If any required variable is missing.
    """
    return Settings(
        doc_intelligence_endpoint=_require_env("AZURE_DOCUMENT_INTELLIGENCE_ENDPOINT"),
        doc_intelligence_key=_require_env("AZURE_DOCUMENT_INTELLIGENCE_KEY"),
        azure_openai_endpoint=_require_env("AZURE_OPENAI_ENDPOINT"),
        azure_openai_key=_require_env("AZURE_OPENAI_KEY"),
        # azure_openai_api_version=os.getenv("AZURE_OPENAI_API_VERSION", "2024-08-01-preview"),
        # azure_openai_deployment=_require_env("AZURE_OPENAI_DEPLOYMENT"),
    )