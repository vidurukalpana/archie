"""Generates a Markdown report in outputs/ from a requirements file.

Run: python -m scripts.generate_report examples/online_exam.txt
"""

import argparse
import sys
from datetime import datetime
from pathlib import Path

from backend.config import ConfigError, get_provider, load_config
from backend.export import to_markdown
from backend.knowledge import KnowledgeError, load_knowledge
from backend.llm import LLMError
from backend.pipeline import analyse, recommend

OUTPUT_DIR = Path("outputs")


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("requirements_file", type=Path)
    args = parser.parse_args()

    try:
        requirements = args.requirements_file.read_text(encoding="utf-8")
        config = load_config()
        provider = get_provider(config)
        knowledge = load_knowledge()

        print(f"Analysing with {config.model}...")
        analysis = analyse(requirements, provider)
        print("Ranking and explaining...")
        result = recommend(requirements, analysis.weights, analysis.signals, provider, knowledge)
    except FileNotFoundError:
        print(f"Error: file not found: {args.requirements_file}")
        return 1
    except (ConfigError, KnowledgeError, LLMError, ValueError) as error:
        print(f"Error: {error}")
        return 1

    report = to_markdown(
        requirements, analysis.weights, analysis.signals, result, config.model, analysis.seconds
    )
    OUTPUT_DIR.mkdir(exist_ok=True)
    path = OUTPUT_DIR / f"{args.requirements_file.stem}_{datetime.now():%Y%m%d-%H%M%S}.md"
    path.write_text(report, encoding="utf-8")

    print(f"Recommended: {result.ranking.styles[0].name}")
    for error in result.errors:
        print(f"Warning: {error}")
    print(f"Saved: {path}")
    return 0


if __name__ == "__main__":
    sys.exit(main())
