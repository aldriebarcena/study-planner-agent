import json

from study_planner.schemas import AvailabilityBlock, SchedulingPreferences, Task


def build_planner_context(tasks: list[Task], availability: list[AvailabilityBlock], preferences: SchedulingPreferences | None = None) -> dict[str, str]:
    task_data = []
    availability_data = []

    for task in tasks:
        task_data.append(task.model_dump(mode="json"))

    for block in availability:
        availability_data.append(block.model_dump(mode="json"))

    if preferences is None:
        preferences = SchedulingPreferences()

    return {
        "tasks": json.dumps(task_data, indent=2),
        "availability": json.dumps(availability_data, indent=2),
        "preferences": preferences.model_dump_json(indent=2),
    }