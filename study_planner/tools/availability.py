from study_planner.schemas import AvailabilityBlock, Schedule, ValidationIssue, ValidationResult


def validate_availability(schedule: Schedule, availability: list[AvailabilityBlock]) -> ValidationResult:
    issues = []

    for block in schedule.blocks:
        valid = False

        for window in availability:
            if window.start <= block.start and block.end <= window.end:
                valid = True
                break

        if not valid:
            message = (
                f"Block for '{block.task_id}' from {block.start.isoformat()} "
                f"to {block.end.isoformat()} is not inside any availability window"
            )

            issues.append(
                ValidationIssue(
                    message=message,
                    task_id=block.task_id,
                    start=block.start,
                    end=block.end,
                )
            )

    return ValidationResult(
        validator="availability",
        valid=not issues,
        issues=issues,
    )