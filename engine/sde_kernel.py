class SDEKernel:

    def evaluate(self, actions, constraints, signals, situation):
        evaluated = []

        for action in actions:
            vector = {}

            # --- Constraint evaluation (multi-dimensional)
            for constraint in constraints:
                name = constraint.__class__.__name__
                vector[name] = constraint.evaluate(
                    action,
                    situation.constraints
                )

            # --- Signal modulation (non-destructive)
            if "RiskConstraintService" in vector:
                vector["RiskConstraintService"] += (
                    action["risk"] * signals.get("weather_risk", 0)
                )

            if "TimeConstraintService" in vector:
                vector["TimeConstraintService"] *= (
                    signals.get("traffic_multiplier", 1)
                )

            evaluated.append({
                "action": action,
                "vector": vector
            })

        return self._pareto_filter(evaluated)

    # ----------------------------------------------------

    def _pareto_filter(self, evaluated):
        pareto_front = []

        for candidate in evaluated:
            dominated = False

            for other in evaluated:
                if other is candidate:
                    continue

                if self._dominates(other["vector"], candidate["vector"]):
                    dominated = True
                    break

            if not dominated:
                pareto_front.append(candidate)

        return pareto_front

    # ----------------------------------------------------

    def _dominates(self, a, b):
        keys = a.keys()

        better_or_equal = all(a[k] <= b[k] for k in keys)
        strictly_better = any(a[k] < b[k] for k in keys)

        return better_or_equal and strictly_better
