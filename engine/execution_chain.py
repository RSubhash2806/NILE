# backend/engine/execution_chain.py

from backend.engine.situation import SituationNormalizer
from backend.engine.mcp_plane import MCPPlane
from backend.engine.explain import explain_decision
from backend.engine.sde_kernel import SDEKernel

from backend.agents.irreversibility_oracle import IrreversibilityOracle
from backend.agents.judgment_governor import JudgmentGovernor
from backend.agents.silence_architect import SilenceArchitect

from backend.vendors.osm_store import OSMVendorStore
from backend.vendors.cost_engine import total_estimated_spend
from backend.mcp.enumerators.vendor import VendorService
from backend.infra.db import SessionLocal


class NileExecutionChain:
    """
    ExecutionChain is the composition root.
    It wires infrastructure → services → reasoning layers.
    """

    def __init__(self, user_id: str):
        self.normalizer = SituationNormalizer()

        # ✅ DB session (per request lifecycle)
        db = SessionLocal()

        # ✅ Vendor infra wiring (REAL DB, not None)
        vendor_store   = OSMVendorStore(db_session=db)
        vendor_service = VendorService(vendor_store)

        # ✅ MCP plane receives fully wired services
        self.mcp = MCPPlane(vendor_service)

        # Reasoning layers
        self.sde      = SDEKernel()
        self.oracle   = IrreversibilityOracle()
        self.governor = JudgmentGovernor(user_id)
        self.silence  = SilenceArchitect()

    def execute(self, raw_request: dict):
        situation = self.normalizer.normalize(raw_request)

        actions, signals, constraints = self.mcp.generate(situation)

        ranked      = self.sde.evaluate(actions, constraints, signals, situation)
        post_oracle = self.oracle.assess(ranked)
        governed    = self.governor.govern(post_oracle)
        final       = self.silence.decide(governed)

        # ── FEED OUTCOMES BACK INTO MEMORY ────────────────────────
        self._record_outcomes(final, situation)

        return explain_decision(final, situation)

    def _record_outcomes(self, final: dict, situation):
        """
        After every decision, feed behavioral signals back into memory.
        This is what makes NILE learn across sessions.
        """
        memory  = self.governor.memory
        action  = final.get("action", {})
        vendors = action.get("vendors", {})
        tasks   = getattr(situation, "tasks", [])

        # 1. Record category preferences + vendor history
        for task_name, candidates in vendors.items():
            if candidates:
                best = candidates[0]
                memory.record_category_chosen(best["category"])
                memory.record_vendor_chosen(
                    vendor_name = best["name"],
                    category    = best["category"],
                    task        = task_name,
                    distance_m  = best["distance_from_route"],
                )

        # 2. Record budget outcome
        total_budget  = situation.constraints.get("budget")
        travel_cost   = action.get("cost", 0)
        spend         = total_estimated_spend(tasks)
        total_est     = travel_cost + spend["total_avg"]
        within_budget = (
            total_est <= total_budget if total_budget else True
        )
        utilization   = (
            round((total_est / total_budget) * 100, 1)
            if total_budget else 0.0
        )

        memory.record_budget_outcome(within_budget, utilization)

        # 3. Log session
        graph           = getattr(situation, "situation_graph", {})
        budget_pressure = graph.get(
            "uncertainty", {}
        ).get("budget_pressure", "unknown")

        memory.log_session(
            intent          = situation.intent,
            task_count      = len(tasks),
            within_budget   = within_budget,
            stop_count      = sum(
                1 for c in vendors.values() if c
            ),
            budget_pressure = budget_pressure,
        )