from __future__ import annotations
from typing import Mapping, Sequence
from temporalguard.models.namespace import Namespace
from temporalguard.models.pod import Pod
from temporalguard.models.policy import PolicyVersion
from temporalguard.models.flow import Flow
from temporalguard.semantics.policy_rules import policy_applies, peer_matches, port_matches


def is_ingress_isolated(policies: Sequence[PolicyVersion], pod: Pod) -> bool:
    """True iff at least one effective policy applies to pod and isolates Ingress."""
    for pol in policies:
        if policy_applies(pol, pod, "Ingress"):
            return True
    return False


def ingress_permitted(
    policies: Sequence[PolicyVersion],
    flow: Flow,
    source_pod: Pod,
    dest_pod: Pod,
    namespaces: Mapping[str, Namespace],
) -> bool:
    """
    Evaluates whether any applicable policy explicitly permits the incoming flow into dest_pod.
    Additive union across all applicable policies and rules.
    """
    for pol in policies:
        if not policy_applies(pol, dest_pod, "Ingress"):
            continue

        for rule in pol.ingress_rules:
            # Check port matching: empty ports list matches all ports
            if rule.ports:
                if not any(port_matches(p, flow.destination_port, flow.protocol) for p in rule.ports):
                    continue

            # Check peer matching: empty from list matches all pods
            if not rule.from_peers:
                return True
            if any(peer_matches(peer, source_pod, pol.identity.namespace, namespaces) for peer in rule.from_peers):
                return True

    return False


def ingress_allowed(
    policies: Sequence[PolicyVersion],
    flow: Flow,
    source_pod: Pod,
    dest_pod: Pod,
    namespaces: Mapping[str, Namespace],
) -> bool:
    """
    Directional ingress decision at destination endpoint:
    IngressAllowed = NOT IngressIsolated OR IngressPermitted.
    """
    if not is_ingress_isolated(policies, dest_pod):
        return True
    return ingress_permitted(policies, flow, source_pod, dest_pod, namespaces)
