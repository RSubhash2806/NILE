# backend/vendors/cost_engine.py

"""
NILE Cost Engine
────────────────
Current implementation: Category-level price benchmarks
derived from real Bengaluru market observations.

Next layer (planned): ONDC Network Participant integration.
ONDC provides live menu + pricing data via the Beckn Protocol.
Registration and staging onboarding is in progress.

The abstraction below (get_cost_estimate) is the single
integration point. When ONDC is live, only this file changes.
The budget constraint engine, decision layer, and explain
layer remain completely unchanged.

ONDC Beckn Protocol reference:
https://ondc.org/
"""

# ── BENGALURU CATEGORY PRICE BENCHMARKS ──────────────────────────────────
#
# Source: Field observation + aggregated market data
# These represent realistic per-visit spend for a single person
# at a typical vendor in Bengaluru's mid-range segment.
#
# Format: category → (min, avg, max) in INR

CATEGORY_BENCHMARKS = {
    "restaurant":   (80,   150,  400),
    "fast_food":    (40,   80,   150),
    "cafe":         (60,   120,  250),
    "bakery":       (30,   60,   150),
    "pharmacy":     (20,   80,   500),
    "supermarket":  (50,   200,  1000),
    "convenience":  (20,   60,   200),
    "clothes":      (200,  600,  3000),
    "electronics":  (500,  1500, 8000),
    "mobile_phone": (300,  1200, 5000),
    "fuel":         (100,  500,  3000),
    "atm":          (0,    0,    0),
    "bank":         (0,    0,    0),
    "hospital":     (200,  500,  2000),
    "doctors":      (200,  400,  1000),
    "grocery":      (100,  300,  800),
}

DEFAULT_BENCHMARK = (50, 150, 500)


def get_cost_estimate(category: str, budget: int | None = None) -> dict:
    """
    Returns cost estimate for a vendor category.

    This is the ONDC integration point.
    When live menu data is available, this function
    receives vendor_id and fetches real prices from
    the ONDC network. Everything downstream stays identical.

    Args:
        category: vendor category string
        budget:   user's stated budget for this task (optional)

    Returns:
        dict with min, avg, max, feasible, source
    """

    benchmark = CATEGORY_BENCHMARKS.get(category, DEFAULT_BENCHMARK)
    min_cost, avg_cost, max_cost = benchmark

    feasible = True
    feasibility_note = None

    if budget is not None:
        if budget < min_cost:
            feasible = False
            feasibility_note = (
                f"Budget ₹{budget} is below minimum "
                f"spend of ₹{min_cost} for {category}. "
                f"Task may not be completable."
            )
        elif budget < avg_cost:
            feasibility_note = (
                f"Budget ₹{budget} is tight. "
                f"Average spend is ₹{avg_cost}. "
                f"Budget options available."
            )
        else:
            feasibility_note = (
                f"Budget ₹{budget} is sufficient. "
                f"Average spend ₹{avg_cost}."
            )

    return {
        "min_cost":         min_cost,
        "avg_cost":         avg_cost,
        "max_cost":         max_cost,
        "feasible":         feasible,
        "feasibility_note": feasibility_note,
        "source":           "benchmark_v1",
        # source = "ondc_live" when ONDC integration is active
    }


def total_estimated_spend(tasks: list) -> dict:
    """
    Computes total estimated spend across all tasks.
    Used by budget agent to validate overall feasibility.
    """
    total_min = 0
    total_avg = 0
    total_max = 0
    all_feasible = True
    task_breakdown = []

    for task in tasks:
        category = getattr(task, "category", "restaurant")
        budget   = getattr(task, "budget",   None)
        name     = getattr(task, "name",     category)

        estimate = get_cost_estimate(category, budget)

        total_min += estimate["min_cost"]
        total_avg += estimate["avg_cost"]
        total_max += estimate["max_cost"]

        if not estimate["feasible"]:
            all_feasible = False

        task_breakdown.append({
            "task":             name,
            "category":         category,
            "budget":           budget,
            "avg_cost":         estimate["avg_cost"],
            "feasible":         estimate["feasible"],
            "feasibility_note": estimate["feasibility_note"],
        })

    return {
        "total_min":       total_min,
        "total_avg":       total_avg,
        "total_max":       total_max,
        "all_feasible":    all_feasible,
        "task_breakdown":  task_breakdown,
    }