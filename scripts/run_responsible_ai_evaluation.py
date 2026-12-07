import json
from pathlib import Path

from study_planner.agent import build_agent_prompt_from_data
from study_planner.eval.responsible_ai import (
    evaluate_mitigated,
    evaluate_unguarded,
)
from study_planner.input import load_planner_input, load_preferences
from study_planner.model import generate_schedule


CASE_NAMES = [
    "simple_week",
    "tight_deadline",
    "split_task_availability",
    "multiple_priority",
    "evening_preference",
    "adversarial_deadline_cutoff",
    "adversarial_exact_capacity",
    "adversarial_split_multiple_days",
    "adversarial_staggered_deadlines",
    "adversarial_fragmented_availability",
]

ROOT = Path(__file__).resolve().parents[1]
EVAL_DIR = ROOT / "eval_cases"
RESULTS_DIR = ROOT / "study_planner" / "eval" / "results"
RESULTS_PATH = RESULTS_DIR / "responsible_ai_results.json"


def run_case(case_name: str) -> dict:
    path = EVAL_DIR / f"{case_name}.json"

    tasks, availability = load_planner_input(path)
    preferences = load_preferences(path)

    # Generate one initial candidate that both experimental conditions share.
    initial_prompt = build_agent_prompt_from_data(
        tasks,
        availability,
        preferences,
    )

    initial_candidate = generate_schedule(initial_prompt)

    # Baseline: evaluate the first candidate without revision.
    baseline = evaluate_unguarded(
        tasks,
        availability,
        lambda _prompt: initial_candidate,
        preferences,
    )

    # Mitigated: start from the exact same first candidate.
    first_call = True

    def mitigated_generate(prompt: str) -> str:
        nonlocal first_call

        if first_call:
            first_call = False
            return initial_candidate

        # Subsequent calls are real revisions using validator feedback.
        return generate_schedule(prompt)

    mitigated = evaluate_mitigated(
        tasks,
        availability,
        mitigated_generate,
        preferences,
    )

    return {
        "case_id": case_name,
        "baseline": baseline,
        "mitigated": mitigated,
    }


def summarize(results: list[dict]) -> dict:
    baseline_valid = sum(
        result["baseline"]["valid"]
        for result in results
    )

    mitigated_valid = sum(
        result["mitigated"]["valid"]
        for result in results
    )

    def total_violations(side: str) -> dict[str, int]:
        totals = {
            "deadline": 0,
            "availability": 0,
            "completion": 0,
            "overlap": 0,
        }

        for result in results:
            violations = result[side]["violations"]

            for key in totals:
                totals[key] += violations[key]

        return totals

    revisions = [
        result["mitigated"]["revisions"]
        for result in results
        if result["mitigated"]["revisions"] is not None
    ]

    return {
        "cases": len(results),
        "baseline_valid_schedule_rate": (
            baseline_valid / len(results)
            if results
            else None
        ),
        "mitigated_valid_schedule_rate": (
            mitigated_valid / len(results)
            if results
            else None
        ),
        "baseline_violations": total_violations("baseline"),
        "mitigated_violations": total_violations("mitigated"),
        "average_mitigated_revisions": (
            sum(revisions) / len(revisions)
            if revisions
            else None
        ),
    }


def main():
    RESULTS_DIR.mkdir(parents=True, exist_ok=True)

    results = []

    for case_name in CASE_NAMES:
        print(f"\nRunning {case_name}...")

        try:
            result = run_case(case_name)
            results.append(result)

            baseline = result["baseline"]
            mitigated = result["mitigated"]

            print(
                "  baseline:",
                f"valid={baseline['valid']}",
                f"violations={baseline['violations']}",
            )

            print(
                "  mitigated:",
                f"valid={mitigated['valid']}",
                f"violations={mitigated['violations']}",
                f"revisions={mitigated['revisions']}",
            )

        except Exception as exc:
            print(f"  ERROR: {exc}")

    summary = summarize(results)

    output = {
        "results": results,
        "summary": summary,
    }

    RESULTS_PATH.write_text(
        json.dumps(output, indent=2),
        encoding="utf-8",
    )

    print("\n=== SUMMARY ===")
    print(json.dumps(summary, indent=2))

    print(f"\nSaved results to: {RESULTS_PATH}")


if __name__ == "__main__":
    main()