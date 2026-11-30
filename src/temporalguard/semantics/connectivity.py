from __future__ import annotations
from typing import Mapping, Sequence
from temporalguard.models.namespace import Namespace
from temporalguard.models.pod import Pod
from temporalguard.models.policy import PolicyVersion
from temporalguard.models.flow import Flow
from temporalguard.models.invariant import SecurityInvariantSet, SecurityInvariant
from temporalguard.semantics.ingress import ingress_allowed
from temporalguard.semantics.egress import egress_allowed
from temporalguard.semantics.selectors import matches_selector


def evaluate_connectivity(
    source_policies: Sequence[PolicyVersion],
    dest_policies: Sequence[PolicyVersion],
    flow: Flow,
    source_pod: Pod,
    dest_pod: Pod,
    namespaces: Mapping[str, Namespace],
) -> bool:
    """
    Evaluates end-to-end pod-to-pod Layer 4 TCP connectivity.
    EgressAllowed(SourceView, f) AND IngressAllowed(DestinationView, f).
    """
    egress_ok = egress_allowed(source_policies, flow, source_pod, dest_pod, namespaces)
    ingress_ok = ingress_allowed(dest_policies, flow, source_pod, dest_pod, namespaces)
    return egress_ok and ingress_ok


def extract_invariant_flows(
    invariant_set: SecurityInvariantSet,
    pods: Sequence[Pod],
    namespaces: Mapping[str, Namespace],
) -> tuple[tuple[SecurityInvariant, Flow], ...]:
    """
    Extracts all concrete communication flows monitored by the invariant set.
    """
    invariant_flows: list[tuple[SecurityInvariant, Flow]] = []

    for inv in invariant_set.invariants:
        matching_sources: list[Pod] = []
        matching_dests: list[Pod] = []

        for p in pods:
            ns_obj = namespaces.get(p.namespace)
            ns_labels = ns_obj.get_labels_dict() if ns_obj else {}
            pod_labels = p.get_labels_dict()

            # Check source match
            src_ns_ok = matches_selector(inv.source_namespace_selector, ns_labels) if inv.source_namespace_selector else True
            src_pod_ok = matches_selector(inv.source_pod_selector, pod_labels) if inv.source_pod_selector else True
            if src_ns_ok and src_pod_ok:
                matching_sources.append(p)

            # Check dest match
            dst_ns_ok = matches_selector(inv.dest_namespace_selector, ns_labels) if inv.dest_namespace_selector else True
            dst_pod_ok = matches_selector(inv.dest_pod_selector, pod_labels) if inv.dest_pod_selector else True
            if dst_ns_ok and dst_pod_ok:
                matching_dests.append(p)

        ports = inv.ports if inv.ports else (80,)
        for src_pod in matching_sources:
            for dst_pod in matching_dests:
                if src_pod.qualified_name == dst_pod.qualified_name:
                    continue
                for port in ports:
                    flow = Flow(
                        source_pod=src_pod.name,
                        source_namespace=src_pod.namespace,
                        destination_pod=dst_pod.name,
                        destination_namespace=dst_pod.namespace,
                        protocol=inv.protocol,
                        destination_port=port,
                    )
                    invariant_flows.append((inv, flow))

    return tuple(invariant_flows)


def evaluate_invariants_for_state(
    endpoint_policies_map: Mapping[str, Sequence[PolicyVersion]],
    invariant_flows: Sequence[tuple[SecurityInvariant, Flow]],
    pods_map: Mapping[str, Pod],
    namespaces_map: Mapping[str, Namespace],
) -> tuple[bool, SecurityInvariant | None, Flow | None]:
    """
    Evaluates invariant set over a concrete state.
    Returns: (is_satisfied, violating_invariant, violating_flow).
    """
    for inv, flow in invariant_flows:
        src_pod = pods_map[flow.source_qualified_name]
        dst_pod = pods_map[flow.destination_qualified_name]

        src_policies = endpoint_policies_map.get(src_pod.qualified_name, ())
        dst_policies = endpoint_policies_map.get(dst_pod.qualified_name, ())

        allowed = evaluate_connectivity(src_policies, dst_policies, flow, src_pod, dst_pod, namespaces_map)

        if inv.is_forbidden and allowed:
            return False, inv, flow
        if inv.is_required and not allowed:
            return False, inv, flow

    return True, None, None
