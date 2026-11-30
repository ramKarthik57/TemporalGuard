from __future__ import annotations
from typing import Sequence, Mapping
from temporalguard.models.pod import Pod
from temporalguard.models.policy import PolicyIdentity, PolicyVersion, PolicyOperation
from temporalguard.models.state import CanonicalState
from temporalguard.transitions.base import TransitionModel


class FutureVersionDomainBuilder:
    """
    Computes conservative future version domains for each endpoint and policy.
    Proves Future Version Domain Containment:
    For all s' in Reach(s), pod p, policy k:
    E_views(s', p, k).version in FutureVersionDomain(s, p, k).
    """

    @classmethod
    def build_future_domains(
        cls,
        state: CanonicalState,
        model: TransitionModel,
        pods: Sequence[Pod],
    ) -> dict[str, dict[PolicyIdentity, list[PolicyVersion | None]]]:
        """
        Builds future candidate version domain per endpoint and policy:
        {pod_qualified_name: {policy_identity: [PolicyVersion | None]}}
        """
        operations: tuple[PolicyOperation, ...] = getattr(model, "_operations", ())
        policy_registry: dict[tuple[PolicyIdentity, str], PolicyVersion] = getattr(model, "_policy_registry", {})

        # Collect all policies across operations and registry
        all_policies: set[PolicyIdentity] = set()
        for op in operations:
            all_policies.add(op.identity)
        for (pol_id, _), _ in policy_registry.items():
            all_policies.add(pol_id)

        # Uncompleted operations
        uncompleted_ops: list[PolicyOperation] = []
        for op in operations:
            if not (state.completed_ops & (1 << op.op_id)):
                uncompleted_ops.append(op)

        result: dict[str, dict[PolicyIdentity, list[PolicyVersion | None]]] = {}

        for pod in pods:
            ep_name = pod.qualified_name
            ep_dict: dict[PolicyIdentity, set[PolicyVersion | None]] = {k: set() for k in all_policies}
            current_view = state.get_endpoint_view(ep_name)

            # 1. Current version at this endpoint
            for pol_id in all_policies:
                cur_ver_info = current_view.get(pol_id, ("None", 0))
                if cur_ver_info[0] == "None":
                    ep_dict[pol_id].add(None)
                else:
                    ver = policy_registry.get((pol_id, cur_ver_info[0]))
                    ep_dict[pol_id].add(ver)

            # 2. In-flight pending events for this endpoint
            for evt in state.pending_events:
                if evt.endpoint_qualified_name == ep_name:
                    pol_id = evt.policy_identity
                    if pol_id in ep_dict:
                        ep_dict[pol_id].add(evt.version)

            # 3. Future uncompleted operations affecting this policy
            for op in uncompleted_ops:
                pol_id = op.identity
                if pol_id in ep_dict:
                    ep_dict[pol_id].add(op.target_version)

            result[ep_name] = {k: sorted(list(v), key=lambda x: x.version_id if x else "None") for k, v in ep_dict.items()}

        return result
