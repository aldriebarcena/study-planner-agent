from collections.abc import Callable

from study_planner.agent import build_agent_prompt_from_data
from study_planner.loop import run_planner_with_metadata, validate_schedule
from study_planner.output import parse_schedule
from study_planner.schemas import AvailabilityBlock, SchedulingPreferences, Task

GenerateSchedule = Callable[[str], str]


def count_violations(validation_results) -> dict[str, int]:
    counts = {
        "deadline": 0,
        "availability": 0,
        "completion": 0,
        "overlap": 0,
    }

    for result in validation_results:
        if result.validator in counts:
            counts[result.validator] += len(result.issues)

    return counts


def evaluate_unguarded(
    tasks: list[Task],
    availability: list[AvailabilityBlock],
    generate: GenerateSchedule,
    preferences: SchedulingPreferences | None = None,
) -> dict:
    prompt = build_agent_prompt_from_data(tasks, availability, preferences)
    raw_output = generate(prompt)

    try:
        schedule = parse_schedule(raw_output)
    except ValueError:
        return {
            "valid": False,
            "format_failure": True,
            "violations": {
                "deadline": 0,
                "availability": 0,
                "completion": 0,
                "overlap": 0,
            },
            "revisions": 0,
        }

    results = validate_schedule(schedule, tasks, availability)

    return {
        "valid": all(result.valid for result in results),
        "format_failure": False,
        "violations": count_violations(results),
        "revisions": 0,
    }


def evaluate_mitigated(
    tasks: list[Task],
    availability: list[AvailabilityBlock],
    generate: GenerateSchedule,
    preferences: SchedulingPreferences | None = None,
) -> dict:
    try:
        result = run_planner_with_metadata(
            tasks,
            availability,
            generate,
            preferences=preferences,
        )

    except (ValueError, RuntimeError):
        return {
            "valid": False,
            "format_failure": False,
            "violations": {
                "deadline": 0,
                "availability": 0,
                "completion": 0,
                "overlap": 0,
            },
            "revisions": None,
        }

    validation_results = validate_schedule(result.schedule, tasks, availability)

    return {
        "valid": all(result.valid for result in validation_results),
        "format_failure": False,
        "violations": count_violations(validation_results),
        "revisions": result.metadata.revisions,
    }


def compare_guardrail(
    tasks: list[Task],
    availability: list[AvailabilityBlock],
    baseline_generate: GenerateSchedule,
    mitigated_generate: GenerateSchedule,
    preferences: SchedulingPreferences | None = None,
) -> dict:
    baseline = evaluate_unguarded(
        tasks,
        availability,
        baseline_generate,
        preferences,
    )

    mitigated = evaluate_mitigated(
        tasks,
        availability,
        mitigated_generate,
        preferences,
    )

    return {
        "baseline": baseline,
        "mitigated": mitigated,
    }