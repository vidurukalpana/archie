"""Checks the Analyse prompts on the example files.

Run: python -m scripts.check_model [--model llama3.2:3b] [--label v2]
"""

import argparse
import sys
import time
from datetime import datetime
from pathlib import Path

from backend.config import ConfigError, get_provider, load_config
from backend.llm import LLMError, LLMProvider
from backend.models import SignalAnalysis, TopAttributes
from backend.prompts import attribute_prompts, signal_prompts

RUNS_PER_CASE = 5
VALID_LIMIT = 23
CORRECT_LIMIT = 20
# Maximum number of attributes that may share the top weight
MAX_SHARED_TOP = 3

CASES = {
    "online_exam": {"main_signal": "request_response", "top": {"availability", "security"}},
    "iot_monitoring": {"main_signal": "event_stream", "top": {"scalability", "performance"}},
    "payroll": {"main_signal": "scheduled_batch", "top": {"security"}},
    "video_processing": {"main_signal": "processing_steps", "top": {"modifiability", "performance"}},
    "file_sharing": {"main_signal": "no_central_server", "top": {"availability", "scalability"}},
}

EVIDENCE_DIR = Path("docs/evidence")


def run_once(provider: LLMProvider, requirements: str) -> dict:
    result = {"valid": False, "retries": 0, "weights": {}, "signals": {}, "error": ""}
    start = time.perf_counter()
    try:
        top = provider.generate(*attribute_prompts(requirements), TopAttributes)
        weights = top.to_weights()
        result["retries"] += provider.last_retry_count
        signals = provider.generate(*signal_prompts(requirements), SignalAnalysis)
        result["retries"] += provider.last_retry_count
        result.update(valid=True, weights=weights.model_dump(), signals=signals.model_dump())
    except LLMError as error:
        result["error"] = str(error)
    result["seconds"] = time.perf_counter() - start
    return result


def is_correct(case: dict, result: dict) -> bool:
    if not result["valid"]:
        return False
    weights = result["weights"]
    top_weight = max(weights.values())
    top_names = {name for name, weight in weights.items() if weight == top_weight}
    return (
        result["signals"][case["main_signal"]]
        and bool(top_names & case["top"])
        and len(top_names) <= MAX_SHARED_TOP
    )


def to_markdown(model: str, results: list[dict], valid: int, correct: int) -> str:
    total = len(results)
    seconds = sum(r["seconds"] for r in results) / total
    lines = [
        f"# Model check: {model}",
        "",
        f"Date: {datetime.now():%Y-%m-%d %H:%M}",
        "",
        "| Measure | Result | Limit | Pass |",
        "|---|---|---|---|",
        f"| Valid JSON (after one retry) | {valid}/{total} | {VALID_LIMIT} | {'yes' if valid >= VALID_LIMIT else 'no'} |",
        f"| Main signal and a top attribute | {correct}/{total} | {CORRECT_LIMIT} | {'yes' if correct >= CORRECT_LIMIT else 'no'} |",
        f"| Average time per run | {seconds:.1f} s | | |",
        "",
        "## Runs",
        "",
        "| Case | Run | Valid | Retries | Correct | Time | Weights | Signals true | Error |",
        "|---|---|---|---|---|---|---|---|---|",
    ]
    for r in results:
        weights = ", ".join(f"{name} {w}" for name, w in r["weights"].items())
        signals = ", ".join(name for name, value in r["signals"].items() if value)
        lines.append(
            f"| {r['case']} | {r['run']} | {'yes' if r['valid'] else 'no'} | {r['retries']} "
            f"| {'yes' if r['correct'] else 'no'} | {r['seconds']:.1f} s | {weights} "
            f"| {signals} | {r['error']} |"
        )
    return "\n".join(lines) + "\n"


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--model", help="model to check instead of the one in config.yaml")
    parser.add_argument("--label", help="added to the results file name, e.g. v2")
    args = parser.parse_args()

    try:
        config = load_config()
        if args.model:
            config.model = args.model
        provider = get_provider(config)
    except ConfigError as error:
        print(f"Error: {error}")
        return 1

    results = []
    for case_name, case in CASES.items():
        requirements = Path(f"examples/{case_name}.txt").read_text(encoding="utf-8")
        for run in range(1, RUNS_PER_CASE + 1):
            result = run_once(provider, requirements)
            result.update(case=case_name, run=run, correct=is_correct(case, result))
            results.append(result)
            status = "correct" if result["correct"] else "valid" if result["valid"] else "INVALID"
            print(f"{case_name} run {run}: {status} ({result['seconds']:.1f} s) {result['error']}")

    valid = sum(r["valid"] for r in results)
    correct = sum(r["correct"] for r in results)
    print(f"\nValid JSON: {valid}/{len(results)} (limit {VALID_LIMIT})")
    print(f"Main signal and a top attribute: {correct}/{len(results)} (limit {CORRECT_LIMIT})")

    name = config.model.replace(":", "_") + (f"_{args.label}" if args.label else "")
    EVIDENCE_DIR.mkdir(parents=True, exist_ok=True)
    path = EVIDENCE_DIR / f"model_check_{name}.md"
    path.write_text(to_markdown(config.model, results, valid, correct), encoding="utf-8")
    print(f"Saved: {path}")
    return 0


if __name__ == "__main__":
    sys.exit(main())
