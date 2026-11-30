from __future__ import annotations
from dataclasses import dataclass
from typing import Any
from temporalguard.models.flow import Flow
from temporalguard.models.state import CanonicalState
from temporalguard.models.transition import Action


@dataclass(frozen=True, slots=True)
class CounterexampleStep:
    """A single execution step in a counterexample trace."""
    step_index: int
    action: Action
    resulting_state: CanonicalState
    egress_decision: bool
    ingress_decision: bool
    effective_allowed: bool

    def to_dict(self) -> dict[str, Any]:
        return {
            "step": self.step_index,
            "action": repr(self.action),
            "egress_decision": self.egress_decision,
            "ingress_decision": self.ingress_decision,
            "effective_allowed": self.effective_allowed,
        }


@dataclass(frozen=True, slots=True)
class CounterexampleTrace:
    """Ordered witness trace demonstrating a security invariant violation."""
    invariant_id: str
    violating_flow: Flow
    initial_state: CanonicalState
    steps: tuple[CounterexampleStep, ...]
    final_violating_state: CanonicalState
    model_name: str

    def to_dict(self) -> dict[str, Any]:
        return {
            "invariant_id": self.invariant_id,
            "violating_flow": {
                "source": self.violating_flow.source_qualified_name,
                "destination": self.violating_flow.destination_qualified_name,
                "protocol": self.violating_flow.protocol,
                "port": self.violating_flow.destination_port,
            },
            "model": self.model_name,
            "trace_length": len(self.steps),
            "steps": [s.to_dict() for s in self.steps],
        }
