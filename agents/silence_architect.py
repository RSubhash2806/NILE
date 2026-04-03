# backend/agents/silence_architect.py


class SilenceArchitect:

    def decide(self, governed_actions):

        if not governed_actions:
            return {}

        chosen       = governed_actions[0]
        alternatives = governed_actions[1:3]

        return {
            "action":          chosen["action"],
            "vector":          chosen["vector"],
            "bias_score":      chosen["bias_score"],
            "irreversibility": chosen.get("irreversibility", {}),  # ← passthrough
            "alternatives": [
                {
                    "action": alt["action"],
                    "vector": alt["vector"],
                }
                for alt in alternatives
            ]
        }