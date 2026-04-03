# backend/agents/base.py

from abc import ABC, abstractmethod
from backend.engine.models import Action, DecisionContext, AgentEvaluation


class BaseAgent(ABC):

    @abstractmethod
    def evaluate(self, action: Action, context: DecisionContext) -> AgentEvaluation:
        pass
