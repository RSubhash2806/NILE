class TransportModeService:

    def get_modes(self):
        return [
            {"mode": "Metro", "cost": 35, "stress": 0.2, "risk": 0.2},
            {"mode": "Bus", "cost": 20, "stress": 0.4, "risk": 0.4},
            {"mode": "Cab", "cost": 150, "stress": 0.3, "risk": 0.3},
        ]
