from __future__ import annotations
from typing import Mapping, Sequence
from temporalguard.models.namespace import Namespace
from temporalguard.models.pod import Pod
from temporalguard.models.policy import PolicyVersion
from temporalguard.models.flow import Flow
from temporalguard.semantics.policy_rules import policy_applies, peer_matches, port_matches


def is_egress_isolated(policies: Sequence[PolicyVersion], pod: Pod) -> bool:
    """True iff at least one effective policy applies to pod and isolates Egress."""
    for pol in policies:
        if policy_applies(pol, pod, "Egress"):
            return True
    return False


def egress_permitted(
    policies: Sequence[PolicyVersion],
    flow: Flow,
    source_pod: Pod,
    dest_pod: Pod,
    namespaces: Mapping[str, Namespace],
) -> bool:
    """
    Evaluates whether any applicable policy explicitly permits the outgoing flow from source_pod.
    Additive union across all applicable policies and rules.
    """
    for pol in policies:
        if not policy_applies(pol, source_pod, "Egress"):
            continue

        for rule in pol.egress_rules:
            # Check port matching: empty ports list matches all ports
            if rule.ports:
                if not any(port_matches(p, flow.destination_port, flow.protocol) for p in rule.ports):
                    continue

            # Check peer matching: empty to list matches all pods
            if not rule.to_peers:
                return True
            if any(peer_matches(peer, dest_pod, pol.identity.namespace, namespaces) for peer in rule.to_peers):
                return True

    return False


def egress_allowed(
    policies: Sequence[PolicyVersion],
    flow: Flow,
    source_pod: Pod,
    dest_pod: Pod,
    namespaces: Mapping[str, Namespace],
) -> bool:
    """
    Directional egress decision at source endpoint:
    EgressAllowed = NOT EgressIsolated OR EgressPermitted.
    """
    if not is_egress_isolated(policies, source_pod):
        return True
    return egress_permitted(policies, flow, source_pod, dest_pod, namespaces)
