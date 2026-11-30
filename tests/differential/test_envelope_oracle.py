from __future__ import annotations
import pytest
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
from temporalguard.verification.connectivity_bounds import DirectionalConnectivityBounds


def test_theorems_j1_j2_j3_mathematical_oracle():
    """
    Validates Theorem J1 (Lower-Bound Soundness), Theorem J2 (Product Exactness),
    and Theorem J3 (Precision Dominance: BasicLower => JointLower).
    """
    ns = Namespace.create("default")
    namespaces = {"default": ns}
    web = Pod.create("web", "default", {"role": "web"})
    api = Pod.create("api", "default", {"role": "api"})

    flow = Flow("web", "default", "api", "default", "TCP", 80)

    # Version A: Absent (None)
    # Version B: Present and permitting
    ver_allow = PolicyVersion.create(
        identity=PolicyIdentity("default", "pol-allow"),
        version_id="v_allow",
        pod_selector=LabelSelector.create({"role": "api"}),
        policy_types=["Ingress"],
        ingress_rules=[NetworkPolicyIngressRule.create(from_peers=[NetworkPolicyPeer.create(pod_selector=LabelSelector.create({"role": "web"}))])],
    )

    # Version C: Present and isolating without allow (blocking)
    ver_block = PolicyVersion.create(
        identity=PolicyIdentity("default", "pol-block"),
        version_id="v_block",
        pod_selector=LabelSelector.create({"role": "api"}),
        policy_types=["Ingress"],
        ingress_rules=[],
    )

    # Test Case 1: Domain [None, ver_allow] -> Mandatory Example from Section 5.7
    dom1 = [[None, ver_allow]]
    b_low1, b_up1 = DirectionalConnectivityBounds.compute_basic_bounds(dom1, flow, api, web, "Ingress", namespaces)
    j_low1, j_up1 = DirectionalConnectivityBounds.compute_joint_bounds(dom1, flow, api, web, "Ingress", namespaces)
    u_exact1, e_exact1 = DirectionalConnectivityBounds.enumerate_product_oracle(dom1, flow, api, web, "Ingress", namespaces)

    # In version None: unisolated -> allowed. In version ver_allow: permitted -> allowed.
    # Therefore, exact universal permission is True!
    assert u_exact1 is True
    assert j_low1 is True  # JointLower successfully captures this!
    assert b_low1 is False  # BasicLower fails (MaySelect=True, MustPermit=False)
    # Theorem J3 precision dominance verified!
    assert (b_low1 and not j_low1) is False

    # Test Case 2: Domain [None, ver_block]
    # In version None: allowed. In ver_block: denied.
    dom2 = [[None, ver_block]]
    j_low2, j_up2 = DirectionalConnectivityBounds.compute_joint_bounds(dom2, flow, api, web, "Ingress", namespaces)
    u_exact2, e_exact2 = DirectionalConnectivityBounds.enumerate_product_oracle(dom2, flow, api, web, "Ingress", namespaces)
    assert u_exact2 is False
    assert j_low2 is False
    assert e_exact2 is True
    assert j_up2 is True

    # Test Case 3: Two-policy domain
    dom3 = [[None, ver_allow], [ver_allow, ver_block]]
    j_low3, j_up3 = DirectionalConnectivityBounds.compute_joint_bounds(dom3, flow, api, web, "Ingress", namespaces)
    u_exact3, e_exact3 = DirectionalConnectivityBounds.enumerate_product_oracle(dom3, flow, api, web, "Ingress", namespaces)
    assert j_low3 == u_exact3
    assert j_up3 == e_exact3
