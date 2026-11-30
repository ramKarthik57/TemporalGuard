from __future__ import annotations
import random
import pytest
from temporalguard.models import (
    Namespace,
    Pod,
    Flow,
    PolicyIdentity,
    PolicyVersion,
    LabelSelector,
    NetworkPolicyIngressRule,
    NetworkPolicyEgressRule,
    NetworkPolicyPeer,
    NetworkPolicyPort,
)
from temporalguard.semantics import evaluate_connectivity, IndependentSemanticOracle


def test_differential_oracle_comparison():
    """
    Differential testing comparing main semantic engine with IndependentSemanticOracle.
    Enforces 0 discrepancy across diverse policy configurations.
    """
    ns_prod = Namespace.create("prod", {"env": "prod"})
    ns_corp = Namespace.create("corp", {"env": "corp"})
    namespaces = {"prod": ns_prod, "corp": ns_corp}

    pods = [
        Pod.create("web", "prod", {"app": "web", "tier": "fe"}),
        Pod.create("api", "prod", {"app": "api", "tier": "be"}),
        Pod.create("db", "prod", {"app": "db", "tier": "data"}),
        Pod.create("admin", "corp", {"app": "admin", "tier": "mgmt"}),
    ]
    pods_map = {p.name: p for p in pods}

    # Generate test policies
    policies = [
        PolicyVersion.create(
            identity=PolicyIdentity("prod", "p1"),
            version_id="v1",
            pod_selector=LabelSelector.create({"tier": "be"}),
            policy_types=["Ingress"],
            ingress_rules=[
                NetworkPolicyIngressRule.create(
                    from_peers=[NetworkPolicyPeer.create(pod_selector=LabelSelector.create({"tier": "fe"}))],
                    ports=[NetworkPolicyPort.create("TCP", 8080)],
                )
            ],
        ),
        PolicyVersion.create(
            identity=PolicyIdentity("prod", "p2"),
            version_id="v1",
            pod_selector=LabelSelector.create({"tier": "data"}),
            policy_types=["Ingress"],
            ingress_rules=[
                NetworkPolicyIngressRule.create(
                    from_peers=[NetworkPolicyPeer.create(pod_selector=LabelSelector.create({"tier": "be"}))],
                    ports=[NetworkPolicyPort.create("TCP", 5432)],
                )
            ],
        ),
        PolicyVersion.create(
            identity=PolicyIdentity("prod", "p3"),
            version_id="v1",
            pod_selector=LabelSelector.create({"tier": "fe"}),
            policy_types=["Egress"],
            egress_rules=[
                NetworkPolicyEgressRule.create(
                    to_peers=[NetworkPolicyPeer.create(pod_selector=LabelSelector.create({"tier": "be"}))],
                    ports=[NetworkPolicyPort.create("TCP", 8080)],
                )
            ],
        ),
    ]

    ports_to_test = [80, 8080, 5432, 443]

    for src in pods:
        for dst in pods:
            if src.name == dst.name:
                continue
            for port in ports_to_test:
                flow = Flow(src.name, src.namespace, dst.name, dst.namespace, "TCP", port)

                main_decision = evaluate_connectivity(policies, policies, flow, src, dst, namespaces)
                oracle_decision = IndependentSemanticOracle.evaluate_oracle_connectivity(
                    policies, policies, flow, src, dst, namespaces
                )

                assert main_decision == oracle_decision, (
                    f"Discrepancy detected for flow {flow}: Main={main_decision}, Oracle={oracle_decision}"
                )
