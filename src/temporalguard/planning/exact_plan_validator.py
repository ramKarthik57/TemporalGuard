from __future__ import annotations
import time
from collections import deque
from typing import Sequence, Mapping

from temporalguard.models.pod import Pod
from temporalguard.models.namespace import Namespace
from temporalguard.models.invariant import SecurityInvariantSet
from temporalguard.models.policy import PolicyVersion, PolicyOperation
from temporalguard.models.state import CanonicalState
from temporalguard.models.transition import Action
from temporalguard.models.counterexample import CounterexampleStep, CounterexampleTrace
from temporalguard.planning.models import DeploymentPlan, PlanValidationResult
from temporalguard.transitions.barrier_model import ModelM4
from temporalguard.semantics.connectivity import (
    extract_invariant_flows,
    evaluate_invariants_for_state,
)


class ExactPlanValidator:
    """
    Independent ground-truth oracle for validating DeploymentPlans under M4-BARRIER.
    
    Verifies:
      1. Every reachable state s in M4 satisfies invariant I (safety / AG I).
      2. Universal completion (AF Goal): all executions terminate at a converged goal state.
      3. Deadlock-freedom: no non-goal state has zero enabled actions.
      4. Target reachability: at least one goal state is reached and all operations completed.
    """

    def __init__(
        self,
        initial_policies: Sequence[PolicyVersion],
        operations: Sequence[PolicyOperation],
        pods: Sequence[Pod],
        namespaces: Mapping[str, Namespace],
        invariants: SecurityInvariantSet,
        max_states: int = 100_000,
        max_transitions: int = 500_000,
        timeout_seconds: float = 60.0,
    ) -> None:
        self.initial_policies = tuple(initial_policies)
        self.operations = tuple(operations)
        self.pods = tuple(pods)
        self.pods_map = {p.qualified_name: p for p in pods}
        self.namespaces_map = dict(namespaces)
        self.invariants = invariants
        self.max_states = max_states
        self.max_transitions = max_transitions
        self.timeout_seconds = timeout_seconds

        self.invariant_flows = extract_invariant_flows(self.invariants, pods, self.namespaces_map)

    def validate(self, plan: DeploymentPlan) -> PlanValidationResult:
        start_time = time.monotonic_ns()

        # Validate plan membership, uniqueness, non-empty batches, and dependency order
        required_op_ids = {op.op_id for op in self.operations}
        ops_by_id = {op.op_id: op for op in self.operations}
        seen_op_ids: set[int] = set()
        op_batch_index: dict[int, int] = {}

        for b_idx, batch in enumerate(plan.batches):
            if not batch.operation_ids:
                return PlanValidationResult(
                    is_valid=False,
                    safety_verified=False,
                    universal_completion_verified=False,
                    target_reachability_verified=False,
                    deadlock_freedom_verified=False,
                    reason=f"EMPTY_BATCH_IN_PLAN (batch {b_idx})",
                    states_evaluated=0,
                )
            for op_id in batch.operation_ids:
                if op_id not in required_op_ids:
                    return PlanValidationResult(
                        is_valid=False,
                        safety_verified=False,
                        universal_completion_verified=False,
                        target_reachability_verified=False,
                        deadlock_freedom_verified=False,
                        reason=f"UNKNOWN_OPERATION_IN_PLAN ({op_id})",
                        states_evaluated=0,
                    )
                if op_id in seen_op_ids:
                    return PlanValidationResult(
                        is_valid=False,
                        safety_verified=False,
                        universal_completion_verified=False,
                        target_reachability_verified=False,
                        deadlock_freedom_verified=False,
                        reason=f"DUPLICATE_OPERATION_IN_PLAN ({op_id})",
                        states_evaluated=0,
                    )
                seen_op_ids.add(op_id)
                op_batch_index[op_id] = b_idx

        if seen_op_ids != required_op_ids:
            missing = sorted(required_op_ids - seen_op_ids)
            return PlanValidationResult(
                is_valid=False,
                safety_verified=False,
                universal_completion_verified=False,
                target_reachability_verified=False,
                deadlock_freedom_verified=False,
                reason=f"MISSING_REQUIRED_OPERATIONS ({missing})",
                states_evaluated=0,
            )

        for op_id, b_idx in op_batch_index.items():
            for dep_id in ops_by_id[op_id].depends_on:
                if dep_id not in op_batch_index or op_batch_index[dep_id] > b_idx:
                    return PlanValidationResult(
                        is_valid=False,
                        safety_verified=False,
                        universal_completion_verified=False,
                        target_reachability_verified=False,
                        deadlock_freedom_verified=False,
                        reason=f"INVALID_DEPENDENCY_ORDER (op {op_id} depends on {dep_id})",
                        states_evaluated=0,
                    )

        # Build M4 model instance for this plan
        model = ModelM4(
            initial_policies=self.initial_policies,
            operations=self.operations,
            pods=self.pods,
            plan=plan,
        )

        initial_state = model.get_initial_state()

        # Step 0: Check initial state invariants
        init_policies = {
            p.qualified_name: model.get_effective_policies(initial_state, p.qualified_name)
            for p in self.pods
        }
        init_ok, inv_viol, flow_viol = evaluate_invariants_for_state(
            init_policies, self.invariant_flows, self.pods_map, self.namespaces_map
        )
        if not init_ok and inv_viol and flow_viol:
            trace = CounterexampleTrace(
                invariant_id=inv_viol.invariant_id,
                violating_flow=flow_viol,
                initial_state=initial_state,
                steps=(),
                final_violating_state=initial_state,
                model_name="M4-BARRIER",
            )
            return PlanValidationResult(
                is_valid=False,
                safety_verified=False,
                universal_completion_verified=False,
                target_reachability_verified=False,
                deadlock_freedom_verified=False,
                reason="INITIAL_STATE_INVARIANT_VIOLATION",
                states_evaluated=1,
                counterexample=trace,
            )

        queue: deque[CanonicalState] = deque([initial_state])
        visited: set[CanonicalState] = {initial_state}
        predecessors: dict[CanonicalState, tuple[CanonicalState, Action]] = {}

        states_discovered = 1
        states_expanded = 0
        transitions_taken = 0
        terminal_states: list[CanonicalState] = []

        while queue:
            # Resource limit checks
            elapsed = (time.monotonic_ns() - start_time) / 1e9
            if elapsed > self.timeout_seconds:
                return PlanValidationResult(
                    is_valid=False,
                    safety_verified=False,
                    universal_completion_verified=False,
                    target_reachability_verified=False,
                    deadlock_freedom_verified=False,
                    reason=f"TIMEOUT_EXCEEDED ({elapsed:.2f}s > {self.timeout_seconds}s)",
                    states_evaluated=states_discovered,
                )

            if states_discovered > self.max_states:
                return PlanValidationResult(
                    is_valid=False,
                    safety_verified=False,
                    universal_completion_verified=False,
                    target_reachability_verified=False,
                    deadlock_freedom_verified=False,
                    reason=f"MAX_STATES_EXCEEDED ({states_discovered} > {self.max_states})",
                    states_evaluated=states_discovered,
                )

            if transitions_taken > self.max_transitions:
                return PlanValidationResult(
                    is_valid=False,
                    safety_verified=False,
                    universal_completion_verified=False,
                    target_reachability_verified=False,
                    deadlock_freedom_verified=False,
                    reason=f"MAX_TRANSITIONS_EXCEEDED ({transitions_taken} > {self.max_transitions})",
                    states_evaluated=states_discovered,
                )

            current = queue.popleft()
            states_expanded += 1

            actions = model.get_enabled_actions(current)
            if not actions:
                # Terminal state in M4: must be a goal state
                terminal_states.append(current)
                if not model.is_goal(current):
                    # Deadlock detected!
                    return PlanValidationResult(
                        is_valid=False,
                        safety_verified=True,  # Safety held up to deadlock
                        universal_completion_verified=False,
                        target_reachability_verified=False,
                        deadlock_freedom_verified=False,
                        reason="DEADLOCK_DETECTED_NON_GOAL_TERMINATION",
                        states_evaluated=states_discovered,
                    )
                continue

            for action in actions:
                successors = model.generate_successors(current, action)
                transitions_taken += len(successors)

                for succ in successors:
                    # Invariant checking (eager on successors)
                    succ_policies = {
                        p.qualified_name: model.get_effective_policies(succ, p.qualified_name)
                        for p in self.pods
                    }
                    ok, inv_viol, flow_viol = evaluate_invariants_for_state(
                        succ_policies, self.invariant_flows, self.pods_map, self.namespaces_map
                    )

                    if not ok and inv_viol and flow_viol:
                        # Reconstruct counterexample
                        trace_steps: list[CounterexampleStep] = []
                        curr_back = current
                        act_back = action
                        path_nodes: list[tuple[CanonicalState, Action]] = []
                        while curr_back in predecessors:
                            prev_state, prev_act = predecessors[curr_back]
                            path_nodes.append((curr_back, act_back))
                            curr_back = prev_state
                            act_back = prev_act
                        path_nodes.append((curr_back, act_back))
                        path_nodes.reverse()
                        path_nodes.append((succ, action))

                        step_idx = 0
                        for st, act in path_nodes:
                            trace_steps.append(
                                CounterexampleStep(
                                    step_index=step_idx,
                                    action=act,
                                    resulting_state=st,
                                    egress_decision=True,
                                    ingress_decision=True,
                                    effective_allowed=True,
                                )
                            )
                            step_idx += 1

                        trace = CounterexampleTrace(
                            invariant_id=inv_viol.invariant_id,
                            violating_flow=flow_viol,
                            initial_state=initial_state,
                            steps=tuple(trace_steps),
                            final_violating_state=succ,
                            model_name="M4-BARRIER",
                        )

                        return PlanValidationResult(
                            is_valid=False,
                            safety_verified=False,
                            universal_completion_verified=False,
                            target_reachability_verified=False,
                            deadlock_freedom_verified=True,
                            reason=f"INVARIANT_VIOLATION: {inv_viol.invariant_id}",
                            states_evaluated=states_discovered + 1,
                            counterexample=trace,
                        )

                    if succ not in visited:
                        visited.add(succ)
                        states_discovered += 1
                        predecessors[succ] = (current, action)
                        queue.append(succ)

        # Verification of completion and reachability
        if not terminal_states:
            return PlanValidationResult(
                is_valid=False,
                safety_verified=True,
                universal_completion_verified=False,
                target_reachability_verified=False,
                deadlock_freedom_verified=False,
                reason="NO_TERMINAL_STATES_REACHED",
                states_evaluated=states_discovered,
            )

        all_terminal_goals = all(model.is_goal(s) for s in terminal_states)
        if not all_terminal_goals:
            return PlanValidationResult(
                is_valid=False,
                safety_verified=True,
                universal_completion_verified=False,
                target_reachability_verified=False,
                deadlock_freedom_verified=False,
                reason="SOME_TERMINAL_STATES_NOT_GOALS",
                states_evaluated=states_discovered,
            )

        return PlanValidationResult(
            is_valid=True,
            safety_verified=True,
            universal_completion_verified=True,
            target_reachability_verified=True,
            deadlock_freedom_verified=True,
            reason="VALIDATION_SUCCEEDED",
            states_evaluated=states_discovered,
            counterexample=None,
        )
