# backend/mcp/tasks/task_timing.py

def resolve_task_timing(task):
    """
    Attach timing constraints to a task.
    Route fraction: 0 (start) → 1 (destination)
    """

    # Explicit timing (future)
    if hasattr(task, "preferred_window"):
        window = task.preferred_window
    else:
        # Heuristic defaults
        if task.name in ("meal", "food"):
            window = "mid"
        elif task.name in ("coffee", "snack"):
            window = "early"
        else:
            window = "any"

    if window == "early":
        return (0.05, 0.35)
    if window == "mid":
        return (0.30, 0.70)
    if window == "late":
        return (0.65, 0.90)

    # fallback
    return (0.05, 0.95)
