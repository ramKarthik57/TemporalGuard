from __future__ import annotations
from dataclasses import dataclass, field
from enum import Enum
from typing import Sequence, Mapping, Any
import hashlib
import json

from temporalguard.models.counterexample import CounterexampleTrace


class PlanningStatus(str, Enum):
    ROBUST_SAFE_PLAN_FOUND = "ROBUST_SAFE_PLAN_FOUND"
    NO_SAFE_PLAN_WITHIN_MODEL = "NO_SAFE_PLAN_WITHIN_MODEL"
    PLAN_SEARCH_INCOMPLETE = "PLAN_SEARCH_INCOMPLETE"
    PLAN_VALIDATION_FAILED = "PLAN_VALIDATION_FAILED"
    INITIAL_CONFIGURATION_UNSAFE = "INITIAL_CONFIGURATION_UNSAFE"
    TARGET_CONFIGURATION_UNSAFE = "TARGET_CONFIGURATION_UNSAFE"
    INVALID_INPUT = "INVALID_INPUT"
    UNSUPPORTED_FEATURE = "UNSUPPORTED_FEATURE"
    MODEL_ASSUMPTION_VIOLATION = "MODEL_ASSUMPTION_VIOLATION"


class OptimalityStatus(str, Enum):
    OPTIMAL_WITHIN_DECLARED_PLAN_SPACE = "OPTIMAL_WITHIN_DECLARED_PLAN_SPACE"
    VALID_PLAN_OPTIMALITY_UNPROVEN = "VALID_PLAN_OPTIMALITY_UNPROVEN"
    OPTIMALITY_NOT_REQUESTED = "OPTIMALITY_NOT_REQUESTED"
    OPTIMALITY_NOT_APPLICABLE = "OPTIMALITY_NOT_APPLICABLE"


@dataclass(frozen=True, slots=True)
class PlanBatch:
    """An atomic contiguous execution batch within a deployment plan."""
    batch_index: int
    operation_ids: tuple[int, ...]
    synchronize_after: bool = True

    def to_dict(self) -> dict[str, Any]:
        return {
            "batch_index": self.batch_index,
            "operation_ids": list(self.operation_ids),
            "synchronize_after": self.synchronize_after,
        }

    @classmethod
    def from_dict(cls, data: dict[str, Any]) -> PlanBatch:
        return cls(
            batch_index=int(data["batch_index"]),
            operation_ids=tuple(int(op) for op in data["operation_ids"]),
            synchronize_after=bool(data.get("synchronize_after", True)),
        )


@dataclass(frozen=True, slots=True)
class DeploymentPlan:
    """A versioned declarative deployment plan orchestrating policy updates and synchronization."""
    name: str
    scenario_id: str
    operational_model: str
    batches: tuple[PlanBatch, ...]
    scenario_hash: str = ""
    initial_config_hash: str = ""
    target_config_hash: str = ""
    invariant_hash: str = ""
    metadata: dict[str, Any] = field(default_factory=dict)

    @property
    def total_batches(self) -> int:
        return len(self.batches)

    @property
    def internal_barrier_count(self) -> int:
        """Count of synchronization barriers between non-final batches."""
        if len(self.batches) <= 1:
            return 0
        return sum(1 for b in self.batches[:-1] if b.synchronize_after)

    @property
    def all_operation_ids(self) -> tuple[int, ...]:
        ops = []
        for b in self.batches:
            ops.extend(b.operation_ids)
        return tuple(ops)

    def compute_plan_hash(self) -> str:
        hasher = hashlib.sha256()
        hasher.update(self.name.encode("utf-8"))
        hasher.update(self.scenario_id.encode("utf-8"))
        hasher.update(self.operational_model.encode("utf-8"))
        hasher.update(self.scenario_hash.encode("utf-8"))
        for b in self.batches:
            hasher.update(f"{b.batch_index}:{list(b.operation_ids)}:{b.synchronize_after}".encode("utf-8"))
        return hasher.hexdigest()

    def to_dict(self) -> dict[str, Any]:
        return {
            "apiVersion": "temporalguard.io/v1alpha1",
            "kind": "DeploymentPlan",
            "metadata": {
                "name": self.name,
                "scenario_id": self.scenario_id,
                "plan_hash": self.compute_plan_hash(),
                **self.metadata,
            },
            "spec": {
                "operationalModel": self.operational_model,
                "scenarioHash": self.scenario_hash,
                "initialConfigHash": self.initial_config_hash,
                "targetConfigHash": self.target_config_hash,
                "invariantHash": self.invariant_hash,
                "batches": [b.to_dict() for b in self.batches],
                "internalBarrierCount": self.internal_barrier_count,
            },
        }

    @classmethod
    def from_dict(cls, data: dict[str, Any]) -> DeploymentPlan:
        meta = data.get("metadata", {})
        spec = data.get("spec", {})
        batches = tuple(PlanBatch.from_dict(b) for b in spec.get("batches", []))
        return cls(
            name=meta.get("name", "unnamed-plan"),
            scenario_id=meta.get("scenario_id", "unknown"),
            operational_model=spec.get("operationalModel", "M4-BARRIER"),
            batches=batches,
            scenario_hash=spec.get("scenarioHash", ""),
            initial_config_hash=spec.get("initialConfigHash", ""),
            target_config_hash=spec.get("targetConfigHash", ""),
            invariant_hash=spec.get("invariantHash", ""),
            metadata=meta,
        )


@dataclass(frozen=True, slots=True)
class PlanValidationResult:
    """Structured report produced by the independent ExactPlanValidator."""
    is_valid: bool
    safety_verified: bool
    universal_completion_verified: bool
    target_reachability_verified: bool
    deadlock_freedom_verified: bool
    reason: str = "VALIDATION_SUCCEEDED"
    states_evaluated: int = 0
    counterexample: CounterexampleTrace | None = None

    def to_dict(self) -> dict[str, Any]:
        return {
            "is_valid": self.is_valid,
            "safety_verified": self.safety_verified,
            "universal_completion_verified": self.universal_completion_verified,
            "target_reachability_verified": self.target_reachability_verified,
            "deadlock_freedom_verified": self.deadlock_freedom_verified,
            "reason": self.reason,
            "states_evaluated": self.states_evaluated,
            "counterexample": self.counterexample.to_dict() if self.counterexample else None,
        }


@dataclass(frozen=True, slots=True)
class PlanningResult:
    """Comprehensive result of deployment plan synthesis."""
    status: PlanningStatus
    plan: DeploymentPlan | None
    optimality_status: OptimalityStatus
    internal_barrier_count: int
    optimality_lower_bound: int
    optimality_upper_bound: int
    candidate_plans_tested: int = 0
    batch_verification_calls: int = 0
    cache_hits: int = 0
    certificates_generated: int = 0
    states_discovered: int = 0
    states_expanded: int = 0
    planning_runtime_ns: int = 0
    validation_runtime_ns: int = 0
    total_runtime_ns: int = 0
    reason: str = ""
    validation_result: PlanValidationResult | None = None
    assumptions: tuple[str, ...] = (
        "Finite Model Acyclicity (Theorem 3.5)",
        "FIFO Per-Endpoint Delivery",
        "Deterministic Datapath Invariant Checks",
        "Zero In-Flight Events Required for Barrier Clearance",
    )

    def to_dict(self) -> dict[str, Any]:
        return {
            "status": self.status.value,
            "plan": self.plan.to_dict() if self.plan else None,
            "optimality_status": self.optimality_status.value,
            "internal_barrier_count": self.internal_barrier_count,
            "optimality_bounds": {
                "lower_bound": self.optimality_lower_bound,
                "upper_bound": self.optimality_upper_bound,
            },
            "metrics": {
                "candidate_plans_tested": self.candidate_plans_tested,
                "batch_verification_calls": self.batch_verification_calls,
                "cache_hits": self.cache_hits,
                "certificates_generated": self.certificates_generated,
                "states_discovered": self.states_discovered,
                "states_expanded": self.states_expanded,
                "planning_runtime_ms": round(self.planning_runtime_ns / 1e6, 3),
                "validation_runtime_ms": round(self.validation_runtime_ns / 1e6, 3),
                "total_runtime_ms": round(self.total_runtime_ns / 1e6, 3),
            },
            "reason": self.reason,
            "validation_result": self.validation_result.to_dict() if self.validation_result else None,
            "assumptions": list(self.assumptions),
        }
