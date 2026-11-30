from __future__ import annotations
import pytest
from hypothesis import given, strategies as st
from temporalguard.models import (
    Namespace,
    Pod,
    Flow,
    PolicyIdentity,
    PolicyVersion,
    LabelSelector,
    NetworkPolicyIngressRule,
    NetworkPolicyPeer,
    NetworkPolicyPort,
)
from temporalguard.semantics import evaluate_connectivity


@given(
    port=st.integers(min_value=1, max_value=65535),
    shuffle_order=st.booleans(),
)
def test_hypothesis_order_independence(port: int, shuffle_order: bool):
    """
    Property: Reordering additive NetworkPolicy objects must NEVER alter effective permissions.
    """
    ns = Namespace.create("default")
    namespaces = {"default": ns}
    web = Pod.create("web", "default", {"app": "web"})
    api = Pod.create("api", "default", {"app": "api"})

    pol1 = PolicyVersion.create(
        identity=PolicyIdentity("default", "p1"),
        version_id="v1",
        pod_selector=LabelSelector.create({"app": "api"}),
        policy_types=["Ingress"],
        ingress_rules=[NetworkPolicyIngressRule.create(ports=[NetworkPolicyPort.create("TCP", port)])],
    )
    pol2 = PolicyVersion.create(
        identity=PolicyIdentity("default", "p2"),
        version_id="v1",
        pod_selector=LabelSelector.create({"app": "api"}),
        policy_types=["Ingress"],
        ingress_rules=[NetworkPolicyIngressRule.create(ports=[NetworkPolicyPort.create("TCP", 8080)])],
    )

    flow = Flow("web", "default", "api", "default", "TCP", port)

    order1 = [pol1, pol2]
    order2 = [pol2, pol1] if shuffle_order else [pol1, pol2]

    dec1 = evaluate_connectivity([], order1, flow, web, api, namespaces)
    dec2 = evaluate_connectivity([], order2, flow, web, api, namespaces)

    assert dec1 == dec2


@given(port=st.integers(min_value=1, max_value=65535))
def test_hypothesis_additive_rule_monotonicity(port: int):
    """
    Property (Lemma 1): Adding an allow rule to an already isolated endpoint cannot revoke existing permissions.
    """
    ns = Namespace.create("default")
    namespaces = {"default": ns}
    web = Pod.create("web", "default", {"app": "web"})
    api = Pod.create("api", "default", {"app": "api"})

    pol_base = PolicyVersion.create(
        identity=PolicyIdentity("default", "p_base"),
        version_id="v1",
        pod_selector=LabelSelector.create({"app": "api"}),
        policy_types=["Ingress"],
        ingress_rules=[NetworkPolicyIngressRule.create(ports=[NetworkPolicyPort.create("TCP", 8080)])],
    )
    pol_extra = PolicyVersion.create(
        identity=PolicyIdentity("default", "p_extra"),
        version_id="v1",
        pod_selector=LabelSelector.create({"app": "api"}),
        policy_types=["Ingress"],
        ingress_rules=[NetworkPolicyIngressRule.create(ports=[NetworkPolicyPort.create("TCP", port)])],
    )

    flow_8080 = Flow("web", "default", "api", "default", "TCP", 8080)

    # Permission exists under base
    base_allowed = evaluate_connectivity([], [pol_base], flow_8080, web, api, namespaces)
    # Adding extra rule must preserve existing permission
    combined_allowed = evaluate_connectivity([], [pol_base, pol_extra], flow_8080, web, api, namespaces)

    assert base_allowed is True
    assert combined_allowed is True
