from collections import Counter

from study_planner.schemas import Schedule, Task, ValidationIssue, ValidationResult


def validate_completion(schedule: Schedule, tasks: list[Task]) -> ValidationResult:
    scheduled = Counter()

    for block in schedule.blocks:
        minutes = int((block.end - block.start).total_seconds() // 60)
        scheduled[block.task_id] += minutes

    issues = []

    for task in tasks:
        if scheduled[task.id] >= task.estimated_minutes:
            continue

        missing = task.estimated_minutes - scheduled[task.id]

        message = (
            f"Task '{task.id}' is under-scheduled: "
            f"{scheduled[task.id]} of {task.estimated_minutes} minutes scheduled, "
            f"{missing} missing"
        )

        issues.append(
            ValidationIssue(
                message=message,
                task_id=task.id,
            )
        )

    return ValidationResult(
        validator="completion",
        valid=not issues,
        issues=issues,
    )