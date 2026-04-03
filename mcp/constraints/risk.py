class RiskConstraintService:

    def evaluate(self, action, constraints):
        tolerance = constraints.get("risk_tolerance", 0.5)
        action_risk = action.get("risk", 0.3)

        return action_risk * (1 - tolerance)
