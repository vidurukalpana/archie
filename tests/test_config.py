import pytest

from archie.config import Config, ConfigError, get_provider, load_config
from archie.llm import OllamaProvider


def test_real_config_loads():
    config = load_config()
    assert config.provider == "ollama"
    assert config.model == "llama3.2:3b"


def test_real_config_gives_ollama_provider():
    assert isinstance(get_provider(load_config()), OllamaProvider)


def test_unknown_provider_gives_clear_error():
    config = Config(provider="magic_ai", model="some-model")
    with pytest.raises(ConfigError, match="Unknown LLM provider 'magic_ai'"):
        get_provider(config)
