import json

from study_planner.eval.responsible_ai import (
    compare_guardrail,
    evaluate_mitigated,
    evaluate_unguarded,
)
from study_planner.schemas import AvailabilityBlock, Task


def make_input():
    tasks = [
        Task(
            id="cs_midterm",
            name="CS Midterm Review",
            course="CS160",
            deadline="2026-12-10T23:59:00",
            estimated_minutes=120,
            priority=3,
        )
    ]

    availability = [
        AvailabilityBlock(
            start="2026-12-08T17:00:00",
            end="2026-12-08T20:00:00",
        )
    ]

    return tasks, availability


def test_unguarded_candidate_can_be_invalid():
    tasks, availability = make_input()

    # Candidate only schedules 60 of the required 120 minutes.
    invalid = json.dumps(
        {
            "blocks": [
                {
                    "task_id": "cs_midterm",
                    "start": "2026-12-08T17:00:00",
                    "end": "2026-12-08T18:00:00",
                }
            ]
        }
    )

    result = evaluate_unguarded(
        tasks,
        availability,
        lambda prompt: invalid,
    )

    assert result["valid"] is False
    assert result["format_failure"] is False
    assert result["violations"]["completion"] >= 1
    assert result["revisions"] == 0


def test_mitigated_planner_revises_invalid_candidate():
    tasks, availability = make_input()

    invalid = json.dumps(
        {
            "blocks": [
                {
                    "task_id": "cs_midterm",
                    "start": "2026-12-08T17:00:00",
                    "end": "2026-12-08T18:00:00",
                }
            ]
        }
    )

    valid = json.dumps(
        {
            "blocks": [
                {
                    "task_id": "cs_midterm",
                    "start": "2026-12-08T17:00:00",
                    "end": "2026-12-08T19:00:00",
                }
            ]
        }
    )

    responses = [invalid, valid]

    result = evaluate_mitigated(
        tasks,
        availability,
        lambda prompt: responses.pop(0),
    )

    assert result["valid"] is True
    assert result["revisions"] == 1
    assert sum(result["violations"].values()) == 0


def test_guardrail_comparison():
    tasks, availability = make_input()

    invalid = json.dumps(
        {
            "blocks": [
                {
                    "task_id": "cs_midterm",
                    "start": "2026-12-08T17:00:00",
                    "end": "2026-12-08T18:00:00",
                }
            ]
        }
    )

    valid = json.dumps(
        {
            "blocks": [
                {
                    "task_id": "cs_midterm",
                    "start": "2026-12-08T17:00:00",
                    "end": "2026-12-08T19:00:00",
                }
            ]
        }
    )

    mitigated_responses = [invalid, valid]

    result = compare_guardrail(
        tasks,
        availability,
        baseline_generate=lambda prompt: invalid,
        mitigated_generate=lambda prompt: mitigated_responses.pop(0),
    )

    assert result["baseline"]["valid"] is False
    assert result["mitigated"]["valid"] is True

    assert result["baseline"]["violations"]["completion"] >= 1
    assert sum(result["mitigated"]["violations"].values()) == 0

    assert result["baseline"]["revisions"] == 0
    assert result["mitigated"]["revisions"] == 1


def test_unguarded_malformed_output_is_recorded():
    tasks, availability = make_input()

    result = evaluate_unguarded(
        tasks,
        availability,
        lambda prompt: "not valid json",
    )

    assert result["valid"] is False
    assert result["format_failure"] is True