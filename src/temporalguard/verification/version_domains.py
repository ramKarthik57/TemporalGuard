from __future__ import annotations
from typing import Sequence
from temporalguard.models.pod import Pod
from temporalguard.models.policy import PolicyIdentity, PolicyVersion, PolicyOperation
from temporalguard.models.state import CanonicalState
from temporalguard.transitions.base import TransitionModel


SUPPORTED_DOMAIN_MODELS = frozenset({
    "M0_ATOMIC",
    "M1_SEQUENTIAL",
    "M2_ASYNCHRONOUS",
    "M4_BARRIER",
})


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
        if model.model_name not in SUPPORTED_DOMAIN_MODELS:
            raise ValueError(f"Unsupported model for future-version domain construction: {model.model_name}")

        policy_registry: dict[tuple[PolicyIdentity, str], PolicyVersion] = getattr(model, "_policy_registry", {})

        # Handle ModelM0 (atomic initial -> target transition)
        if model.model_name == "M0_ATOMIC":
            target_policies: dict[PolicyIdentity, PolicyVersion] = getattr(model, "_target_policies", {})
            all_policies: set[PolicyIdentity] = set(target_policies.keys())
            for (pol_id, _), _ in policy_registry.items():
                all_policies.add(pol_id)

            result: dict[str, dict[PolicyIdentity, list[PolicyVersion | None]]] = {}
            for pod in pods:
                ep_name = pod.qualified_name
                ep_dict: dict[PolicyIdentity, set[PolicyVersion | None]] = {k: set() for k in all_policies}
                current_view = state.get_endpoint_view(ep_name)
                for pol_id in all_policies:
                    cur_ver_info = current_view.get(pol_id, ("None", 0))
                    if cur_ver_info[0] == "None":
                        ep_dict[pol_id].add(None)
                    else:
                        ep_dict[pol_id].add(policy_registry.get((pol_id, cur_ver_info[0])))
                    # If atomic transition not yet completed, target version (or None if deleted) is reachable
                    if state.completed_ops == 0:
                        ep_dict[pol_id].add(target_policies.get(pol_id, None))
                result[ep_name] = {
                    k: sorted(list(v), key=lambda x: x.version_id if x else "None")
                    for k, v in ep_dict.items()
                }
            return result

        # M1, M2, M4 operation-based models
        raw_ops = getattr(model, "_all_operations", None)
        if raw_ops is None:
            raw_ops = getattr(model, "_operations", ())
        operations: tuple[PolicyOperation, ...] = (
            tuple(raw_ops.values()) if isinstance(raw_ops, dict) else tuple(raw_ops)
        )

        # Collect all policies across operations and registry
        all_policies = set()
        for op in operations:
            all_policies.add(op.identity)
        for (pol_id, _), _ in policy_registry.items():
            all_policies.add(pol_id)

        # Uncompleted operations
        uncompleted_ops: list[PolicyOperation] = []
        for op in operations:
            if not (state.completed_ops & (1 << op.op_id)):
                uncompleted_ops.append(op)

        result = {}

        for pod in pods:
            ep_name = pod.qualified_name
            ep_dict = {k: set() for k in all_policies}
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
