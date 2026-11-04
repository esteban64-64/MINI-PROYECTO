import os
from dataclasses import dataclass

from dotenv import load_dotenv

load_dotenv()


@dataclass(frozen=True)
class Settings:
    openrouter_api_key: str
    openrouter_model: str
    openrouter_base_url: str
    openrouter_timeout: float
    openrouter_disable_reasoning: bool


def get_settings() -> Settings:
    return Settings(
        openrouter_api_key=os.getenv("OPENROUTER_API_KEY", ""),
        openrouter_model=os.getenv("OPENROUTER_MODEL", "openrouter/free"),
        openrouter_base_url=os.getenv(
            "OPENROUTER_BASE_URL", "https://openrouter.ai/api/v1"
        ),
        openrouter_timeout=float(os.getenv("OPENROUTER_TIMEOUT", "30")),
        openrouter_disable_reasoning=os.getenv(
            "OPENROUTER_DISABLE_REASONING", "false"
        ).lower() in ("1", "true", "yes"),
    )
