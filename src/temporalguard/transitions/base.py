from __future__ import annotations
from abc import ABC, abstractmethod
from typing import Sequence
from temporalguard.models.pod import Pod
from temporalguard.models.policy import PolicyVersion
from temporalguard.models.state import CanonicalState
from temporalguard.models.transition import Action


class TransitionModel(ABC):
    """Abstract interface for finite operational rollout transition models."""

    @property
    @abstractmethod
    def model_name(self) -> str:
        """Name of the operational model (e.g. M0, M1, M2)."""
        pass

    @abstractmethod
    def get_initial_state(self) -> CanonicalState:
        """Returns the converged initial canonical state."""
        pass

    @abstractmethod
    def get_enabled_actions(self, state: CanonicalState) -> list[Action]:
        """Returns all enabled actions in the given state."""
        pass

    @abstractmethod
    def generate_successors(self, state: CanonicalState, action: Action) -> list[CanonicalState]:
        """Generates all valid successor canonical states resulting from action."""
        pass

    @abstractmethod
    def is_goal(self, state: CanonicalState) -> bool:
        """True if state is a target converged state."""
        pass

    def is_deadlock(self, state: CanonicalState) -> bool:
        """True if no actions are enabled and state is not a target goal."""
        return len(self.get_enabled_actions(state)) == 0 and not self.is_goal(state)

    @abstractmethod
    def get_effective_policies(self, state: CanonicalState, endpoint_qualified_name: str) -> list[PolicyVersion]:
        """Returns the list of active PolicyVersions compiled into the endpoint's view."""
        pass
