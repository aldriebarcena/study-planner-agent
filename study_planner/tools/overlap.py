from study_planner.schemas import Schedule, ValidationIssue, ValidationResult


def validate_overlaps(schedule: Schedule) -> ValidationResult:
    blocks = sorted(schedule.blocks, key=lambda block: block.start)
    issues = []

    for i in range(len(blocks)):
        current = blocks[i]

        for j in range(i + 1, len(blocks)):
            next_block = blocks[j]

            if next_block.start >= current.end:
                break

            message = (
                f"Block for '{current.task_id}' from {current.start.isoformat()} "
                f"to {current.end.isoformat()} overlaps with block for "
                f"'{next_block.task_id}' from {next_block.start.isoformat()} "
                f"to {next_block.end.isoformat()}"
            )

            issues.append(
                ValidationIssue(
                    message=message,
                    task_id=next_block.task_id,
                    start=next_block.start,
                    end=next_block.end,
                )
            )

    return ValidationResult(
        validator="overlap",
        valid=not issues,
        issues=issues,
    )