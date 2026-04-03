class TimeConstraintService:

    def evaluate(self, action, constraints):
        available = constraints.get("time_available")
        if not available:
            return 0

        duration = action.get("duration", 0)
        return duration / available
