class StressConstraintService:

    def evaluate(self, action, constraints):
        tolerance = constraints.get("stress_tolerance", 0.5)
        action_stress = action.get("stress", 0.3)

        return action_stress * (1 - tolerance)
