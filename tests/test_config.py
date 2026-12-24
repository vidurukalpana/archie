"""Tests for the config loader and provider choice in archie/config.py."""

import pytest

from archie.config import Config, ConfigError, get_provider, load_config
from archie.llm import OllamaProvider


def test_real_config_file_loads():
    config = load_config()
    assert config.provider == "ollama"
    assert config.model == "llama3.2:1b"
    assert config.temperature == 0.2
    assert config.ollama.num_ctx == 4096
    assert config.ollama.keep_alive == "5m"


def test_real_config_gives_ollama_provider():
    provider = get_provider(load_config())
    assert isinstance(provider, OllamaProvider)
    assert provider.model == "llama3.2:1b"


def test_unknown_provider_gives_clear_error():
    config = Config(provider="magic_ai", model="some-model")
    with pytest.raises(ConfigError, match="Unknown LLM provider 'magic_ai'"):
        get_provider(config)


def test_missing_config_file_gives_clear_error(tmp_path):
    with pytest.raises(ConfigError, match="not found"):
        load_config(tmp_path / "missing.yaml")


def test_config_without_model_is_rejected(tmp_path):
    path = tmp_path / "config.yaml"
    path.write_text("provider: ollama\n")
    with pytest.raises(ConfigError, match="invalid"):
        load_config(path)


def test_temperature_out_of_range_is_rejected(tmp_path):
    path = tmp_path / "config.yaml"
    path.write_text("provider: ollama\nmodel: llama3.2:1b\ntemperature: 5\n")
    with pytest.raises(ConfigError, match="invalid"):
        load_config(path)
