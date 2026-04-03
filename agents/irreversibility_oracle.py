# backend/agents/irreversibility_oracle.py

from backend.vendors.cost_engine import get_cost_estimate

# Thresholds
BUDGET_COMMITMENT_THRESHOLD = 0.5   # flags if task > 50% of total budget
HIGH_SPEND_ABSOLUTE         = 500   # flags if single task avg > ₹500


class IrreversibilityOracle:
    """
    Assesses whether a proposed action contains
    commitments that are difficult or costly to reverse.

    Flags:
    - High spend relative to budget
    - High absolute spend categories
    - Multi-stop complexity

    Does NOT block decisions. Only annotates them.
    """

    def assess(self, ranked_actions: list) -> list:
        assessed = []

        for item in ranked_actions:
            action   = item["action"]
            vendors  = action.get("vendors", {})

            flags        = []
            flagged      = False
            overall_risk = "none"

            # ── CHECK 1: High spend tasks ──────────────────────────
            for task_name, candidates in vendors.items():
                if not candidates:
                    continue

                best      = candidates[0]
                category  = best.get("category", "")
                estimate  = get_cost_estimate(category)
                avg_cost  = estimate["avg_cost"]

                if avg_cost >= HIGH_SPEND_ABSOLUTE:
                    flagged = True
                    flags.append({
                        "type":   "high_spend",
                        "task":   task_name,
                        "vendor": best["name"],
                        "reason": (
                            f"Estimated spend ₹{avg_cost} for {category}. "
                            f"Above ₹{HIGH_SPEND_ABSOLUTE} threshold. "
                            f"Confirmation recommended before committing."
                        )
                    })

            # ── CHECK 2: Budget commitment ratio ──────────────────
            # Check if any single task consumes > 50% of total budget
            # This requires action-level budget context
            # We use vendor category avg as proxy
            total_avg = sum(
                get_cost_estimate(
                    candidates[0].get("category", "")
                )["avg_cost"]
                for candidates in vendors.values()
                if candidates
            )

            for task_name, candidates in vendors.items():
                if not candidates:
                    continue
                category = candidates[0].get("category", "")
                avg_cost = get_cost_estimate(category)["avg_cost"]
                if total_avg > 0:
                    ratio = avg_cost / total_avg
                    if ratio > BUDGET_COMMITMENT_THRESHOLD:
                        flagged = True
                        flags.append({
                            "type":   "budget_dominance",
                            "task":   task_name,
                            "reason": (
                                f"{task_name.title()} consumes "
                                f"{round(ratio * 100)}% of estimated spend. "
                                f"Dominant cost driver in this journey."
                            )
                        })

            # ── CHECK 3: Multi-stop complexity ────────────────────
            stop_count = sum(
                1 for c in vendors.values() if c
            )
            if stop_count >= 3:
                flagged = True
                flags.append({
                    "type":   "multi_stop_complexity",
                    "reason": (
                        f"{stop_count} stops planned. "
                        f"Journey complexity elevated. "
                        f"Time estimates may vary."
                    )
                })

            # ── OVERALL RISK LEVEL ────────────────────────────────
            if len(flags) == 0:
                overall_risk = "none"
                summary      = (
                    "All stops are detour-based. "
                    "No high-spend commitments. "
                    "Fully reversible journey."
                )
            elif len(flags) == 1:
                overall_risk = "low"
                summary      = (
                    "Minor commitment detected. "
                    "Proceeding with recommendation."
                )
            elif len(flags) == 2:
                overall_risk = "moderate"
                summary      = (
                    "Moderate commitment level. "
                    "Review flags before proceeding."
                )
            else:
                overall_risk = "high"
                summary      = (
                    "High commitment journey. "
                    "User confirmation strongly recommended."
                )

            item["irreversibility"] = {
                "flagged":      flagged,
                "overall_risk": overall_risk,
                "summary":      summary,
                "flags":        flags,
            }

            assessed.append(item)

        return assessed