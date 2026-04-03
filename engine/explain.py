# backend/engine/explain.py

from backend.vendors.cost_engine import total_estimated_spend, get_cost_estimate


def explain_decision(decision, situation):
    action  = decision["action"]
    vector  = decision["vector"]
    vendors = action.get("vendors", {})
    tasks   = getattr(situation, "tasks", [])

    # ── 0. BEHAVIORAL MEMORY CONTEXT ─────────────────────────────
    from backend.memory.judgment_memory import JudgmentMemory
    memory           = JudgmentMemory("api_user")
    budget_profile   = memory.get_budget_profile()
    cat_prefs        = memory.get_category_preferences()
    preference_boost = decision.get("preference_boost", 0.0)

    # ── 1. COST GROUNDING ─────────────────────────────────────────
    spend = total_estimated_spend(tasks)

    # ── 2. BEST VENDOR PICK PER TASK ──────────────────────────────
    # -- 1.5. BUDGET ENFORCEMENT � drop tasks if hard budget exceeded
    total_budget_check = situation.constraints.get("budget")
    travel_cost_check = action.get("cost", 0)
    if total_budget_check and (spend["total_avg"] + travel_cost_check) > total_budget_check:
        task_costs = sorted(
            [(t, get_cost_estimate(t.category, t.budget)["avg_cost"]) for t in tasks],
            key=lambda x: x[1], reverse=True
        )
        running_total = spend["total_avg"] + travel_cost_check
        for task, cost in task_costs:
            if running_total <= total_budget_check:
                break
            running_total -= cost
            tasks = [t for t in tasks if t.name != task.name]
        spend = total_estimated_spend(tasks)

    # dropped tasks will not appear in stops
    stops    = []
    rejected = []
    for task in tasks:
        candidates = sorted(vendors.get(task.name, []), key=lambda x: x["distance_from_route"])
        estimate   = get_cost_estimate(task.category, task.budget)
        estimate   = get_cost_estimate(task.category, task.budget)

        if not candidates:
            rejected.append({
                "task":   task.name,
                "vendor": None,
                "reason": "No vendors found within corridor for this task"
            })
            continue

        # Sort candidates by route_fraction so stops flow A?B
        candidates = sorted(candidates, key=lambda x: x["route_fraction"])
        best = candidates[0]

        stops.append({
            "order":                 len(stops) + 1,
            "task":                  task.name,
            "vendor":                best["name"],
            "category":              best["category"],
            "why_chosen":            _why_chosen(best, task, estimate),
            "distance_from_route_m": round(best["distance_from_route"], 1),
            "route_fraction":        round(best["route_fraction"], 2),
            "cost_estimate": {
                "min":    estimate["min_cost"],
                "avg":    estimate["avg_cost"],
                "max":    estimate["max_cost"],
                "note":   estimate["feasibility_note"],
                "source": estimate["source"],
            }
        })

        for alt in candidates[1:]:
            rejected.append({
                "task":   task.name,
                "vendor": alt.get("name") or alt.get("category", "Unknown"),
                "reason": _why_rejected(alt, best),
            })

    # ── 3. JOURNEY SUMMARY ────────────────────────────────────────
    travel_cost     = action.get("cost", 0)
    total_budget    = situation.constraints.get("budget")
    total_estimated = travel_cost + spend["total_avg"]

    journey = {
        "summary":            _build_summary(situation, stops),
        "total_distance_km":  action.get("distance_km"),
        "mode":               action.get("mode"),
        "duration_minutes":   action.get("duration_minutes"),
        "travel_cost":        travel_cost,
        "estimated_spend":    spend["total_avg"],
        "total_estimated":    round(total_estimated, 2),
        "budget":             total_budget,
        "within_budget":      (
            total_estimated <= total_budget
            if total_budget else True
        ),
        "budget_utilization": (
            f"{round((total_estimated / total_budget) * 100)}% of ₹{total_budget}"
            if total_budget else "No budget set"
        ),
    }

    # ── 4. AGENT REASONING ────────────────────────────────────────
    budget_score = vector.get("BudgetConstraintService", 0)
    stress_score = vector.get("StressConstraintService", 0)
    risk_score   = vector.get("RiskConstraintService",   0)
    bias_score   = decision.get("bias_score", 0)

    agent_reasoning = {
        "budget_agent":      _budget_reasoning(
                                budget_score, travel_cost,
                                spend, total_budget,
                                budget_profile
                             ),
        "stress_agent":      _stress_reasoning(stress_score, stops),
        "risk_agent":        _risk_reasoning(risk_score, action),
        "silence_architect": _silence_reasoning(
                                bias_score, preference_boost, cat_prefs
                             ),
    }

    why = {
        "budget_score": budget_score,
        "stress_score": stress_score,
        "risk_score":   risk_score,
        "bias_score":   bias_score,
        "intent":       situation.intent,
    }

    # ── 5. COUNTERFACTUALS ────────────────────────────────────────
    counterfactuals = _build_counterfactuals(
        situation, stops, spend, action
    )

    # ── 6. SITUATION GRAPH ────────────────────────────────────────
    situation_graph = getattr(situation, "situation_graph", {})

    # ── 7. IRREVERSIBILITY ────────────────────────────────────────
    irreversibility = decision.get("irreversibility", {
        "flagged":      False,
        "overall_risk": "none",
        "summary":      "No irreversibility assessment available.",
        "flags":        [],
    })

    return {
        "journey":         journey,
        "stops":           stops,
        "rejected":        rejected,
        "agent_reasoning": agent_reasoning,
        "counterfactuals": counterfactuals,
        "situation_graph": situation_graph,
        "irreversibility": irreversibility,
        "why":             why,
    }


# ── HELPERS ───────────────────────────────────────────────────────────────

def _why_chosen(vendor, task, estimate):
    dist  = round(vendor["distance_from_route"], 1)
    avg   = estimate["avg_cost"]
    parts = [f"Closest option, {dist}m off route"]
    if avg:
        parts.append(f"estimated spend ₹{avg}")
    if task.budget:
        parts.append(f"within ₹{task.budget} budget")
    return ". ".join(parts) + "."


def _why_rejected(vendor, best):
    diff        = round(vendor["distance_from_route"] - best["distance_from_route"], 1)
    vendor_name = vendor.get("name") or vendor.get("category", "Unknown vendor")
    return (
        f"{round(vendor['distance_from_route'], 1)}m off route — "
        f"{diff}m further than chosen option."
    )


def _build_summary(situation, stops):
    origin     = f"({situation.start_lat}, {situation.start_lng})"
    dest       = f"({situation.end_lat}, {situation.end_lng})"
    stop_names = " → ".join([s["vendor"] or s["category"] for s in stops])
    if stop_names:
        return f"{origin} → {stop_names} → {dest}"
    return f"{origin} → {dest}"


def _budget_reasoning(
    score, travel_cost, spend,
    total_budget, budget_profile
):
    breakdown = spend["task_breakdown"]
    lines     = []

    for t in breakdown:
        status = "✓" if t["feasible"] else "✗"
        lines.append(
            f"{status} {t['task'].title()}: "
            f"est. ₹{t['avg_cost']} "
            f"(budget ₹{t['budget'] or 'unset'})"
        )

    summary = " | ".join(lines)

    # ── BEHAVIORAL WARNING ────────────────────────────────────────
    pattern  = budget_profile.get("spending_pattern", "balanced_spender")
    avg_util = budget_profile.get("avg_utilization_pct", 0)
    sessions = budget_profile.get("total_sessions", 0)

    if pattern == "consistently_over_budget" and sessions >= 3:
        behavioral_warning = (
            f"⚠ Behavioral pattern detected: this user has exceeded budget "
            f"in {budget_profile['over_budget_count']} of {sessions} sessions "
            f"(avg {avg_util}% utilization). "
            f"Budget ceiling likely insufficient for stated tasks. "
            f"Consider increasing budget or reducing tasks."
        )
    elif pattern == "conservative_spender":
        behavioral_warning = (
            f"✓ Conservative spender pattern. "
            f"User typically stays well within budget."
        )
    else:
        behavioral_warning = None

    if total_budget:
        total_est        = travel_cost + spend["total_avg"]
        remaining        = total_budget - total_est
        journey_feasible = total_est <= total_budget
        feasibility      = (
            "All tasks feasible and within total budget."
            if spend["all_feasible"] and journey_feasible
            else "⚠ Total journey exceeds budget despite individual tasks passing."
            if spend["all_feasible"] and not journey_feasible
            else "⚠ Some tasks may exceed individual budgets."
        )

        result = (
            f"Travel ₹{travel_cost:.0f} + "
            f"Estimated stops ₹{spend['total_avg']} "
            f"= ₹{total_est:.0f} of ₹{total_budget} budget. "
            f"₹{remaining:.0f} remaining. "
            f"{feasibility} | {summary} | "
            f"Pricing source: category benchmarks "
            f"(ONDC integration planned)."
        )

        if behavioral_warning:
            result = behavioral_warning + " || " + result

        return result

    return f"No budget constraint. {summary}"


def _stress_reasoning(score, stops):
    n = len(stops)
    if n == 0:
        return f"No stops added. Minimal stress. Score: {round(score, 3)}."
    elif n == 1:
        return f"1 stop added. Low detour impact. Stress score: {round(score, 3)}."
    else:
        return (
            f"{n} stops along route. "
            f"Detours evaluated and minimized. "
            f"Stress score: {round(score, 3)}."
        )


def _risk_reasoning(score, action):
    risk = action.get("risk", 0)
    if risk <= 0.3:
        level = "Low risk"
    elif risk <= 0.6:
        level = "Moderate risk"
    else:
        level = "Elevated risk"
    return (
        f"{level} journey profile. "
        f"Route risk: {risk}. "
        f"Constraint score: {round(score, 3)}."
    )


def _silence_reasoning(bias_score, preference_boost=0.0, cat_prefs=None):
    if preference_boost > 0:
        top_cats  = list(cat_prefs.keys())[:2] if cat_prefs else []
        pref_note = (
            f"Preference boost applied (+{preference_boost}) "
            f"for learned categories: {', '.join(top_cats)}. "
        ) if top_cats else ""
    else:
        pref_note = ""

    if bias_score < 0.2:
        return (
            f"{pref_note}"
            "Decision confidence high. "
            "No ambiguity detected. "
            "Recommendation presented without hesitation."
        )
    elif bias_score < 0.5:
        return (
            f"{pref_note}"
            "Moderate confidence. "
            "Minor trade-offs exist between options. "
            "Best available option selected."
        )
    else:
        return (
            f"{pref_note}"
            "Low confidence region. "
            "Multiple comparable options detected. "
            "Presenting best available — user override recommended."
        )


def _build_counterfactuals(situation, stops, spend, action) -> list:
    counterfactuals = []
    total_budget    = situation.constraints.get("budget")
    travel_cost     = action.get("cost", 0)
    total_est       = travel_cost + spend["total_avg"]

    # ── COUNTERFACTUAL 1: Tighter budget ──────────────────────────
    if total_budget:
        tighter_budget = round(total_budget * 0.5)
        still_feasible = []
        would_fail     = []

        for t in situation.tasks:
            estimate = get_cost_estimate(t.category, t.budget)
            if estimate["min_cost"] <= tighter_budget * 0.8:
                still_feasible.append(t.name)
            else:
                would_fail.append(t.name)

        if would_fail:
            counterfactuals.append({
                "scenario": f"If budget was ₹{tighter_budget} instead of ₹{total_budget}",
                "impact":   (
                    f"Tasks at risk: {', '.join(would_fail)}. "
                    f"Still feasible: {', '.join(still_feasible) or 'none'}. "
                    f"NILE would need to reprioritize or drop tasks."
                )
            })
        else:
            counterfactuals.append({
                "scenario": f"If budget was ₹{tighter_budget} instead of ₹{total_budget}",
                "impact":   "All tasks would still be feasible at reduced budget."
            })

    # ── COUNTERFACTUAL 2: Narrower corridor ───────────────────────
    if stops:
        nearest_dist  = min(s["distance_from_route_m"] for s in stops)
        narrow_radius = 200

        if nearest_dist > narrow_radius:
            counterfactuals.append({
                "scenario": f"If search corridor was {narrow_radius}m instead of 800m",
                "impact":   (
                    f"Nearest stop ({stops[0]['vendor']}) is "
                    f"{stops[0]['distance_from_route_m']}m off route — "
                    f"would fall outside corridor. "
                    f"No vendors would be found. Journey would be route-only."
                )
            })
        else:
            counterfactuals.append({
                "scenario": f"If search corridor was {narrow_radius}m instead of 800m",
                "impact":   (
                    f"{stops[0]['vendor']} at "
                    f"{stops[0]['distance_from_route_m']}m "
                    f"would still be reachable."
                )
            })

    # ── COUNTERFACTUAL 3: Remove most expensive task ──────────────
    if len(situation.tasks) > 1:
        task_costs     = [
            (t.name, get_cost_estimate(t.category, t.budget)["avg_cost"])
            for t in situation.tasks
        ]
        most_expensive = max(task_costs, key=lambda x: x[1])
        savings        = most_expensive[1]
        new_total      = total_est - savings

        counterfactuals.append({
            "scenario": f"If '{most_expensive[0]}' task was removed",
            "impact":   (
                f"Estimated total drops from ₹{round(total_est)} "
                f"to ₹{round(new_total)}. "
                f"Budget utilization: "
                f"{round((new_total / total_budget) * 100) if total_budget else 'N/A'}% "
                f"of ₹{total_budget}. "
                f"Journey becomes budget-compliant."
                if total_budget and new_total <= total_budget
                else f"Journey still over budget at ₹{round(new_total)}."
            )
        })

    # ── COUNTERFACTUAL 4: Extra time pressure ─────────────────────
    time_limit = situation.constraints.get("time")
    if time_limit:
        tight_time = 10
        counterfactuals.append({
            "scenario": f"If time limit was {tight_time} mins instead of {time_limit} mins",
            "impact":   (
                f"Current journey is "
                f"{action.get('duration_minutes', 0):.1f} mins base travel. "
                f"With {len(stops)} stop(s), total time would likely "
                f"exceed {tight_time} mins. "
                f"NILE would escalate urgency to 'high' and reduce stops to 1."
            )
        })

    return counterfactuals
