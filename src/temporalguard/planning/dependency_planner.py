from __future__ import annotations
import itertools
import time
from typing import Sequence, Mapping

from temporalguard.models.pod import Pod
from temporalguard.models.namespace import Namespace
from temporalguard.models.invariant import SecurityInvariantSet
from temporalguard.models.policy import PolicyVersion, PolicyOperation
from temporalguard.planning.models import (
    DeploymentPlan,
    PlanBatch,
    PlanningResult,
    PlanningStatus,
    OptimalityStatus,
    PlanValidationResult,
)
from temporalguard.planning.barrier_optimizer import BarrierOptimizer
from temporalguard.planning.plan_cache import PlanVerificationCache


class DependencyPlanner:
    """
    Stage 7C Variable-Order Barrier Optimizer.
    
    When operations possess partial dependencies (op.depends_on), explores valid topological
    sortings of the operations sequence and invokes BMRUP on each ordering to discover
    the global minimum-barrier deployment sequence across all valid orderings.
    """

    def __init__(
        self,
        initial_policies: Sequence[PolicyVersion],
        operations: Sequence[PolicyOperation],
        pods: Sequence[Pod],
        namespaces: Mapping[str, Namespace],
        invariants: SecurityInvariantSet,
        scenario_id: str = "dependency-scenario",
        use_icep: bool = True,
        cache: PlanVerificationCache | None = None,
        max_states_per_batch: int = 20_000,
        timeout_seconds: float = 30.0,
    ) -> None:
        self.initial_policies = tuple(initial_policies)
        self.operations = tuple(operations)
        self.pods = tuple(pods)
        self.namespaces = namespaces
        self.invariants = invariants
        self.scenario_id = scenario_id
        self.use_icep = use_icep
        self.cache = cache or PlanVerificationCache()
        self.max_states_per_batch = max_states_per_batch
        self.timeout_seconds = timeout_seconds

    def plan(self) -> PlanningResult:
        start_time = time.monotonic_ns()
        valid_orderings = self._compute_topological_sorts()

        best_result: PlanningResult | None = None
        min_barriers = float("inf")

        for ordering in valid_orderings:
            optimizer = BarrierOptimizer(
                initial_policies=self.initial_policies,
                operations=ordering,
                pods=self.pods,
                namespaces=self.namespaces,
                invariants=self.invariants,
                scenario_id=self.scenario_id,
                use_icep=self.use_icep,
                cache=self.cache,
                max_states_per_batch=self.max_states_per_batch,
                timeout_seconds=self.timeout_seconds,
            )
            res = optimizer.plan()
            if res.status == PlanningStatus.ROBUST_SAFE_PLAN_FOUND:
                if res.internal_barrier_count < min_barriers:
                    min_barriers = res.internal_barrier_count
                    best_result = res
                    if min_barriers == 0:
                        # Cannot beat 0 barriers!
                        break

        if best_result is not None:
            return best_result

        # If no valid plan found under any ordering
        total_ns = time.monotonic_ns() - start_time
        return PlanningResult(
            status=PlanningStatus.NO_SAFE_PLAN_WITHIN_MODEL,
            plan=None,
            optimality_status=OptimalityStatus.OPTIMALITY_NOT_APPLICABLE,
            internal_barrier_count=-1,
            optimality_lower_bound=len(self.operations),
            optimality_upper_bound=len(self.operations),
            candidate_plans_tested=len(valid_orderings),
            planning_runtime_ns=total_ns,
            total_runtime_ns=total_ns,
            reason="NO_SAFE_PLAN_ACROSS_ALL_TOPOLOGICAL_ORDERINGS",
        )

    def _compute_topological_sorts(self) -> list[tuple[PolicyOperation, ...]]:
        ops = list(self.operations)
        valid: list[tuple[PolicyOperation, ...]] = []
        for p in itertools.permutations(ops):
            pos = {op.op_id: idx for idx, op in enumerate(p)}
            is_valid = True
            for op in p:
                for dep_id in op.depends_on:
                    if dep_id in pos and pos[dep_id] > pos[op.op_id]:
                        is_valid = False
                        break
                if not is_valid:
                    break
            if is_valid:
                valid.append(p)
        return valid
