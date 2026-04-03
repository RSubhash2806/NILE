# backend/agents/judgment_governor.py

from backend.memory.judgment_memory import JudgmentMemory


class JudgmentGovernor:

    def __init__(self, user_id: str):
        self.memory = JudgmentMemory(user_id)

    def govern(self, pareto_actions: list) -> list:

        if not pareto_actions:
            return pareto_actions

        bias  = self.memory.get_bias()
        prefs = self.memory.get_category_preferences()

        scored = []

        for item in pareto_actions:
            vector = item["vector"]

            # ── CONSTRAINT BIAS SCORE (existing) ──────────────────
            bias_score = 0
            for key in vector:
                bias_score += vector[key] * bias.get(key, 0)

            # ── CATEGORY PREFERENCE BOOST (new) ───────────────────
            # If vendors in this action match preferred categories,
            # reduce bias_score slightly (lower = better rank)
            vendors = item["action"].get("vendors", {})
            preference_boost = 0.0

            for task_name, candidates in vendors.items():
                if candidates:
                    category = candidates[0].get("category", "")
                    pref     = prefs.get(category, {})
                    score    = pref.get("preference_score", 0.0)
                    preference_boost += score * 0.05  # small nudge

            # Subtract boost — preferred categories rank higher
            bias_score = max(0.0, bias_score - preference_boost)

            scored.append({
                "action":          item["action"],
                "vector":          vector,
                "bias_score":      bias_score,
                "irreversibility": item.get("irreversibility", {}),
                "preference_boost": round(preference_boost, 4),
            })

        ranked = sorted(scored, key=lambda x: x["bias_score"])

        self.memory.update(ranked[0]["vector"])

        return ranked