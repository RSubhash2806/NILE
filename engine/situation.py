# backend/engine/situation.py

from typing import List, Optional
from dataclasses import dataclass, field
from backend.vendors.cost_engine import get_cost_estimate


@dataclass
class Task:
    name:     str
    category: str
    budget:   Optional[int] = None


class Situation:
    def __init__(self, raw: dict):
        self.intent     = raw.get("intent", "navigate")
        self.start_lat  = raw.get("start_lat")
        self.start_lng  = raw.get("start_lng")
        self.end_lat    = raw.get("end_lat")
        self.end_lng    = raw.get("end_lng")
        self.constraints = raw.get("constraints", {})

        self.tasks: List[Task] = [
            Task(
                name=t["name"],
                category=t["category"],
                budget=t.get("budget")
            )
            for t in raw.get("tasks", [])
        ]

        # Build CSG on initialization
        self.situation_graph = self._build_csg()

    def _build_csg(self) -> dict:
        """
        Canonical Situation Graph.
        Models goals, constraints, uncertainty, and pressure
        from the raw user intent.
        """

        # ── GOAL NODES ────────────────────────────────────────────
        goal_nodes = [
            {
                "task":     t.name,
                "category": t.category,
                "budget":   t.budget,
            }
            for t in self.tasks
        ]

        # ── CONSTRAINT CLAIMS ─────────────────────────────────────
        budget       = self.constraints.get("budget")
        time_limit   = self.constraints.get("time")

        constraint_claims = {
            "budget":     budget,
            "time_limit": time_limit,
            "hard_budget": budget is not None,
            "hard_time":   time_limit is not None,
        }

        # ── UNCERTAINTY MODELING ──────────────────────────────────
        uncertainty = self._model_uncertainty(budget, time_limit)

        # ── BEHAVIORAL SIGNALS ────────────────────────────────────
        behavioral_signals = self._infer_behavioral_signals(
            budget, time_limit
        )

        # ── TASK SEEDS ────────────────────────────────────────────
        task_seeds = self._build_task_seeds()

        return {
            "goal_nodes":         goal_nodes,
            "constraint_claims":  constraint_claims,
            "uncertainty":        uncertainty,
            "behavioral_signals": behavioral_signals,
            "task_seeds":         task_seeds,
        }

    def _model_uncertainty(self, budget, time_limit) -> dict:
        """
        Models real-world uncertainty in the situation.
        """
        # Vendor reliability: how likely vendors are open/available
        vendor_reliability = "high"
        if len(self.tasks) > 3:
            vendor_reliability = "moderate"
        if len(self.tasks) > 5:
            vendor_reliability = "low"

        # Time pressure
        if time_limit is None:
            time_pressure = "none"
        elif time_limit < 15:
            time_pressure = "high"
        elif time_limit < 30:
            time_pressure = "moderate"
        else:
            time_pressure = "low"

        # Budget pressure
        if budget is None:
            budget_pressure = "none"
        else:
            total_avg_cost = sum(
                get_cost_estimate(t.category, t.budget)["avg_cost"]
                for t in self.tasks
            )
            ratio = total_avg_cost / budget if budget else 0
            if ratio > 0.9:
                budget_pressure = "high"
            elif ratio > 0.6:
                budget_pressure = "moderate"
            else:
                budget_pressure = "low"

        return {
            "vendor_reliability": vendor_reliability,
            "time_pressure":      time_pressure,
            "budget_pressure":    budget_pressure,
            "failure_probability": self._estimate_failure_probability(
                vendor_reliability, time_pressure, budget_pressure
            ),
        }

    def _estimate_failure_probability(
        self, vendor_reliability, time_pressure, budget_pressure
    ) -> str:
        score = 0
        if vendor_reliability == "moderate": score += 1
        if vendor_reliability == "low":      score += 2
        if time_pressure      == "moderate": score += 1
        if time_pressure      == "high":     score += 2
        if budget_pressure    == "moderate": score += 1
        if budget_pressure    == "high":     score += 2

        if score == 0:   return "very_low"
        elif score <= 2: return "low"
        elif score <= 4: return "moderate"
        else:            return "high"

    def _infer_behavioral_signals(self, budget, time_limit) -> dict:
        """
        Infers behavioral context from the situation.
        """
        # Urgency: tight time or many tasks
        urgency = "normal"
        if time_limit and time_limit < 20:
            urgency = "high"
        elif len(self.tasks) >= 3:
            urgency = "elevated"

        # Decision complexity
        complexity = "simple"
        if len(self.tasks) == 2:
            complexity = "moderate"
        elif len(self.tasks) >= 3:
            complexity = "complex"

        # User autonomy hint
        autonomy = "suggest"
        if urgency == "high" and complexity == "simple":
            autonomy = "execute"

        return {
            "urgency":    urgency,
            "complexity": complexity,
            "autonomy":   autonomy,
        }

    def _build_task_seeds(self) -> list:
        """
        Enriches each task with cost intelligence
        before MCP enumeration begins.
        """
        seeds = []
        for t in self.tasks:
            estimate = get_cost_estimate(t.category, t.budget)
            seeds.append({
                "task":           t.name,
                "category":       t.category,
                "budget":         t.budget,
                "avg_cost":       estimate["avg_cost"],
                "feasible":       estimate["feasible"],
                "feasibility_note": estimate["feasibility_note"],
                "cost_source":    estimate["source"],
            })
        return seeds


class SituationNormalizer:
    def normalize(self, raw_request: dict) -> Situation:
        return Situation(raw_request)