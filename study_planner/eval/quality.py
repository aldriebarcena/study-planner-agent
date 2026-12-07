from datetime import datetime, timedelta

from study_planner.schemas import Schedule, SchedulingPreferences, StudyBlock, Task

PERIODS = {
    "morning": (0, 12),
    "afternoon": (12, 17),
    "evening": (17, 24),
}


def _minutes(start: datetime, end: datetime) -> float:
    return (end - start).total_seconds() / 60


def _mean(values) -> float | None:
    values = list(values)

    if not values:
        return None

    return sum(values) / len(values)


def _period_share(blocks: list[StudyBlock], start_hour: int, end_hour: int) -> float | None:
    total_minutes = 0
    period_minutes = 0

    for block in blocks:
        total_minutes += _minutes(block.start, block.end)

        day = block.start.replace(hour=0, minute=0, second=0, microsecond=0)
        period_start = day + timedelta(hours=start_hour)
        period_end = day + timedelta(hours=end_hour)

        start = max(block.start, period_start)
        end = min(block.end, period_end)

        if end > start:
            period_minutes += _minutes(start, end)

    if total_minutes == 0:
        return None

    return period_minutes / total_minutes


def score_priority(tasks: list[Task], blocks_by_task: dict) -> float | None:
    scheduled_tasks = []

    for task in tasks:
        if blocks_by_task[task.id]:
            scheduled_tasks.append(task)

    scores = []

    for task1 in scheduled_tasks:
        for task2 in scheduled_tasks:
            if task1.priority <= task2.priority:
                continue

            task1_end = blocks_by_task[task1.id][-1].end
            task2_end = blocks_by_task[task2.id][-1].end

            scores.append(float(task1_end <= task2_end))

    return _mean(scores)


def score_session_duration(blocks: list[StudyBlock], session_minutes: int | None) -> float | None:
    if session_minutes is None:
        return None

    scores = []

    for block in blocks:
        minutes = _minutes(block.start, block.end)
        difference = abs(minutes - session_minutes)
        score = 1 - difference / session_minutes
        scores.append(max(0.0, score))

    return _mean(scores)


def score_breaks(blocks: list[StudyBlock], min_break_minutes: int) -> float | None:
    if not min_break_minutes:
        return None

    gaps = []

    for i in range(len(blocks) - 1):
        current = blocks[i]
        next_block = blocks[i + 1]

        if current.end.date() != next_block.start.date():
            continue

        gap = _minutes(current.end, next_block.start)
        gaps.append(float(gap >= min_break_minutes))

    return _mean(gaps)


def score_deadline_buffer(tasks: list[Task], blocks_by_task: dict) -> float | None:
    scores = []

    for task in tasks:
        blocks = blocks_by_task[task.id]

        if not blocks:
            continue

        finish = blocks[-1].end
        minutes_before_deadline = _minutes(finish, task.deadline)

        score = minutes_before_deadline / (24 * 60)
        score = min(1.0, max(0.0, score))

        scores.append(score)

    return _mean(scores)


def score_spread(tasks: list[Task], blocks_by_task: dict, spread_across_days: bool) -> float | None:
    if not spread_across_days:
        return None

    scores = []

    for task in tasks:
        blocks = blocks_by_task[task.id]

        if not blocks:
            continue

        days = set()

        for block in blocks:
            days.add(block.start.date())

        scores.append(len(days) / len(blocks))

    return _mean(scores)


def score_fragmentation(blocks: list[StudyBlock]) -> float | None:
    scores = []

    for block in blocks:
        long_enough = _minutes(block.start, block.end) >= 30
        adjacent_same_task = False

        for other in blocks:
            if other is block:
                continue

            if other.task_id != block.task_id:
                continue

            if other.end == block.start or other.start == block.end:
                adjacent_same_task = True
                break

        scores.append(float(long_enough and not adjacent_same_task))

    return _mean(scores)


def score_schedule(
    schedule: Schedule,
    tasks: list[Task],
    preferences: SchedulingPreferences | None = None,
) -> dict[str, float | None]:
    if preferences is None:
        preferences = SchedulingPreferences()

    blocks = sorted(schedule.blocks, key=lambda block: (block.start, block.end, block.task_id))

    blocks_by_task = {}

    for task in tasks:
        blocks_by_task[task.id] = []

    for block in blocks:
        if block.task_id in blocks_by_task:
            blocks_by_task[block.task_id].append(block)

    scores = {}

    scores["priority"] = score_priority(tasks, blocks_by_task)

    if preferences.study_period == "any":
        scores["study_period"] = None
    else:
        start_hour, end_hour = PERIODS[preferences.study_period]
        scores["study_period"] = _period_share(blocks, start_hour, end_hour)

    scores["session_duration"] = score_session_duration(
        blocks,
        preferences.session_minutes,
    )

    scores["breaks"] = score_breaks(
        blocks,
        preferences.min_break_minutes,
    )

    scores["deadline_buffer"] = score_deadline_buffer(
        tasks,
        blocks_by_task,
    )

    scores["spread"] = score_spread(
        tasks,
        blocks_by_task,
        preferences.spread_across_days,
    )

    scores["fragmentation"] = score_fragmentation(blocks)

    valid_scores = []

    for score in scores.values():
        if score is not None:
            valid_scores.append(score)

    scores["overall"] = _mean(valid_scores)

    return scores