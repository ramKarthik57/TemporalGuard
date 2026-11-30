from __future__ import annotations
from typing import Mapping
from temporalguard.models.namespace import Namespace
from temporalguard.models.pod import Pod
from temporalguard.models.policy import (
    NetworkPolicyPeer,
    NetworkPolicyPort,
    PolicyVersion,
)
from temporalguard.semantics.selectors import matches_selector


def policy_applies(policy: PolicyVersion, pod: Pod, direction: str) -> bool:
    """
    Checks whether policy applies to pod for direction ('Ingress' or 'Egress').
    Strict rule: Top-level selector can ONLY select pods in the policy's own namespace.
    """
    if pod.namespace != policy.identity.namespace:
        return False
    if direction not in policy.policy_types:
        return False
    return matches_selector(policy.pod_selector, pod.get_labels_dict())


def peer_matches(
    peer: NetworkPolicyPeer,
    peer_pod: Pod,
    policy_ns: str,
    all_namespaces: Mapping[str, Namespace],
) -> bool:
    """
    Evaluates whether a rule peer matches peer_pod according to Kubernetes NetworkPolicy v1 semantics.
    """
    # Empty peer object matches all pods in any namespace
    if peer.is_all_pods:
        return True

    # Case 1: Combined namespaceSelector AND podSelector (conjunction)
    if peer.namespace_selector is not None and peer.pod_selector is not None:
        ns_obj = all_namespaces.get(peer_pod.namespace)
        if ns_obj is None:
            return False
        if not matches_selector(peer.namespace_selector, ns_obj.get_labels_dict()):
            return False
        return matches_selector(peer.pod_selector, peer_pod.get_labels_dict())

    # Case 2: namespaceSelector only (matches all pods in selected namespaces)
    if peer.namespace_selector is not None:
        ns_obj = all_namespaces.get(peer_pod.namespace)
        if ns_obj is None:
            return False
        return matches_selector(peer.namespace_selector, ns_obj.get_labels_dict())

    # Case 3: podSelector only (intra-namespace: scoped to policy's namespace!)
    if peer.pod_selector is not None:
        if peer_pod.namespace != policy_ns:
            return False
        return matches_selector(peer.pod_selector, peer_pod.get_labels_dict())

    return True


def port_matches(port_spec: NetworkPolicyPort, flow_dport: int, flow_protocol: str) -> bool:
    """
    Evaluates port matching. Port wildcard (None) matches all destination ports.
    """
    if port_spec.protocol != flow_protocol.upper():
        return False
    if port_spec.is_wildcard:
        return True
    return port_spec.port == flow_dport
