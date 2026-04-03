# backend/mcp/constraints/budget.py

from backend.vendors.cost_engine import total_estimated_spend


class BudgetConstraintService:

    def evaluate(self, action, constraints: dict) -> float:
        """
        Evaluates budget feasibility of the action.
        Returns a score between 0 (perfect) and 1 (over budget).
        """
        budget = constraints.get("budget")
        if not budget:
            return 0.0

        travel_cost = action.get("cost", 0)

        # Score based on travel cost alone
        # Vendor costs are evaluated separately via cost_engine
        score = travel_cost / budget if budget else 0.0

        return round(min(score, 1.0), 4)