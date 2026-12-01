from __future__ import annotations
from collections import deque
from time import perf_counter_ns
from typing import Sequence, Mapping

from temporalguard.models.pod import Pod
from temporalguard.models.namespace import Namespace
from temporalguard.models.invariant import SecurityInvariantSet
from temporalguard.models.result import VerificationResult, VerificationStatus, SearchMetrics
from temporalguard.models.counterexample import CounterexampleTrace, CounterexampleStep
from temporalguard.models.state import CanonicalState
from temporalguard.models.flow import Flow
from temporalguard.models.transition import Action, ActionType
from temporalguard.semantics.connectivity import (
    extract_invariant_flows,
    evaluate_invariants_for_state,
)
from temporalguard.semantics.egress import egress_allowed
from temporalguard.semantics.ingress import ingress_allowed
from temporalguard.transitions.base import TransitionModel
from temporalguard.verification.dependency_analysis import DependencyAnalyzer


class PartialOrderVerifier:
    """
    Partial-Order Reduction Verifier.
    Supports TG-POR (baseline ample sets C0-C3) and TG-IPOR (invariant-sensitive reduction).
    """

    def __init__(
        self,
        transition_model: TransitionModel,
        invariant_set: SecurityInvariantSet,
        pods: Sequence[Pod],
        namespaces: Mapping[str, Namespace],
        scenario_id: str = "unknown",
        use_invariant_visibility: bool = True,
        timeout_seconds: float = 30.0,
        max_states: int = 100_000,
        max_transitions: int = 500_000,
    ) -> None:
        if timeout_seconds <= 0:
            raise ValueError(f"timeout_seconds must be positive, got {timeout_seconds}")
        if max_states < 0:
            raise ValueError(f"max_states cannot be negative, got {max_states}")
        if max_transitions < 0:
            raise ValueError(f"max_transitions cannot be negative, got {max_transitions}")

        self._model = transition_model
        self._invariant_set = invariant_set
        self._pods = tuple(pods)
        self._pods_map = {p.qualified_name: p for p in pods}
        self._namespaces = dict(namespaces)
        self._scenario_id = scenario_id
        self._use_ipor = use_invariant_visibility
        self._algorithm = "TG-IPOR" if use_invariant_visibility else "TG-POR"
        self._timeout_ns = int(timeout_seconds * 1e9)
        self._max_states = max_states
        self._max_transitions = max_transitions

        self.analyzer = DependencyAnalyzer(invariant_set, pods, namespaces)
        self.invariant_flows = extract_invariant_flows(invariant_set, pods, namespaces)

    def verify(self) -> VerificationResult:
        start_ns = perf_counter_ns()
        visited: set[CanonicalState] = set()
        queue: deque[CanonicalState] = deque()
        parent_map: dict[CanonicalState, tuple[CanonicalState, Action]] = {}

        metrics = SearchMetrics()
        s0 = self._model.get_initial_state()
        visited.add(s0)
        metrics.states_discovered = 1
        metrics.states_evaluated = 1
        metrics.maximum_frontier_size = 1

        # Step 0: Check initial state invariants
        endpoint_policies = {
            p.qualified_name: self._model.get_effective_policies(s0, p.qualified_name)
            for p in self._pods
        }
        ok, inv_v, flow_v = evaluate_invariants_for_state(
            endpoint_policies, self.invariant_flows, self._pods_map, self._namespaces
        )
        if not ok and inv_v and flow_v:
            now_ns = perf_counter_ns()
            metrics.runtime_ns = now_ns - start_ns
            ce = CounterexampleTrace(
                invariant_id=inv_v.invariant_id,
                violating_flow=flow_v,
                initial_state=s0,
                steps=(),
                final_violating_state=s0,
                model_name=self._model.model_name,
            )
            return VerificationResult(
                status=VerificationStatus.UNSAFE_WITHIN_MODEL,
                model_name=self._model.model_name,
                scenario_id=self._scenario_id,
                algorithm=self._algorithm,
                reason=f"INITIAL_STATE_VIOLATION ({inv_v.invariant_id})",
                metrics=metrics,
                counterexample=ce,
            )

        queue.append(s0)

        while queue:
            now_ns = perf_counter_ns()
            if (now_ns - start_ns) > self._timeout_ns:
                metrics.timeout_triggered = True
                metrics.runtime_ns = now_ns - start_ns
                return VerificationResult(VerificationStatus.UNKNOWN, self._model.model_name, self._scenario_id, self._algorithm, "TIMEOUT_EXCEEDED", metrics)

            if len(visited) > self._max_states:
                metrics.state_limit_triggered = True
                metrics.runtime_ns = now_ns - start_ns
                return VerificationResult(VerificationStatus.UNKNOWN, self._model.model_name, self._scenario_id, self._algorithm, "STATE_LIMIT_EXCEEDED", metrics)

            if metrics.transitions_generated >= self._max_transitions:
                metrics.state_limit_triggered = True
                metrics.runtime_ns = now_ns - start_ns
                return VerificationResult(VerificationStatus.UNKNOWN, self._model.model_name, self._scenario_id, self._algorithm, "TRANSITION_LIMIT_EXCEEDED", metrics)

            current_state = queue.popleft()
            metrics.states_expanded += 1

            if self._model.is_goal(current_state):
                metrics.goal_states_observed += 1

            enabled_actions = self._model.get_enabled_actions(current_state)
            if not enabled_actions and not self._model.is_goal(current_state):
                metrics.deadlocks_observed += 1

            ample_set = self._compute_ample_set(current_state, enabled_actions)

            for action in ample_set:
                successors = self._model.generate_successors(current_state, action)

                for succ in successors:
                    metrics.transitions_generated += 1

                    # Eager invariant check on successor
                    endpoint_policies = {
                        p.qualified_name: self._model.get_effective_policies(succ, p.qualified_name)
                        for p in self._pods
                    }
                    metrics.states_evaluated += 1
                    ok, inv_v, flow_v = evaluate_invariants_for_state(
                        endpoint_policies, self.invariant_flows, self._pods_map, self._namespaces
                    )
                    if not ok and inv_v and flow_v:
                        if succ not in visited:
                            metrics.states_discovered += 1
                        parent_map[succ] = (current_state, action)
                        now_ns = perf_counter_ns()
                        metrics.runtime_ns = now_ns - start_ns
                        ce = self._reconstruct_counterexample(succ, parent_map, inv_v.invariant_id, flow_v)
                        return VerificationResult(
                            status=VerificationStatus.UNSAFE_WITHIN_MODEL,
                            model_name=self._model.model_name,
                            scenario_id=self._scenario_id,
                            algorithm=self._algorithm,
                            reason=f"INVARIANT_VIOLATION_DETECTED ({inv_v.invariant_id})",
                            metrics=metrics,
                            counterexample=ce,
                        )

                    if succ in visited:
                        metrics.duplicate_successors += 1
                        continue

                    visited.add(succ)
                    metrics.states_discovered += 1
                    parent_map[succ] = (current_state, action)
                    queue.append(succ)

            metrics.maximum_frontier_size = max(metrics.maximum_frontier_size, len(queue))

        now_ns = perf_counter_ns()
        metrics.runtime_ns = now_ns - start_ns
        return VerificationResult(
            status=VerificationStatus.SAFE_WITHIN_MODEL,
            model_name=self._model.model_name,
            scenario_id=self._scenario_id,
            algorithm=self._algorithm,
            metrics=metrics,
        )

    def _compute_ample_set(self, state: CanonicalState, enabled: list[Action]) -> list[Action]:
        if len(enabled) <= 1:
            return enabled

        if self._use_ipor:
            invisible_commits = [
                a for a in enabled
                if a.action_type == ActionType.COMMIT_ENDPOINT and not self.analyzer.is_action_visible(a)
            ]
            if invisible_commits:
                ep = invisible_commits[0].endpoint
                ample = [a for a in invisible_commits if a.endpoint == ep]
                other_actions = [a for a in enabled if a not in ample]
                if (
                    not self.analyzer.has_future_dependent_op(state, ample, self._model)
                    and all(all(self.analyzer.are_actions_independent(a_amp, a_oth) for a_oth in other_actions) for a_amp in ample)
                ):
                    return ample

        commits = [a for a in enabled if a.action_type == ActionType.COMMIT_ENDPOINT]
        if commits:
            ep_map: dict[str, list[Action]] = {}
            for c in commits:
                ep_map.setdefault(c.endpoint, []).append(c)

            for ep, ep_commits in ep_map.items():
                other_enabled = [a for a in enabled if a not in ep_commits]
                if all(not self.analyzer.is_action_visible(a) for a in ep_commits):
                    if (
                        not self.analyzer.has_future_dependent_op(state, ep_commits, self._model)
                        and all(all(self.analyzer.are_actions_independent(a_ep, a_oth) for a_oth in other_enabled) for a_ep in ep_commits)
                    ):
                        return ep_commits

        return enabled

    def _reconstruct_counterexample(
        self,
        violating_state: CanonicalState,
        parent_map: dict[CanonicalState, tuple[CanonicalState, Action]],
        invariant_id: str,
        flow: Flow,
    ) -> CounterexampleTrace:
        path: list[tuple[CanonicalState, Action]] = []
        curr = violating_state
        while curr in parent_map:
            prev, act = parent_map[curr]
            path.append((curr, act))
            curr = prev

        path.reverse()
        initial_state = curr
        steps: list[CounterexampleStep] = []
        step_idx = 1
        for st, act in path:
            src_p = self._pods_map[flow.source_qualified_name]
            dst_p = self._pods_map[flow.destination_qualified_name]
            src_pols = self._model.get_effective_policies(st, src_p.qualified_name)
            dst_pols = self._model.get_effective_policies(st, dst_p.qualified_name)

            egress_ok = egress_allowed(src_pols, flow, src_p, dst_p, self._namespaces)
            ingress_ok = ingress_allowed(dst_pols, flow, src_p, dst_p, self._namespaces)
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

        return CounterexampleTrace(
            invariant_id=invariant_id,
            violating_flow=flow,
            initial_state=initial_state,
            steps=tuple(steps),
            final_violating_state=violating_state,
            model_name=self._model.model_name,
        )
