from __future__ import annotations
from typing import Sequence, Mapping
from temporalguard.models.pod import Pod
from temporalguard.models.namespace import Namespace
from temporalguard.models.transition import Action, ActionType
from temporalguard.models.invariant import SecurityInvariantSet, SecurityInvariant
from temporalguard.models.flow import Flow
from temporalguard.semantics.connectivity import extract_invariant_flows
from temporalguard.semantics.policy_rules import policy_applies


class DependencyAnalyzer:
    """
    Analyzes semantic action independence and invariant property visibility.
    Implements established POR ample-set foundations (C0-C3) specialized for Kubernetes CNI.
    """

    def __init__(
        self,
        invariant_set: SecurityInvariantSet,
        pods: Sequence[Pod],
        namespaces: Mapping[str, Namespace],
    ) -> None:
        self.invariant_set = invariant_set
        self.pods = tuple(pods)
        self.pods_map = {p.qualified_name: p for p in pods}
        self.namespaces = dict(namespaces)
        self.invariant_flows = extract_invariant_flows(invariant_set, pods, self.namespaces)

        # Precompute set of monitored endpoints
        monitored = set()
        for _, flow in self.invariant_flows:
            monitored.add(flow.source_qualified_name)
            monitored.add(flow.destination_qualified_name)
        self.monitored_endpoints = frozenset(monitored)

    def are_actions_independent(self, a1: Action, a2: Action) -> bool:
        """
        Two actions are independent if their execution commutes and neither disables the other.
        - Two COMMIT_ENDPOINT actions on different endpoints commute.
        - Two COMMIT_ENDPOINT actions on the same endpoint for different policies commute.
        - API submission of independent policies commute.
        """
        if a1.action_type == ActionType.COMMIT_ENDPOINT and a2.action_type == ActionType.COMMIT_ENDPOINT:
            ep1 = a1.endpoint
            ep2 = a2.endpoint
            if ep1 != ep2:
                return True
            # Same endpoint: independent if different policies
            return a1.policy_identity != a2.policy_identity

        if a1.action_type in (ActionType.SUBMIT_CREATE, ActionType.SUBMIT_REPLACE, ActionType.SUBMIT_DELETE) and \
           a2.action_type in (ActionType.SUBMIT_CREATE, ActionType.SUBMIT_REPLACE, ActionType.SUBMIT_DELETE):
            # API submissions of different policies commute
            return a1.policy_identity != a2.policy_identity

        # Submit and commit on different endpoints/policies
        if a1.action_type == ActionType.COMMIT_ENDPOINT and a2.action_type != ActionType.COMMIT_ENDPOINT:
            return a1.policy_identity != a2.policy_identity
        if a2.action_type == ActionType.COMMIT_ENDPOINT and a1.action_type != ActionType.COMMIT_ENDPOINT:
            return a1.policy_identity != a2.policy_identity

        return False

    def is_action_visible(self, action: Action) -> bool:
        """
        An action is visible to invariant set if its execution can alter connectivity
        for any monitored invariant flow.
        Conservative C2 check: any action on a monitored endpoint is treated as visible
        (including REPLACE/DELETE that may remove isolation), while COMMIT_ENDPOINT on
        unmonitored endpoints is guaranteed property-invisible.
        """
        if action.action_type == ActionType.COMMIT_ENDPOINT:
            if action.endpoint not in self.monitored_endpoints:
                return False
            return True

        # API submissions change API server state and queue events; conservatively visible
        return True

    def has_future_dependent_op(self, state, ample: Sequence[Action], model) -> bool:
        """
        Checks C1 future-path dependency preservation against uncompleted operations.
        Returns True if any uncompleted operation in the model shares a policy_identity
        with an action in the candidate ample set.
        """
        operations = getattr(model, "_operations", ())
        ample_policies = {a.policy_identity for a in ample if a.policy_identity is not None}
        for op in operations:
            if not (state.completed_ops & (1 << op.op_id)):
                if op.identity in ample_policies:
                    return True
        return False
