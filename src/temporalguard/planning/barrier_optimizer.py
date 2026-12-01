from __future__ import annotations
import time
from typing import Sequence, Mapping

from temporalguard.models.pod import Pod
from temporalguard.models.namespace import Namespace
from temporalguard.models.invariant import SecurityInvariantSet
from temporalguard.models.policy import PolicyVersion, PolicyOperation, PolicyOperationType
from temporalguard.planning.models import (
    DeploymentPlan,
    PlanBatch,
    PlanningResult,
    PlanningStatus,
    OptimalityStatus,
    PlanValidationResult,
)
from temporalguard.planning.boundary_graph import BoundaryGraph, BoundaryEdge, EdgeValidity
from temporalguard.planning.batch_verifier import BatchVerifier
from temporalguard.planning.plan_cache import PlanVerificationCache
from temporalguard.planning.exact_plan_validator import ExactPlanValidator


class BarrierOptimizer:
    """
    Barrier-Minimal Robust Update Planner (BMRUP).
    
    Synthesizes deployment plans with a provably minimal number of synchronization
    barriers via Dynamic Programming on the DAG Boundary Graph G_BMRUP.
    Supports three-valued edge evaluation (VALID, INVALID, UNKNOWN) and independent
    validation using ExactPlanValidator.
    """

    def __init__(
        self,
        initial_policies: Sequence[PolicyVersion],
        operations: Sequence[PolicyOperation],
        pods: Sequence[Pod],
        namespaces: Mapping[str, Namespace],
        invariants: SecurityInvariantSet,
        scenario_id: str = "bmrup-scenario",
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
        self.batch_verifier = BatchVerifier(
            pods=pods,
            namespaces=namespaces,
            invariants=invariants,
            cache=self.cache,
            use_icep=use_icep,
            max_states=max_states_per_batch,
            timeout_seconds=timeout_seconds,
        )
        self.validator = ExactPlanValidator(
            initial_policies=initial_policies,
            operations=operations,
            pods=pods,
            namespaces=namespaces,
            invariants=invariants,
            max_states=50_000,
            timeout_seconds=timeout_seconds,
        )

    def plan(self) -> PlanningResult:
        start_time = time.monotonic_ns()
        n = len(self.operations)

        if n == 0:
            plan = DeploymentPlan(
                name="empty-bmrup-plan",
                scenario_id=self.scenario_id,
                operational_model="M4-BARRIER",
                batches=(),
            )
            val_start = time.monotonic_ns()
            val_result = self.validator.validate(plan)
            val_ns = time.monotonic_ns() - val_start
            total_ns = time.monotonic_ns() - start_time
            if not val_result.is_valid:
                status = (
                    PlanningStatus.PLAN_SEARCH_INCOMPLETE
                    if ("TIMEOUT" in val_result.reason or "LIMIT" in val_result.reason)
                    else PlanningStatus.PLAN_VALIDATION_FAILED
                )
                return PlanningResult(
                    status=status,
                    plan=None,
                    optimality_status=OptimalityStatus.OPTIMALITY_NOT_APPLICABLE,
                    internal_barrier_count=-1,
                    optimality_lower_bound=-1,
                    optimality_upper_bound=-1,
                    candidate_plans_tested=1,
                    planning_runtime_ns=val_start - start_time,
                    validation_runtime_ns=val_ns,
                    total_runtime_ns=total_ns,
                    reason=f"EMPTY_PLAN_VALIDATION_FAILED: {val_result.reason}",
                    validation_result=val_result,
                )
            return PlanningResult(
                status=PlanningStatus.ROBUST_SAFE_PLAN_FOUND,
                plan=plan,
                optimality_status=OptimalityStatus.OPTIMAL_WITHIN_DECLARED_PLAN_SPACE,
                internal_barrier_count=0,
                optimality_lower_bound=0,
                optimality_upper_bound=0,
                candidate_plans_tested=1,
                planning_runtime_ns=val_start - start_time,
                validation_runtime_ns=val_ns,
                total_runtime_ns=total_ns,
                reason="EMPTY_PLAN_SUCCEEDED",
                validation_result=val_result,
            )

        # Precompute converged policy configurations C_0, C_1, ..., C_n
        boundary_configs: list[list[PolicyVersion]] = []
        cur_pols: dict[str, PolicyVersion] = {p.identity.qualified_name: p for p in self.initial_policies}
        boundary_configs.append(list(cur_pols.values()))

        for op in self.operations:
            pol_key = op.identity.qualified_name
            if op.op_type == PolicyOperationType.CREATE or op.op_type == PolicyOperationType.REPLACE:
                if op.target_version is not None:
                    cur_pols[pol_key] = op.target_version
            elif op.op_type == PolicyOperationType.DELETE:
                if pol_key in cur_pols:
                    del cur_pols[pol_key]
            boundary_configs.append(list(cur_pols.values()))

        # Construct Boundary Graph G_BMRUP = (V, E)
        graph = BoundaryGraph(n)

        # Evaluate candidate batches (i, j)
        for i in range(n):
            for j in range(i + 1, n + 1):
                batch_ops = self.operations[i:j]
                init_pols = boundary_configs[i]
                validity, reason = self.batch_verifier.verify_batch(init_pols, batch_ops)
                edge = BoundaryEdge(
                    source_index=i,
                    target_index=j,
                    operation_ids=tuple(op.op_id for op in batch_ops),
                    validity=validity,
                    cost=1,
                    reason=reason,
                )
                graph.add_edge(edge)

        # Run DP Shortest Path for Upper Bound (over G_verified: only EdgeValidity.VALID)
        cost_ub, parent_ub = self._solve_dag_dp(graph, allowed_validities={EdgeValidity.VALID})

        # Run DP Shortest Path for Lower Bound (over G_optimistic: VALID and UNKNOWN)
        cost_lb, parent_lb = self._solve_dag_dp(graph, allowed_validities={EdgeValidity.VALID, EdgeValidity.UNKNOWN})

        opt_status: OptimalityStatus
        if cost_ub is not None and cost_lb is not None:
            if cost_ub == cost_lb:
                opt_status = OptimalityStatus.OPTIMAL_WITHIN_DECLARED_PLAN_SPACE
            else:
                opt_status = OptimalityStatus.VALID_PLAN_OPTIMALITY_UNPROVEN
        elif cost_ub is not None:
            opt_status = OptimalityStatus.VALID_PLAN_OPTIMALITY_UNPROVEN
        else:
            opt_status = OptimalityStatus.OPTIMALITY_NOT_APPLICABLE

        plan_ns = time.monotonic_ns() - start_time

        if cost_ub is None:
            total_ns = time.monotonic_ns() - start_time
            if cost_lb is not None:
                return PlanningResult(
                    status=PlanningStatus.PLAN_SEARCH_INCOMPLETE,
                    plan=None,
                    optimality_status=OptimalityStatus.OPTIMALITY_NOT_APPLICABLE,
                    internal_barrier_count=-1,
                    optimality_lower_bound=cost_lb - 1,
                    optimality_upper_bound=n - 1,
                    candidate_plans_tested=1,
                    batch_verification_calls=self.batch_verifier.verification_calls,
                    cache_hits=self.cache.hits,
                    planning_runtime_ns=plan_ns,
                    total_runtime_ns=total_ns,
                    reason="UNRESOLVED_CANDIDATE_BATCHES_PREVENT_INFEASIBILITY_PROOF",
                )
            return PlanningResult(
                status=PlanningStatus.NO_SAFE_PLAN_WITHIN_MODEL,
                plan=None,
                optimality_status=opt_status,
                internal_barrier_count=-1,
                optimality_lower_bound=-1,
                optimality_upper_bound=-1,
                candidate_plans_tested=1,
                batch_verification_calls=self.batch_verifier.verification_calls,
                cache_hits=self.cache.hits,
                planning_runtime_ns=plan_ns,
                total_runtime_ns=total_ns,
                reason="NO_CONNECTED_PATH_OF_SAFE_BATCHES_EXISTS",
            )

        # Reconstruct optimal plan from parent_ub
        batches: list[PlanBatch] = []
        curr = n
        segments: list[tuple[int, int]] = []
        while curr > 0:
            p = parent_ub[curr]
            segments.append((p, curr))
            curr = p
        segments.reverse()

        for idx, (s, t) in enumerate(segments):
            batch_ops = tuple(op.op_id for op in self.operations[s:t])
            batches.append(
                PlanBatch(
                    batch_index=idx,
                    operation_ids=batch_ops,
                    synchronize_after=True,
                )
            )

        plan = DeploymentPlan(
            name=f"bmrup-{self.scenario_id}",
            scenario_id=self.scenario_id,
            operational_model="M4-BARRIER",
            batches=tuple(batches),
        )

        internal_barriers = plan.internal_barrier_count

        # Independent end-to-end plan validation
        val_start = time.monotonic_ns()
        val_result = self.validator.validate(plan)
        val_ns = time.monotonic_ns() - val_start
        total_ns = time.monotonic_ns() - start_time

        if not val_result.is_valid:
            return PlanningResult(
                status=PlanningStatus.PLAN_VALIDATION_FAILED,
                plan=plan,
                optimality_status=OptimalityStatus.OPTIMALITY_NOT_APPLICABLE,
                internal_barrier_count=internal_barriers,
                optimality_lower_bound=cost_lb if cost_lb is not None else 0,
                optimality_upper_bound=cost_ub,
                candidate_plans_tested=1,
                batch_verification_calls=self.batch_verifier.verification_calls,
                cache_hits=self.cache.hits,
                planning_runtime_ns=plan_ns,
                validation_runtime_ns=val_ns,
                total_runtime_ns=total_ns,
                reason=f"VALIDATION_FAILED: {val_result.reason}",
                validation_result=val_result,
            )

        return PlanningResult(
            status=PlanningStatus.ROBUST_SAFE_PLAN_FOUND,
            plan=plan,
            optimality_status=opt_status,
            internal_barrier_count=internal_barriers,
            optimality_lower_bound=cost_lb - 1 if cost_lb is not None else internal_barriers,
            optimality_upper_bound=cost_ub - 1,  # Number of internal barriers = total batches - 1
            candidate_plans_tested=1,
            batch_verification_calls=self.batch_verifier.verification_calls,
            cache_hits=self.cache.hits,
            planning_runtime_ns=plan_ns,
            validation_runtime_ns=val_ns,
            total_runtime_ns=total_ns,
            reason=f"PLAN_SYNTHESIZED_WITH_{internal_barriers}_INTERNAL_BARRIERS",
            validation_result=val_result,
        )

    def _solve_dag_dp(
        self,
        graph: BoundaryGraph,
        allowed_validities: set[EdgeValidity],
    ) -> tuple[int | None, dict[int, int]]:
        n = graph.n
        dp: list[int | None] = [None] * (n + 1)
        parent: dict[int, int] = {}
        dp[0] = 0

        for i in range(n + 1):
            if dp[i] is None:
                continue
            for edge in graph.outgoing_edges(i):
                if edge.validity in allowed_validities:
                    j = edge.target_index
                    cand_cost = dp[i] + edge.cost
                    if dp[j] is None or cand_cost < dp[j]:
                        dp[j] = cand_cost
                        parent[j] = i

        return dp[n], parent
