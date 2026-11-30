from __future__ import annotations
from typing import Mapping, Sequence
from temporalguard.models.pod import Pod
from temporalguard.models.namespace import Namespace
from temporalguard.models.counterexample import CounterexampleTrace
from temporalguard.models.invariant import SecurityInvariantSet
from temporalguard.transitions.base import TransitionModel
from temporalguard.semantics.connectivity import evaluate_connectivity


class CounterexampleReplayer:
    """
    Independent replay verification engine for counterexample traces.
    Re-executes each step through the exact transition model and re-evaluates flow decisions.
    """

    @classmethod
    def replay_trace(
        cls,
        trace: CounterexampleTrace,
        model: TransitionModel,
        pods: Sequence[Pod],
        namespaces: Mapping[str, Namespace],
        invariant_set: SecurityInvariantSet,
    ) -> tuple[bool, str]:
        """
        Replays the counterexample trace.
        Returns: (is_valid_witness, diagnostic_message).
        """
        pods_map = {p.qualified_name: p for p in pods}
        current_state = trace.initial_state

        inv = next((i for i in invariant_set.invariants if i.invariant_id == trace.invariant_id), None)
        if inv is None:
            return False, f"Invariant {trace.invariant_id} not found in provided invariant set"

        flow = trace.violating_flow
        src_pod = pods_map.get(flow.source_qualified_name)
        dst_pod = pods_map.get(flow.destination_qualified_name)
        if not src_pod or not dst_pod:
            return False, f"Pods for flow {flow} not found in inventory"

        # Check each step
        for idx, step in enumerate(trace.steps, start=1):
            enabled_actions = model.get_enabled_actions(current_state)
            matching_act = next((a for a in enabled_actions if repr(a) == repr(step.action)), None)
            if matching_act is None:
                return False, f"Step {idx}: Action {step.action} was not enabled in state {current_state}"

            successors = model.generate_successors(current_state, matching_act)
            if step.resulting_state not in successors:
                return False, f"Step {idx}: State resulting from action {step.action} is not a valid successor"

            current_state = step.resulting_state

        if current_state != trace.final_violating_state:
            return False, "Replay ended in a state differing from reported final_violating_state"

        # Re-evaluate final state invariant
        src_pols = model.get_effective_policies(current_state, src_pod.qualified_name)
        dst_pols = model.get_effective_policies(current_state, dst_pod.qualified_name)

        allowed = evaluate_connectivity(src_pols, dst_pols, flow, src_pod, dst_pod, namespaces)

        if inv.is_forbidden and not allowed:
            return False, f"Replay failed: flow {flow} was denied, but invariant requires it to be forbidden (no violation)"
        if inv.is_required and allowed:
            return False, f"Replay failed: flow {flow} was allowed, but invariant requires it to be required (no violation)"

        return True, "Counterexample replayed successfully: valid deterministic witness."
