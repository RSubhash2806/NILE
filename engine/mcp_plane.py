from backend.mcp.constraints.budget import BudgetConstraintService
from backend.mcp.constraints.time import TimeConstraintService
from backend.mcp.constraints.stress import StressConstraintService
from backend.mcp.constraints.risk import RiskConstraintService

from backend.mcp.enumerators.routing import RoutingService
from backend.mcp.enumerators.transport import TransportModeService
from backend.mcp.enumerators.itinerary import ItineraryService
from backend.mcp.enumerators.vendor import VendorService

from backend.mcp.signals.temporal import TemporalSignalService
from backend.mcp.signals.risk import RiskSignalService
from backend.mcp.signals.preference import PreferenceSignalService


class MCPPlane:
    """
    MCP Plane orchestrates:
    - action enumeration
    - signal collection
    - constraint exposure

    It does NOT own infrastructure.
    """

    def __init__(self, vendor_service: VendorService):
        # Constraints
        self.constraints = [
            BudgetConstraintService(),
            TimeConstraintService(),
            StressConstraintService(),
            RiskConstraintService(),
        ]

        # Enumerators
        self.routing = RoutingService()
        self.transport = TransportModeService()
        self.itinerary = ItineraryService()
        self.vendor = vendor_service

        # Signals
        self.temporal = TemporalSignalService()
        self.risk_signal = RiskSignalService()
        self.preference = PreferenceSignalService()

    def generate(self, situation):
        actions = []

        if situation.intent == "navigate":
            routes = self.routing.get_routes(situation)
            modes = self.transport.get_modes()
            actions = self.itinerary.compose(routes, modes)

            enriched = []
            for action in actions:
                enriched.append(
                    self.vendor.attach_vendor_data(action, situation)
                )

            actions = enriched

        signals = {
            **self.temporal.get(),
            **self.risk_signal.get(),
            **self.preference.get(),
        }

        return actions, signals, self.constraints
