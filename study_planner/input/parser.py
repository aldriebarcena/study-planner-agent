import json
from pathlib import Path

from pydantic import TypeAdapter, ValidationError

from study_planner.schemas import AvailabilityBlock, SchedulingPreferences, Task


def parse_tasks(raw_input: str) -> list[Task]:
    try:
        data = json.loads(raw_input)
        return TypeAdapter(list[Task]).validate_python(data)
    except (json.JSONDecodeError, ValidationError) as exc:
        raise ValueError(f"Invalid task input: {exc}") from exc


def parse_availability(raw_input: str) -> list[AvailabilityBlock]:
    try:
        data = json.loads(raw_input)
        return TypeAdapter(list[AvailabilityBlock]).validate_python(data)
    except (json.JSONDecodeError, ValidationError) as exc:
        raise ValueError(f"Invalid availability input: {exc}") from exc


def parse_planner_input(data: object) -> tuple[list[Task], list[AvailabilityBlock]]:
    if not isinstance(data, dict):
        raise ValueError("Planner input must be a JSON object")

    if "tasks" not in data:
        raise ValueError("Planner input is missing 'tasks'")

    if "availability" not in data:
        raise ValueError("Planner input is missing 'availability'")

    if not isinstance(data["tasks"], list):
        raise ValueError("Planner input 'tasks' must be a list")

    if not isinstance(data["availability"], list):
        raise ValueError("Planner input 'availability' must be a list")

    try:
        tasks = []
        availability = []

        for task in data["tasks"]:
            tasks.append(Task.model_validate(task))

        for block in data["availability"]:
            availability.append(AvailabilityBlock.model_validate(block))

    except ValidationError as exc:
        raise ValueError(f"Invalid planner input: {exc}") from exc

    return tasks, availability


def parse_preferences(data: dict) -> SchedulingPreferences:
    try:
        preferences = data.get("preferences") or {}
        return SchedulingPreferences.model_validate(preferences)
    except ValidationError as exc:
        raise ValueError(f"Invalid scheduling preferences: {exc}") from exc


def _load_json(path: str | Path) -> object:
    try:
        with Path(path).open() as file:
            return json.load(file)
    except (OSError, json.JSONDecodeError) as exc:
        raise ValueError(f"Unable to load planner input: {exc}") from exc


def load_planner_input(path: str | Path) -> tuple[list[Task], list[AvailabilityBlock]]:
    data = _load_json(path)
    return parse_planner_input(data)


def load_preferences(path: str | Path) -> SchedulingPreferences:
    data = _load_json(path)
    return parse_preferences(data)