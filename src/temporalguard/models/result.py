from __future__ import annotations
from dataclasses import dataclass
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


@dataclass(frozen=True, slots=True)
class SearchMetrics:
    """Exploration metrics recorded during verification."""
    unique_states: int = 0
    expanded_states: int = 0
    generated_transitions: int = 0
    invariant_evaluations: int = 0
    certified_regions: int = 0
    runtime_ns: int = 0
    timeout_triggered: bool = False
    state_limit_triggered: bool = False

    def to_dict(self) -> dict[str, Any]:
        return {
            "unique_states": self.unique_states,
            "expanded_states": self.expanded_states,
            "generated_transitions": self.generated_transitions,
            "invariant_evaluations": self.invariant_evaluations,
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
    metrics: SearchMetrics = SearchMetrics()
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
