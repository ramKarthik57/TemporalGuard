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
from temporalguard.planning.exact_plan_validator import ExactPlanValidator


class ExhaustivePlanner:
    """
    Stage 7A Ground-Truth Planning Oracle.
    
    Exhaustively searches all valid contiguous partitions of the operations sequence
    into batches with synchronization barriers. Guaranteed to find the minimal internal barrier
    plan if one exists within the given ordering.
    """

    def __init__(
        self,
        initial_policies: Sequence[PolicyVersion],
        operations: Sequence[PolicyOperation],
        pods: Sequence[Pod],
        namespaces: Mapping[str, Namespace],
        invariants: SecurityInvariantSet,
        scenario_id: str = "oracle-scenario",
        max_states_per_plan: int = 50_000,
        timeout_seconds: float = 30.0,
    ) -> None:
        self.initial_policies = tuple(initial_policies)
        self.operations = tuple(operations)
        self.pods = tuple(pods)
        self.namespaces = namespaces
        self.invariants = invariants
        self.scenario_id = scenario_id
        self.validator = ExactPlanValidator(
            initial_policies=initial_policies,
            operations=operations,
            pods=pods,
            namespaces=namespaces,
            invariants=invariants,
            max_states=max_states_per_plan,
            timeout_seconds=timeout_seconds,
        )

    def plan(self) -> PlanningResult:
        start_time = time.monotonic_ns()
        n = len(self.operations)
        if n == 0:
            plan = DeploymentPlan(
                name="empty-plan",
                scenario_id=self.scenario_id,
                operational_model="M4-BARRIER",
                batches=(),
            )
            return PlanningResult(
                status=PlanningStatus.ROBUST_SAFE_PLAN_FOUND,
                plan=plan,
                optimality_status=OptimalityStatus.OPTIMAL_WITHIN_DECLARED_PLAN_SPACE,
                internal_barrier_count=0,
                optimality_lower_bound=0,
                optimality_upper_bound=0,
                candidate_plans_tested=1,
                planning_runtime_ns=time.monotonic_ns() - start_time,
                total_runtime_ns=time.monotonic_ns() - start_time,
                reason="EMPTY_PLAN_SUCCEEDED",
            )

        op_ids = [op.op_id for op in self.operations]

        # Enumerate partition sizes from 1 batch (0 internal barriers) up to n batches (n-1 barriers)
        plans_tested = 0
        validation_calls = 0

        # We search by increasing barrier count k = 0 ... n-1
        # For a fixed k, we choose k split points out of {1, ..., n-1}
        for k in range(n):
            for split_points in itertools.combinations(range(1, n), k):
                plans_tested += 1
                # Construct batches from split points
                batches: list[PlanBatch] = []
                prev = 0
                batch_idx = 0
                splits = list(split_points) + [n]
                for sp in splits:
                    batch_ops = tuple(op_ids[prev:sp])
                    batches.append(
                        PlanBatch(
                            batch_index=batch_idx,
                            operation_ids=batch_ops,
                            synchronize_after=True,
                        )
                    )
                    prev = sp
                    batch_idx += 1

                candidate_plan = DeploymentPlan(
                    name=f"plan-k{k}-{plans_tested}",
                    scenario_id=self.scenario_id,
                    operational_model="M4-BARRIER",
                    batches=tuple(batches),
                )

                validation_calls += 1
                val_result = self.validator.validate(candidate_plan)
                if val_result.is_valid:
                    total_ns = time.monotonic_ns() - start_time
                    return PlanningResult(
                        status=PlanningStatus.ROBUST_SAFE_PLAN_FOUND,
                        plan=candidate_plan,
                        optimality_status=OptimalityStatus.OPTIMAL_WITHIN_DECLARED_PLAN_SPACE,
                        internal_barrier_count=k,
                        optimality_lower_bound=k,
                        optimality_upper_bound=k,
                        candidate_plans_tested=plans_tested,
                        batch_verification_calls=validation_calls,
                        planning_runtime_ns=total_ns,
                        validation_runtime_ns=total_ns,
                        total_runtime_ns=total_ns,
                        reason=f"OPTIMAL_PLAN_FOUND_AT_{k}_BARRIERS",
                        validation_result=val_result,
                    )

        total_ns = time.monotonic_ns() - start_time
        return PlanningResult(
            status=PlanningStatus.NO_SAFE_PLAN_WITHIN_MODEL,
            plan=None,
            optimality_status=OptimalityStatus.OPTIMALITY_NOT_APPLICABLE,
            internal_barrier_count=-1,
            optimality_lower_bound=n,
            optimality_upper_bound=n,
            candidate_plans_tested=plans_tested,
            batch_verification_calls=validation_calls,
            planning_runtime_ns=total_ns,
            total_runtime_ns=total_ns,
            reason="EXHAUSTIVE_SEARCH_EXHAUSTED_NO_SAFE_PLAN",
        )
