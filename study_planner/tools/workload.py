from datetime import datetime

from study_planner.schemas import AvailabilityBlock, Task, ValidationIssue, ValidationResult


def available_minutes(availability: list[AvailabilityBlock], deadline: datetime) -> int:
    total = 0

    for window in availability:
        end = min(window.end, deadline)

        if end <= window.start:
            continue

        minutes = int((end - window.start).total_seconds() // 60)
        total += minutes

    return total


def validate_workload(tasks: list[Task], availability: list[AvailabilityBlock]) -> ValidationResult:
    issues = []
    deadlines = sorted({task.deadline for task in tasks})

    for deadline in deadlines:
        due = []

        for task in tasks:
            if task.deadline <= deadline:
                due.append(task)

        required = 0

        for task in due:
            required += task.estimated_minutes

        available = available_minutes(availability, deadline)

        if required <= available:
            continue

        task_ids = ", ".join(task.id for task in due)

        message = (
            f"Infeasible: {required} minutes of work ({task_ids}) due by "
            f"{deadline.isoformat()}, but only {available} minutes available before then"
        )

        issues.append(ValidationIssue(message=message))

    return ValidationResult(
        validator="workload",
        valid=not issues,
        issues=issues,
    )