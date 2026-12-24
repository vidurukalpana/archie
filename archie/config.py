"""Reads config.yaml and picks the LLM provider named in it."""

from pathlib import Path

import yaml
from pydantic import BaseModel, Field, ValidationError

from archie.llm import LLMProvider, OllamaProvider

# config.yaml sits in the repo's main folder, one level above this package.
CONFIG_PATH = Path(__file__).parent.parent / "config.yaml"


class ConfigError(Exception):
    """Raised when config.yaml is missing, invalid or names an unknown provider."""


class OllamaSettings(BaseModel):
    """Settings used only by the Ollama provider."""

    num_ctx: int = Field(default=4096, gt=0)
    keep_alive: str = "5m"


class Config(BaseModel):
    """The contents of config.yaml."""

    provider: str
    model: str
    temperature: float = Field(default=0.2, ge=0, le=2)
    ollama: OllamaSettings = OllamaSettings()


def load_config(path: Path = CONFIG_PATH) -> Config:
    """Read and check the config file."""
    try:
        with open(path, encoding="utf-8") as file:
            data = yaml.safe_load(file)
    except FileNotFoundError:
        raise ConfigError(f"Config file not found: {path}") from None

    try:
        return Config.model_validate(data)
    except ValidationError as error:
        raise ConfigError(f"Config file {path} is invalid:\n{error}") from None


def get_provider(config: Config) -> LLMProvider:
    """Return the provider named in the config."""
    if config.provider == "ollama":
        return OllamaProvider(
            model=config.model,
            temperature=config.temperature,
            num_ctx=config.ollama.num_ctx,
            keep_alive=config.ollama.keep_alive,
        )
    raise ConfigError(
        f"Unknown LLM provider '{config.provider}' in config.yaml. "
        "Available providers: ollama."
    )
