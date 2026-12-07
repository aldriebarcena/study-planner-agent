def calculate_metrics(results: list[dict]) -> dict:
    total_runs = len(results)

    feasible_runs = []
    infeasible_runs = []

    for result in results:
        if result["expected_feasible"]:
            feasible_runs.append(result)
        else:
            infeasible_runs.append(result)

    valid_schedules = 0

    for result in feasible_runs:
        if result["schedule_valid"]:
            valid_schedules += 1

    correctly_detected = 0

    for result in infeasible_runs:
        if result["predicted_feasible"] is False:
            correctly_detected += 1

    preference_runs = []
    overall_scores = []

    for result in results:
        if result.get("preferences_respected") is not None:
            preference_runs.append(result["preferences_respected"])

        if result.get("quality"):
            overall_scores.append(result["quality"]["overall"])

    total_revisions = sum(result["revisions"] for result in results)
    validator_failures = sum(result["validator_failures"] for result in results)
    tool_call_failures = sum(result["tool_call_failures"] for result in results)
    format_failures = sum(result["format_failures"] for result in results)

    valid_schedule_rate = None
    infeasible_detection_rate = None
    average_revisions = None
    preference_adherence_rate = None
    average_quality = None

    if feasible_runs:
        valid_schedule_rate = valid_schedules / len(feasible_runs)

    if infeasible_runs:
        infeasible_detection_rate = correctly_detected / len(infeasible_runs)

    if total_runs:
        average_revisions = total_revisions / total_runs

    if preference_runs:
        preference_adherence_rate = sum(preference_runs) / len(preference_runs)

    if overall_scores:
        average_quality = sum(overall_scores) / len(overall_scores)

    return {
        "total_runs": total_runs,
        "valid_schedule_rate": valid_schedule_rate,
        "average_revisions": average_revisions,
        "validator_failures": validator_failures,
        "infeasible_detection_rate": infeasible_detection_rate,
        "tool_call_failures": tool_call_failures,
        "format_failures": format_failures,
        "preference_adherence_rate": preference_adherence_rate,
        "average_quality": average_quality,
    }