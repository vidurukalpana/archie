"""Sends one question to the configured model. Run: python -m scripts.try_llm"""

import sys

from pydantic import BaseModel

from archie.config import ConfigError, get_provider, load_config
from archie.llm import LLMError


class Answer(BaseModel):
    question: str
    answer: str


def main() -> int:
    try:
        config = load_config()
        provider = get_provider(config)
        print(f"Asking {config.provider} model '{config.model}'...")
        reply = provider.generate(
            system_prompt="You answer questions briefly. Reply only with JSON.",
            user_prompt="What is the capital of France?",
            reply_model=Answer,
        )
    except (ConfigError, LLMError) as error:
        print(f"Error: {error}")
        return 1

    print("Valid reply:")
    print(reply.model_dump_json(indent=2))
    print(f"Retries needed: {provider.last_retry_count}")
    return 0


if __name__ == "__main__":
    sys.exit(main())
