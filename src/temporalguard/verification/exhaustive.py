from __future__ import annotations
import time
from collections import deque
from typing import Sequence, Mapping, Any
from temporalguard.models.pod import Pod
from temporalguard.models.namespace import Namespace
from temporalguard.models.invariant import SecurityInvariantSet
from temporalguard.models.state import CanonicalState
from temporalguard.models.transition import Action
from temporalguard.models.result import VerificationResult, VerificationStatus, SearchMetrics
from temporalguard.models.counterexample import CounterexampleStep, CounterexampleTrace
from temporalguard.transitions.base import TransitionModel
from temporalguard.semantics.connectivity import (
    extract_invariant_flows,
    evaluate_invariants_for_state,
)


class ExactVerifier:
    """
    TG-EXACT: Reference exhaustive canonical-state verifier.
    Acts as the authoritative ground-truth correctness oracle.
    """

    def __init__(
        self,
        transition_model: TransitionModel,
        invariant_set: SecurityInvariantSet,
        pods: Sequence[Pod],
        namespaces: Mapping[str, Namespace],
        scenario_id: str = "unnamed",
        max_states: int = 100_000,
        max_transitions: int = 500_000,
        timeout_seconds: float = 60.0,
    ) -> None:
        self.model = transition_model
        self.invariants = invariant_set
        self.pods_map = {p.qualified_name: p for p in pods}
        self.namespaces_map = dict(namespaces)
        self.scenario_id = scenario_id
        self.max_states = max_states
        self.max_transitions = max_transitions
        self.timeout_seconds = timeout_seconds

        # Precompute monitored invariant flows
        self.invariant_flows = extract_invariant_flows(self.invariants, pods, self.namespaces_map)

    def verify(self) -> VerificationResult:
        start_time = time.monotonic_ns()
        metrics = SearchMetrics()

        if self.max_states < 0 or self.max_transitions < 0 or self.timeout_seconds < 0:
            return VerificationResult(
                status=VerificationStatus.INVALID_INPUT,
                model_name=self.model.model_name,
                scenario_id=self.scenario_id,
                algorithm="TG-EXACT",
                reason="NEGATIVE_RESOURCE_LIMIT",
                metrics=metrics,
            )

        initial_state = self.model.get_initial_state()
        metrics.states_discovered = 1
        metrics.states_evaluated = 1
        metrics.maximum_frontier_size = 1

        # Step 0: Check initial state invariants
        initial_policies = {
            p.qualified_name: self.model.get_effective_policies(initial_state, p.qualified_name)
            for p in self.pods_map.values()
        }
        init_ok, inv_viol, flow_viol = evaluate_invariants_for_state(
            initial_policies, self.invariant_flows, self.pods_map, self.namespaces_map
        )
        if not init_ok and inv_viol and flow_viol:
            metrics.runtime_ns = time.monotonic_ns() - start_time
            trace = CounterexampleTrace(
                invariant_id=inv_viol.invariant_id,
                violating_flow=flow_viol,
                initial_state=initial_state,
                steps=(),
                final_violating_state=initial_state,
                model_name=self.model.model_name,
            )
            return VerificationResult(
                status=VerificationStatus.UNSAFE_WITHIN_MODEL,
                model_name=self.model.model_name,
                scenario_id=self.scenario_id,
                algorithm="TG-EXACT",
                counterexample=trace,
                reason="INVARIANT_VIOLATED_AT_INITIAL_STATE",
                metrics=metrics,
            )

        # BFS state exploration
        frontier: deque[CanonicalState] = deque([initial_state])
        visited: set[CanonicalState] = {initial_state}
        parent_map: dict[CanonicalState, tuple[CanonicalState, Action]] = {}

        timeout_triggered = False
        state_limit_triggered = False

        while frontier:
            elapsed_sec = (time.monotonic_ns() - start_time) / 1e9
            if elapsed_sec > self.timeout_seconds:
                timeout_triggered = True
                break

            if metrics.states_discovered >= self.max_states or metrics.transitions_generated >= self.max_transitions:
                state_limit_triggered = True
                break

            current_state = frontier.popleft()
            metrics.states_expanded += 1

            if self.model.is_goal(current_state):
                metrics.goal_states_observed += 1
            if self.model.is_deadlock(current_state):
                metrics.deadlocks_observed += 1

            enabled_actions = self.model.get_enabled_actions(current_state)
            for action in enabled_actions:
                # Check resource limits before generating next successors
                if (time.monotonic_ns() - start_time) / 1e9 > self.timeout_seconds:
                    timeout_triggered = True
                    break
                if metrics.states_discovered >= self.max_states or metrics.transitions_generated >= self.max_transitions:
                    state_limit_triggered = True
                    break

                successors = self.model.generate_successors(current_state, action)
                for succ in successors:
                    metrics.transitions_generated += 1

                    # Evaluate invariants on successor
                    endpoint_policies = {
                        p.qualified_name: self.model.get_effective_policies(succ, p.qualified_name)
                        for p in self.pods_map.values()
                    }
                    metrics.states_evaluated += 1
                    ok, inv_v, flow_v = evaluate_invariants_for_state(
                        endpoint_policies, self.invariant_flows, self.pods_map, self.namespaces_map
                    )

                    if not ok and inv_v and flow_v:
                        # Invariant violated! Increment discovered state count for the violating state
                        if succ not in visited:
                            metrics.states_discovered += 1
                        parent_map[succ] = (current_state, action)
                        trace = self._reconstruct_counterexample(succ, parent_map, inv_v.invariant_id, flow_v)
                        metrics.runtime_ns = time.monotonic_ns() - start_time
                        return VerificationResult(
                            status=VerificationStatus.UNSAFE_WITHIN_MODEL,
                            model_name=self.model.model_name,
                            scenario_id=self.scenario_id,
                            algorithm="TG-EXACT",
                            counterexample=trace,
                            reason=f"INVARIANT_VIOLATION_DETECTED ({inv_v.invariant_id})",
                            metrics=metrics,
                        )

                    if succ not in visited:
                        visited.add(succ)
                        metrics.states_discovered += 1
                        parent_map[succ] = (current_state, action)
                        frontier.append(succ)
                    else:
                        metrics.duplicate_successors += 1

                metrics.maximum_frontier_size = max(metrics.maximum_frontier_size, len(frontier))
                if timeout_triggered or state_limit_triggered:
                    break

            if timeout_triggered or state_limit_triggered:
                break

        metrics.runtime_ns = time.monotonic_ns() - start_time
        metrics.timeout_triggered = timeout_triggered
        metrics.state_limit_triggered = state_limit_triggered

        if timeout_triggered or state_limit_triggered:
            reason = "TIMEOUT_EXCEEDED" if timeout_triggered else "STATE_LIMIT_EXCEEDED"
            return VerificationResult(
                status=VerificationStatus.UNKNOWN,
                model_name=self.model.model_name,
                scenario_id=self.scenario_id,
                algorithm="TG-EXACT",
                reason=reason,
                metrics=metrics,
            )

        return VerificationResult(
            status=VerificationStatus.SAFE_WITHIN_MODEL,
            model_name=self.model.model_name,
            scenario_id=self.scenario_id,
            algorithm="TG-EXACT",
            metrics=metrics,
        )

    def _reconstruct_counterexample(
        self,
        violating_state: CanonicalState,
        parent_map: dict[CanonicalState, tuple[CanonicalState, Action]],
        invariant_id: str,
        flow: Any,
    ) -> CounterexampleTrace:
        path: list[tuple[CanonicalState, Action]] = []
        curr = violating_state
        while curr in parent_map:
            prev, act = parent_map[curr]
            path.append((curr, act))
            curr = prev

        path.reverse()
        steps: list[CounterexampleStep] = []
        step_idx = 1
        for st, act in path:
            src_p = self.pods_map[flow.source_qualified_name]
            dst_p = self.pods_map[flow.destination_qualified_name]
            src_pols = self.model.get_effective_policies(st, src_p.qualified_name)
            dst_pols = self.model.get_effective_policies(st, dst_p.qualified_name)

            from temporalguard.semantics.egress import egress_allowed
            from temporalguard.semantics.ingress import ingress_allowed

            egress_ok = egress_allowed(src_pols, flow, src_p, dst_p, self.namespaces_map)
            ingress_ok = ingress_allowed(dst_pols, flow, src_p, dst_p, self.namespaces_map)
            allowed = egress_ok and ingress_ok

            steps.append(
                CounterexampleStep(
                    step_index=step_idx,
                    action=act,
                    resulting_state=st,
                    egress_decision=egress_ok,
                    ingress_decision=ingress_ok,
                    effective_allowed=allowed,
                )
            )
            step_idx += 1

        initial_state = curr
        return CounterexampleTrace(
            invariant_id=invariant_id,
            violating_flow=flow,
            initial_state=initial_state,
            steps=tuple(steps),
            final_violating_state=violating_state,
            model_name=self.model.model_name,
        )
