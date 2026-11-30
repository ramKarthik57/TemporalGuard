from __future__ import annotations
from dataclasses import dataclass, field
from enum import Enum
from typing import Any
from temporalguard.models.counterexample import CounterexampleTrace


class VerificationStatus(str, Enum):
    SAFE_WITHIN_MODEL = "SAFE_WITHIN_MODEL"
    UNSAFE_WITHIN_MODEL = "UNSAFE_WITHIN_MODEL"
    UNKNOWN = "UNKNOWN"
    INVALID_INPUT = "INVALID_INPUT"
    UNSUPPORTED_FEATURE = "UNSUPPORTED_FEATURE"
    MODEL_ASSUMPTION_VIOLATION = "MODEL_ASSUMPTION_VIOLATION"


@dataclass(slots=True)
class SearchMetrics:
    """
    Standardized exploration metrics recorded across all verification engines.
    Every counter has an unambiguous, formally documented increment point:
      - states_discovered: Total unique canonical states added to visited/frontier (including initial state).
      - states_expanded: Total states dequeued from frontier and had enabled actions generated.
      - states_evaluated: Total states on which invariant set I(s) was evaluated.
      - transitions_generated: Total outgoing transitions produced across all expanded actions.
      - duplicate_successors: Successor states generated that were already in the visited set.
      - maximum_frontier_size: Peak queue length of unexpanded states in frontier.
      - goal_states_observed: Total target converged states reached during search.
      - deadlocks_observed: Non-goal terminal states with 0 enabled actions encountered.
      - certified_regions: Total future sub-trees certified safe via conservative envelopes without expansion.
      - runtime_ns: Monotonic execution time in nanoseconds.
      - timeout_triggered: True if search halted due to wall-clock limit.
      - state_limit_triggered: True if search halted due to maximum states threshold.
    """
    states_discovered: int = 0
    states_expanded: int = 0
    states_evaluated: int = 0
    transitions_generated: int = 0
    duplicate_successors: int = 0
    maximum_frontier_size: int = 0
    goal_states_observed: int = 0
    deadlocks_observed: int = 0
    certified_regions: int = 0
    runtime_ns: int = 0
    timeout_triggered: bool = False
    state_limit_triggered: bool = False

    @property
    def unique_states(self) -> int:
        """Backward-compatible alias for states_discovered."""
        return self.states_discovered

    def to_dict(self) -> dict[str, Any]:
        return {
            "states_discovered": self.states_discovered,
            "states_expanded": self.states_expanded,
            "states_evaluated": self.states_evaluated,
            "transitions_generated": self.transitions_generated,
            "duplicate_successors": self.duplicate_successors,
            "maximum_frontier_size": self.maximum_frontier_size,
            "goal_states_observed": self.goal_states_observed,
            "deadlocks_observed": self.deadlocks_observed,
            "certified_regions": self.certified_regions,
            "runtime_ms": round(self.runtime_ns / 1_000_000, 3),
            "timeout_triggered": self.timeout_triggered,
            "state_limit_triggered": self.state_limit_triggered,
        }


@dataclass(frozen=True, slots=True)
class VerificationResult:
    """Complete structured verification result."""
    status: VerificationStatus
    model_name: str
    scenario_id: str
    algorithm: str
    counterexample: CounterexampleTrace | None = None
    reason: str | None = None
    metrics: SearchMetrics = field(default_factory=SearchMetrics)
    assumptions: tuple[str, ...] = ()

    @property
    def is_safe(self) -> bool:
        return self.status == VerificationStatus.SAFE_WITHIN_MODEL

    @property
    def is_unsafe(self) -> bool:
        return self.status == VerificationStatus.UNSAFE_WITHIN_MODEL

    def to_dict(self) -> dict[str, Any]:
        res = {
            "status": self.status.value,
            "model": self.model_name,
            "scenario_id": self.scenario_id,
            "algorithm": self.algorithm,
            "reason": self.reason,
            "metrics": self.metrics.to_dict(),
            "assumptions": list(self.assumptions),
        }
        if self.counterexample:
            res["counterexample"] = self.counterexample.to_dict()
        return res
