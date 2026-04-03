# backend/memory/judgment_memory.py

import json
import os
from datetime import datetime


class JudgmentMemory:
    """
    Persistent behavioral memory per user.

    Tracks:
    - Constraint bias (existing)
    - Category preferences (new)
    - Budget behavior patterns (new)
    - Session history (new)
    - Vendor acceptance/rejection patterns (new)
    """

    def __init__(self, user_id: str):
        self.user_id   = str(user_id)
        self.base_path = os.path.join(
            os.path.dirname(__file__), "users"
        )
        os.makedirs(self.base_path, exist_ok=True)

        self.path   = os.path.join(
            self.base_path, f"{self.user_id}.json"
        )
        self.data   = self._load()
        self.memory = self.data["constraint_bias"]
        self.count  = self.data["session_count"]

    # ── LOAD / SAVE ───────────────────────────────────────────────

    def _default_data(self) -> dict:
        return {
            "user_id":         self.user_id,
            "session_count":   0,
            "constraint_bias": {
                "BudgetConstraintService": 0.0,
                "TimeConstraintService":   0.0,
                "StressConstraintService": 0.0,
                "RiskConstraintService":   0.0,
            },
            "category_preferences": {},
            "budget_behavior": {
                "over_budget_count":   0,
                "under_budget_count":  0,
                "avg_utilization_pct": 0.0,
                "total_sessions":      0,
            },
            "vendor_history": [],
            "session_log":    [],
        }

    def _load(self) -> dict:
        if not os.path.exists(self.path):
            return self._default_data()

        with open(self.path, "r") as f:
            data = json.load(f)

        # backward compat — old format
        if "memory" in data and "count" in data:
            migrated = self._default_data()
            migrated["constraint_bias"] = data["memory"]
            migrated["session_count"]   = data["count"]
            return migrated

        return data

    def save(self):
        with open(self.path, "w") as f:
            json.dump(self.data, f, indent=4)

    # ── CONSTRAINT BIAS (existing behavior preserved) ─────────────

    def update(self, vector: dict):
        """
        Updates running average of constraint scores.
        Called by JudgmentGovernor after every decision.
        """
        self.count += 1
        self.data["session_count"] = self.count

        for key in vector:
            previous  = self.memory.get(key, 0.0)
            new_value = (
                (previous * (self.count - 1)) + vector[key]
            ) / self.count
            self.memory[key] = new_value

        self.data["constraint_bias"] = self.memory
        self.save()

    def get_bias(self) -> dict:
        return self.memory

    # ── CATEGORY PREFERENCES ──────────────────────────────────────

    def record_category_chosen(self, category: str):
        """
        Increments preference score for a chosen vendor category.
        Called when a vendor stop is committed.
        """
        prefs = self.data["category_preferences"]
        prefs[category] = prefs.get(category, 0) + 1
        self.data["category_preferences"] = prefs
        self.save()

    def get_category_preferences(self) -> dict:
        """
        Returns categories ranked by frequency of choice.
        """
        prefs  = self.data["category_preferences"]
        total  = sum(prefs.values()) or 1
        return {
            k: {
                "count": v,
                "preference_score": round(v / total, 3)
            }
            for k, v in sorted(
                prefs.items(), key=lambda x: x[1], reverse=True
            )
        }

    # ── BUDGET BEHAVIOR ───────────────────────────────────────────

    def record_budget_outcome(
        self,
        within_budget: bool,
        utilization_pct: float
    ):
        """
        Tracks whether the user consistently goes over/under budget.
        """
        bb = self.data["budget_behavior"]
        bb["total_sessions"] += 1

        if within_budget:
            bb["under_budget_count"] += 1
        else:
            bb["over_budget_count"] += 1

        # Running average utilization
        n   = bb["total_sessions"]
        avg = bb["avg_utilization_pct"]
        bb["avg_utilization_pct"] = round(
            ((avg * (n - 1)) + utilization_pct) / n, 2
        )

        self.data["budget_behavior"] = bb
        self.save()

    def get_budget_profile(self) -> dict:
        bb    = self.data["budget_behavior"]
        total = bb["total_sessions"] or 1

        over_rate  = round(bb["over_budget_count"]  / total, 2)
        under_rate = round(bb["under_budget_count"] / total, 2)

        if over_rate > 0.6:
            pattern = "consistently_over_budget"
        elif under_rate > 0.8:
            pattern = "conservative_spender"
        else:
            pattern = "balanced_spender"

        return {
            **bb,
            "over_budget_rate":  over_rate,
            "under_budget_rate": under_rate,
            "spending_pattern":  pattern,
        }

    # ── VENDOR HISTORY ────────────────────────────────────────────

    def record_vendor_chosen(
        self,
        vendor_name: str,
        category:    str,
        task:        str,
        distance_m:  float
    ):
        """
        Records which vendor was chosen for a task.
        Builds a history of user vendor preferences over time.
        """
        self.data["vendor_history"].append({
            "vendor":     vendor_name,
            "category":   category,
            "task":       task,
            "distance_m": distance_m,
            "timestamp":  datetime.now().isoformat(),
        })

        # Keep last 50 vendor choices
        self.data["vendor_history"] = (
            self.data["vendor_history"][-50:]
        )
        self.save()

    def get_vendor_history(self) -> list:
        return self.data["vendor_history"]

    # ── SESSION LOG ───────────────────────────────────────────────

    def log_session(
        self,
        intent:          str,
        task_count:      int,
        within_budget:   bool,
        stop_count:      int,
        budget_pressure: str,
    ):
        """
        Records a summary of each session.
        Used for longitudinal behavioral fingerprinting.
        """
        self.data["session_log"].append({
            "session":        self.count,
            "intent":         intent,
            "task_count":     task_count,
            "within_budget":  within_budget,
            "stop_count":     stop_count,
            "budget_pressure": budget_pressure,
            "timestamp":      datetime.now().isoformat(),
        })

        # Keep last 20 sessions
        self.data["session_log"] = self.data["session_log"][-20:]
        self.save()

    def get_behavioral_fingerprint(self) -> dict:
        """
        Summarizes user behavioral identity across sessions.
        """
        return {
            "session_count":        self.count,
            "category_preferences": self.get_category_preferences(),
            "budget_profile":       self.get_budget_profile(),
            "recent_sessions":      self.data["session_log"][-5:],
            "constraint_bias":      self.memory,
        }