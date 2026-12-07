"""
End-to-end smoke tests for the Study Planner application.

Approach:
- Exercise the real FastAPI /api/plan endpoint.
- Mock only the external LLM boundary so tests are deterministic and do not
  require NRP credentials or network access.
- Let the real planner loop, parser, feasibility checks, validators, revision
  logic, metadata tracking, and API serialization run normally.
"""

import importlib
import json

from fastapi.testclient import TestClient

from study_planner.api.app import app


app_module = importlib.import_module("study_planner.api.app")
client = TestClient(app)


def test_successful_schedule_end_to_end(monkeypatch):
    """A normal feasible workload should return a validated schedule."""

    generated_schedule = json.dumps(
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

    monkeypatch.setattr(
        app_module,
        "generate_schedule",
        lambda prompt: generated_schedule,
    )

    request = {
        "tasks": [
            {
                "id": "cs_midterm",
                "name": "CS Midterm Review",
                "course": "CS160",
                "deadline": "2026-12-10T23:59:00",
                "estimated_minutes": 120,
                "priority": 3,
            }
        ],
        "availability": [
            {
                "start": "2026-12-08T17:00:00",
                "end": "2026-12-08T20:00:00",
            }
        ],
        "preferences": {
            "study_period": "evening",
            "session_minutes": 60,
            "min_break_minutes": 0,
            "spread_across_days": False,
        },
    }

    response = client.post("/api/plan", json=request)

    assert response.status_code == 200

    body = response.json()

    assert body["status"] == "success"
    assert len(body["schedule"]["blocks"]) == 1
    assert body["schedule"]["blocks"][0]["task_id"] == "cs_midterm"

    # A valid first candidate should require no revision.
    assert body["metadata"]["attempts"] == 1
    assert body["metadata"]["revisions"] == 0
    assert body["metadata"]["validator_failures"] == 0
    assert body["metadata"]["format_failures"] == 0


def test_split_task_schedule_end_to_end(monkeypatch):
    """One task may be split across multiple valid availability windows."""

    generated_schedule = json.dumps(
        {
            "blocks": [
                {
                    "task_id": "history_essay",
                    "start": "2026-12-08T17:00:00",
                    "end": "2026-12-08T18:00:00",
                },
                {
                    "task_id": "history_essay",
                    "start": "2026-12-09T17:00:00",
                    "end": "2026-12-09T18:00:00",
                },
            ]
        }
    )

    monkeypatch.setattr(
        app_module,
        "generate_schedule",
        lambda prompt: generated_schedule,
    )

    request = {
        "tasks": [
            {
                "id": "history_essay",
                "name": "History Essay",
                "course": "HIST010",
                "deadline": "2026-12-11T23:59:00",
                "estimated_minutes": 120,
                "priority": 2,
            }
        ],
        "availability": [
            {
                "start": "2026-12-08T17:00:00",
                "end": "2026-12-08T18:00:00",
            },
            {
                "start": "2026-12-09T17:00:00",
                "end": "2026-12-09T18:00:00",
            },
        ],
        "preferences": {
            "study_period": "evening",
            "session_minutes": 60,
            "min_break_minutes": 0,
            "spread_across_days": True,
        },
    }

    response = client.post("/api/plan", json=request)

    assert response.status_code == 200

    body = response.json()
    blocks = body["schedule"]["blocks"]

    assert body["status"] == "success"
    assert len(blocks) == 2
    assert all(block["task_id"] == "history_essay" for block in blocks)

    # Both 60-minute blocks together satisfy the required 120 minutes.
    assert body["metadata"]["attempts"] == 1
    assert body["metadata"]["validator_failures"] == 0


def test_infeasible_workload_end_to_end(monkeypatch):
    """An impossible workload should be rejected before calling the LLM."""

    model_called = False

    def generate(_prompt):
        nonlocal model_called
        model_called = True
        return json.dumps({"blocks": []})

    monkeypatch.setattr(
        app_module,
        "generate_schedule",
        generate,
    )

    request = {
        "tasks": [
            {
                "id": "chem_exam",
                "name": "Chemistry Exam Review",
                "course": "CHEM001",
                "deadline": "2026-12-08T20:00:00",
                "estimated_minutes": 600,
                "priority": 3,
            }
        ],
        "availability": [
            {
                "start": "2026-12-08T17:00:00",
                "end": "2026-12-08T20:00:00",
            }
        ],
    }

    response = client.post("/api/plan", json=request)

    assert response.status_code == 422

    body = response.json()

    assert body["status"] == "infeasible"
    assert "infeasible" in body["message"].lower()

    # Workload validation should reject the request before model generation.
    assert model_called is False


def test_revision_loop_end_to_end(monkeypatch):
    """An invalid first candidate should be revised into a valid schedule."""

    invalid_schedule = json.dumps(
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

    valid_schedule = json.dumps(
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

    responses = [
        invalid_schedule,
        valid_schedule,
    ]

    prompts = []

    def generate(prompt):
        prompts.append(prompt)
        return responses.pop(0)

    monkeypatch.setattr(
        app_module,
        "generate_schedule",
        generate,
    )

    request = {
        "tasks": [
            {
                "id": "cs_midterm",
                "name": "CS Midterm Review",
                "course": "CS160",
                "deadline": "2026-12-10T23:59:00",
                "estimated_minutes": 120,
                "priority": 3,
            }
        ],
        "availability": [
            {
                "start": "2026-12-08T17:00:00",
                "end": "2026-12-08T20:00:00",
            }
        ],
    }

    response = client.post("/api/plan", json=request)

    assert response.status_code == 200

    body = response.json()

    assert body["status"] == "success"

    # The first 60-minute candidate fails completion validation.
    assert body["metadata"]["attempts"] == 2
    assert body["metadata"]["revisions"] == 1
    assert body["metadata"]["validator_failures"] >= 1

    # The second prompt should contain deterministic validation feedback.
    assert len(prompts) == 2
    assert "failed deterministic validation" in prompts[1]
    assert "under-scheduled" in prompts[1]


def test_model_failure_returns_api_error(monkeypatch):
    """An unexpected model/API failure should produce a safe 500 response."""

    def generate(_prompt):
        raise RuntimeError("simulated NRP failure")

    monkeypatch.setattr(
        app_module,
        "generate_schedule",
        generate,
    )

    request = {
        "tasks": [
            {
                "id": "biology_quiz",
                "name": "Biology Quiz Review",
                "course": "BIOL002",
                "deadline": "2026-12-10T23:59:00",
                "estimated_minutes": 60,
                "priority": 2,
            }
        ],
        "availability": [
            {
                "start": "2026-12-08T17:00:00",
                "end": "2026-12-08T19:00:00",
            }
        ],
    }

    response = client.post("/api/plan", json=request)

    assert response.status_code == 500

    body = response.json()

    assert body["status"] == "error"

    # The API should not leak the underlying provider exception.
    assert body["message"] == "Unable to generate study plan."
    assert "simulated NRP failure" not in body["message"]