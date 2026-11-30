from __future__ import annotations
from dataclasses import dataclass
from enum import Enum
from temporalguard.models.policy import PolicyIdentity
from temporalguard.models.state import CanonicalState, PendingEvent


class ActionType(str, Enum):
    SUBMIT_CREATE = "SUBMIT_CREATE"
    SUBMIT_REPLACE = "SUBMIT_REPLACE"
    SUBMIT_DELETE = "SUBMIT_DELETE"
    COMMIT_ENDPOINT = "COMMIT_ENDPOINT"
    WAIT_SYNC = "WAIT_SYNC"


@dataclass(frozen=True, slots=True)
class Action:
    """Action transitioning the system state."""
    action_type: ActionType
    op_id: int | None = None
    policy_identity: PolicyIdentity | None = None
    endpoint: str | None = None
    event: PendingEvent | None = None
    stage: int | None = None

    def __repr__(self) -> str:
        if self.action_type in (ActionType.SUBMIT_CREATE, ActionType.SUBMIT_REPLACE, ActionType.SUBMIT_DELETE):
            pol = self.policy_identity.qualified_name if self.policy_identity else "?"
            return f"Action({self.action_type.value} op={self.op_id} pol={pol})"
        elif self.action_type == ActionType.COMMIT_ENDPOINT:
            return f"Action(COMMIT_ENDPOINT evt={self.event.event_id if self.event else '?'})"
        elif self.action_type == ActionType.WAIT_SYNC:
            return f"Action(WAIT_SYNC stage={self.stage})"
        return f"Action({self.action_type.value})"


@dataclass(frozen=True, slots=True)
class Transition:
    """Directed transition from source to target under action."""
    source_state: CanonicalState
    action: Action
    target_state: CanonicalState
