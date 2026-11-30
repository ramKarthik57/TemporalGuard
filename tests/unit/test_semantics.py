from __future__ import annotations
import pytest
from temporalguard.models import (
    Namespace,
    Pod,
    Flow,
    PolicyIdentity,
    PolicyVersion,
    LabelSelector,
    LabelSelectorRequirement,
    NetworkPolicyIngressRule,
    NetworkPolicyEgressRule,
    NetworkPolicyPeer,
    NetworkPolicyPort,
)
from temporalguard.semantics import (
    evaluate_connectivity,
    is_ingress_isolated,
    is_egress_isolated,
    matches_selector,
)


@pytest.fixture
def test_setup():
    ns_prod = Namespace.create("prod", {"env": "prod"})
    ns_dev = Namespace.create("dev", {"env": "dev"})
    namespaces = {"prod": ns_prod, "dev": ns_dev}

    web = Pod.create("web", "prod", {"app": "web", "tier": "frontend"})
    api = Pod.create("api", "prod", {"app": "api", "tier": "backend"})
    db = Pod.create("db", "prod", {"app": "db", "tier": "database"})
    external_pod = Pod.create("guest", "dev", {"app": "web"})

    return {
        "namespaces": namespaces,
        "web": web,
        "api": api,
        "db": db,
        "external_pod": external_pod,
    }


# Case 1: No policies means no NetworkPolicy isolation (default allow)
def test_edge_case_01_no_policies_default_allow(test_setup):
    s = test_setup
    flow = Flow("web", "prod", "api", "prod", "TCP", 8080)
    allowed = evaluate_connectivity([], [], flow, s["web"], s["api"], s["namespaces"])
    assert allowed is True


# Case 2: Empty ingress rules deny ingress when applicable (ingress: [])
def test_edge_case_02_empty_ingress_rules_deny(test_setup):
    s = test_setup
    deny_all = PolicyVersion.create(
        identity=PolicyIdentity("prod", "default-deny-ingress"),
        version_id="v1",
        pod_selector=LabelSelector.create({"app": "api"}),
        policy_types=["Ingress"],
        ingress_rules=[],  # Empty list: Default Deny!
    )
    flow = Flow("web", "prod", "api", "prod", "TCP", 8080)
    allowed = evaluate_connectivity([], [deny_all], flow, s["web"], s["api"], s["namespaces"])
    assert allowed is False


# Case 3: Empty egress rules deny egress when applicable (egress: [])
def test_edge_case_03_empty_egress_rules_deny(test_setup):
    s = test_setup
    deny_egress = PolicyVersion.create(
        identity=PolicyIdentity("prod", "default-deny-egress"),
        version_id="v1",
        pod_selector=LabelSelector.create({"app": "web"}),
        policy_types=["Egress"],
        egress_rules=[],
    )
    flow = Flow("web", "prod", "api", "prod", "TCP", 8080)
    allowed = evaluate_connectivity([deny_egress], [], flow, s["web"], s["api"], s["namespaces"])
    assert allowed is False


# Case 4: Allow-all rule behaves correctly
def test_edge_case_04_allow_all_rule(test_setup):
    s = test_setup
    allow_all = PolicyVersion.create(
        identity=PolicyIdentity("prod", "allow-all"),
        version_id="v1",
        pod_selector=LabelSelector.create({"app": "api"}),
        policy_types=["Ingress"],
        ingress_rules=[NetworkPolicyIngressRule.create(from_peers=[NetworkPolicyPeer.create()])],  # Empty peer: all pods!
    )
    flow = Flow("web", "prod", "api", "prod", "TCP", 8080)
    allowed = evaluate_connectivity([], [allow_all], flow, s["web"], s["api"], s["namespaces"])
    assert allowed is True


# Case 5 & 6: Additive permission combining and removing one does not revoke another
def test_edge_case_05_06_additive_policies(test_setup):
    s = test_setup
    pol1 = PolicyVersion.create(
        identity=PolicyIdentity("prod", "allow-port-80"),
        version_id="v1",
        pod_selector=LabelSelector.create({"app": "api"}),
        policy_types=["Ingress"],
        ingress_rules=[
            NetworkPolicyIngressRule.create(
                from_peers=[NetworkPolicyPeer.create(pod_selector=LabelSelector.create({"app": "web"}))],
                ports=[NetworkPolicyPort.create("TCP", 80)],
            )
        ],
    )
    pol2 = PolicyVersion.create(
        identity=PolicyIdentity("prod", "allow-port-443"),
        version_id="v1",
        pod_selector=LabelSelector.create({"app": "api"}),
        policy_types=["Ingress"],
        ingress_rules=[
            NetworkPolicyIngressRule.create(
                from_peers=[NetworkPolicyPeer.create(pod_selector=LabelSelector.create({"app": "web"}))],
                ports=[NetworkPolicyPort.create("TCP", 443)],
            )
        ],
    )
    flow_80 = Flow("web", "prod", "api", "prod", "TCP", 80)
    flow_443 = Flow("web", "prod", "api", "prod", "TCP", 443)

    # Both combined
    assert evaluate_connectivity([], [pol1, pol2], flow_80, s["web"], s["api"], s["namespaces"]) is True
    assert evaluate_connectivity([], [pol1, pol2], flow_443, s["web"], s["api"], s["namespaces"]) is True

    # Remove pol1: port 443 remains allowed!
    assert evaluate_connectivity([], [pol2], flow_443, s["web"], s["api"], s["namespaces"]) is True
    assert evaluate_connectivity([], [pol2], flow_80, s["web"], s["api"], s["namespaces"]) is False


# Case 7 & 8: First isolating policy restricts; last policy removal permits
def test_edge_case_07_08_isolation_boundary_flips(test_setup):
    s = test_setup
    flow = Flow("web", "prod", "db", "prod", "TCP", 5432)
    # Unisolated: allowed
    assert evaluate_connectivity([], [], flow, s["web"], s["db"], s["namespaces"]) is True

    # Add isolating policy allowing only api
    db_pol = PolicyVersion.create(
        identity=PolicyIdentity("prod", "db-only-api"),
        version_id="v1",
        pod_selector=LabelSelector.create({"app": "db"}),
        policy_types=["Ingress"],
        ingress_rules=[
            NetworkPolicyIngressRule.create(
                from_peers=[NetworkPolicyPeer.create(pod_selector=LabelSelector.create({"app": "api"}))]
            )
        ],
    )
    assert evaluate_connectivity([], [db_pol], flow, s["web"], s["db"], s["namespaces"]) is False

    # Remove policy: web is permitted again!
    assert evaluate_connectivity([], [], flow, s["web"], s["db"], s["namespaces"]) is True


# Case 9: Ingress and Egress must BOTH allow
def test_edge_case_09_both_directions_must_allow(test_setup):
    s = test_setup
    # Source blocks all egress
    src_deny_egress = PolicyVersion.create(
        identity=PolicyIdentity("prod", "src-deny-egress"),
        version_id="v1",
        pod_selector=LabelSelector.create({"app": "web"}),
        policy_types=["Egress"],
        egress_rules=[],
    )
    # Destination permits all ingress
    dst_allow_ingress = PolicyVersion.create(
        identity=PolicyIdentity("prod", "dst-allow-ingress"),
        version_id="v1",
        pod_selector=LabelSelector.create({"app": "api"}),
        policy_types=["Ingress"],
        ingress_rules=[NetworkPolicyIngressRule.create(from_peers=[NetworkPolicyPeer.create()])],
    )
    flow = Flow("web", "prod", "api", "prod", "TCP", 80)
    assert evaluate_connectivity([src_deny_egress], [dst_allow_ingress], flow, s["web"], s["api"], s["namespaces"]) is False


# Case 10: Top-level selector cannot select pods in another namespace
def test_edge_case_10_top_level_selector_namespace_scoping(test_setup):
    s = test_setup
    # Policy defined in 'prod' with selector {app: web}
    pol = PolicyVersion.create(
        identity=PolicyIdentity("prod", "prod-web-policy"),
        version_id="v1",
        pod_selector=LabelSelector.create({"app": "web"}),
        policy_types=["Ingress"],
        ingress_rules=[],
    )
    # Guest pod in 'dev' also has {app: web}, but policy is in 'prod'
    assert is_ingress_isolated([pol], s["web"]) is True
    assert is_ingress_isolated([pol], s["external_pod"]) is False


# Case 11 & 12: Combined peer conjunction vs separate peer disjunction
def test_edge_case_11_12_peer_selectors(test_setup):
    s = test_setup
    # Combined peer: namespaceSelector {env: dev} AND podSelector {app: web}
    combined_pol = PolicyVersion.create(
        identity=PolicyIdentity("prod", "combined-peer"),
        version_id="v1",
        pod_selector=LabelSelector.create({"app": "api"}),
        policy_types=["Ingress"],
        ingress_rules=[
            NetworkPolicyIngressRule.create(
                from_peers=[
                    NetworkPolicyPeer.create(
                        pod_selector=LabelSelector.create({"app": "web"}),
                        namespace_selector=LabelSelector.create({"env": "dev"}),
                    )
                ]
            )
        ],
    )
    flow_from_dev = Flow("guest", "dev", "api", "prod", "TCP", 80)
    flow_from_prod = Flow("web", "prod", "api", "prod", "TCP", 80)

    # Guest is in dev with app: web -> matches conjunction!
    assert evaluate_connectivity([], [combined_pol], flow_from_dev, s["external_pod"], s["api"], s["namespaces"]) is True
    # Web is in prod (not dev) -> fails conjunction!
    assert evaluate_connectivity([], [combined_pol], flow_from_prod, s["web"], s["api"], s["namespaces"]) is False


# Case 17: Missing label behavior (NotIn satisfies missing key)
def test_edge_case_17_notin_missing_label():
    sel = LabelSelector.create(
        match_expressions=[LabelSelectorRequirement.create("quarantine", "NotIn", ["true"])]
    )
    # Label dict without 'quarantine' key satisfies NotIn!
    assert matches_selector(sel, {"app": "web"}) is True
    # Label dict with 'quarantine': 'true' fails
    assert matches_selector(sel, {"quarantine": "true"}) is False
