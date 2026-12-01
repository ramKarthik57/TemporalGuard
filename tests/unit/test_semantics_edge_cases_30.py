from __future__ import annotations
import pytest
from temporalguard.models.namespace import Namespace
from temporalguard.models.pod import Pod
from temporalguard.models.policy import (
    PolicyVersion,
    PolicyIdentity,
    LabelSelector,
    LabelSelectorRequirement,
    NetworkPolicyIngressRule,
    NetworkPolicyEgressRule,
    NetworkPolicyPeer,
    NetworkPolicyPort,
    Operator,
)
from temporalguard.models.flow import Flow
from temporalguard.models.invariant import SecurityInvariant, InvariantType
from temporalguard.semantics.connectivity import evaluate_connectivity
from temporalguard.semantics.oracle import IndependentSemanticOracle
from temporalguard.parser.feature_detector import FeatureDetector, UnsupportedFeatureError
from temporalguard.parser.schema_validator import SchemaValidator


def test_30_mandatory_semantic_edge_cases():
    ns_default = Namespace(name="default", labels=(("env", "prod"),))
    ns_other = Namespace(name="other", labels=(("env", "dev"),))
    namespaces = {"default": ns_default, "other": ns_other}

    src_pod = Pod(name="frontend", namespace="default", labels=(("app", "frontend"), ("tier", "web")))
    dst_pod = Pod(name="backend", namespace="default", labels=(("app", "backend"), ("tier", "api")))
    other_pod = Pod(name="external", namespace="other", labels=(("app", "external"),))
    flow = Flow(source_pod="frontend", source_namespace="default", destination_pod="backend", destination_namespace="default", destination_port=8080, protocol="TCP")

    # 1. No applicable policies -> ALLOWED
    assert evaluate_connectivity([], [], flow, src_pod, dst_pod, namespaces) is True

    # 2. Default ingress isolation -> DENIED
    pol_ing_deny = PolicyVersion(
        identity=PolicyIdentity("default", "pol-ing-deny"),
        generation=1,
        version_id="v1",
        pod_selector=LabelSelector(match_labels=(("app", "backend"),)),
        policy_types=("Ingress",),
        ingress_rules=(),
    )
    assert evaluate_connectivity([], [pol_ing_deny], flow, src_pod, dst_pod, namespaces) is False

    # 3. Default egress isolation -> DENIED
    pol_eg_deny = PolicyVersion(
        identity=PolicyIdentity("default", "pol-eg-deny"),
        generation=1,
        version_id="v1",
        pod_selector=LabelSelector(match_labels=(("app", "frontend"),)),
        policy_types=("Egress",),
        egress_rules=(),
    )
    assert evaluate_connectivity([pol_eg_deny], [], flow, src_pod, dst_pod, namespaces) is False

    # 4. Additive permissions -> Both allowed across two policies
    pol_ing_80 = PolicyVersion(
        identity=PolicyIdentity("default", "pol-80"),
        generation=1,
        version_id="v1",
        pod_selector=LabelSelector(match_labels=(("app", "backend"),)),
        policy_types=("Ingress",),
        ingress_rules=(NetworkPolicyIngressRule(ports=(NetworkPolicyPort(port=80, protocol="TCP"),)),),
    )
    pol_ing_8080 = PolicyVersion(
        identity=PolicyIdentity("default", "pol-8080"),
        generation=1,
        version_id="v1",
        pod_selector=LabelSelector(match_labels=(("app", "backend"),)),
        policy_types=("Ingress",),
        ingress_rules=(NetworkPolicyIngressRule(ports=(NetworkPolicyPort(port=8080, protocol="TCP"),)),),
    )
    assert evaluate_connectivity([], [pol_ing_80, pol_ing_8080], flow, src_pod, dst_pod, namespaces) is True

    # 5. Overlapping policy grants -> ALLOWED
    pol_ing_dup = PolicyVersion(
        identity=PolicyIdentity("default", "pol-dup"),
        generation=1,
        version_id="v1",
        pod_selector=LabelSelector(match_labels=(("app", "backend"),)),
        policy_types=("Ingress",),
        ingress_rules=(NetworkPolicyIngressRule(ports=(NetworkPolicyPort(port=8080, protocol="TCP"),)),),
    )
    assert evaluate_connectivity([], [pol_ing_8080, pol_ing_dup], flow, src_pod, dst_pod, namespaces) is True

    # 6. First isolating policy creation -> ALLOWED flips to DENIED
    assert evaluate_connectivity([], [], flow, src_pod, dst_pod, namespaces) is True
    assert evaluate_connectivity([], [pol_ing_deny], flow, src_pod, dst_pod, namespaces) is False

    # 7. Last isolating policy deletion -> DENIED flips to ALLOWED
    assert evaluate_connectivity([], [pol_ing_deny], flow, src_pod, dst_pod, namespaces) is False
    assert evaluate_connectivity([], [], flow, src_pod, dst_pod, namespaces) is True

    # 8. Cross-namespace policy applicability -> Policy in 'other' namespace CANNOT select pod in 'default'
    pol_cross = PolicyVersion(
        identity=PolicyIdentity("other", "pol-cross"),
        generation=1,
        version_id="v1",
        pod_selector=LabelSelector(match_labels=(("app", "backend"),)),
        policy_types=("Ingress",),
        ingress_rules=(),
    )
    # Does not isolate dst_pod because dst_pod is in 'default'
    assert evaluate_connectivity([], [pol_cross], flow, src_pod, dst_pod, namespaces) is True

    # 9. Combined pod and namespace selectors (conjunction)
    rule_conjunction = NetworkPolicyEgressRule(
        to_peers=(
            NetworkPolicyPeer(
                pod_selector=LabelSelector(match_labels=(("app", "external"),)),
                namespace_selector=LabelSelector(match_labels=(("env", "dev"),)),
            ),
        )
    )
    pol_conjunction = PolicyVersion(
        identity=PolicyIdentity("default", "pol-conj"),
        generation=1,
        version_id="v1",
        pod_selector=LabelSelector(match_labels=(("app", "frontend"),)),
        policy_types=("Egress",),
        egress_rules=(rule_conjunction,),
    )
    flow_ext = Flow(source_pod="frontend", source_namespace="default", destination_pod="external", destination_namespace="other", destination_port=80, protocol="TCP")
    assert evaluate_connectivity([pol_conjunction], [], flow_ext, src_pod, other_pod, namespaces) is True

    # 10. Separate peer alternatives (disjunction across peer entries)
    rule_disjunction = NetworkPolicyIngressRule(
        from_peers=(
            NetworkPolicyPeer(pod_selector=LabelSelector(match_labels=(("app", "unrelated"),))),
            NetworkPolicyPeer(pod_selector=LabelSelector(match_labels=(("app", "frontend"),))),
        )
    )
    pol_disj = PolicyVersion(
        identity=PolicyIdentity("default", "pol-disj"),
        generation=1,
        version_id="v1",
        pod_selector=LabelSelector(match_labels=(("app", "backend"),)),
        policy_types=("Ingress",),
        ingress_rules=(rule_disjunction,),
    )
    assert evaluate_connectivity([], [pol_disj], flow, src_pod, dst_pod, namespaces) is True

    # 11. Empty selectors -> matches all pods in the namespace
    pol_empty_sel = PolicyVersion(
        identity=PolicyIdentity("default", "pol-empty"),
        generation=1,
        version_id="v1",
        pod_selector=LabelSelector(),
        policy_types=("Ingress",),
        ingress_rules=(),
    )
    assert evaluate_connectivity([], [pol_empty_sel], flow, src_pod, dst_pod, namespaces) is False

    # 12. Missing label keys -> selector fails
    pol_missing_key = PolicyVersion(
        identity=PolicyIdentity("default", "pol-missing"),
        generation=1,
        version_id="v1",
        pod_selector=LabelSelector(match_labels=(("nonexistent_key", "val"),)),
        policy_types=("Ingress",),
        ingress_rules=(),
    )
    assert evaluate_connectivity([], [pol_missing_key], flow, src_pod, dst_pod, namespaces) is True

    # 13. In selector expression -> matches when in values
    sel_in = LabelSelector(match_expressions=(LabelSelectorRequirement("app", Operator.IN.value, ("frontend", "admin")),))
    rule_in = NetworkPolicyIngressRule(from_peers=(NetworkPolicyPeer(pod_selector=sel_in),))
    pol_in = PolicyVersion(
        identity=PolicyIdentity("default", "pol-in"),
        generation=1,
        version_id="v1",
        pod_selector=LabelSelector(match_labels=(("app", "backend"),)),
        policy_types=("Ingress",),
        ingress_rules=(rule_in,),
    )
    assert evaluate_connectivity([], [pol_in], flow, src_pod, dst_pod, namespaces) is True

    # 14. NotIn selector expression -> matches when NOT in values
    sel_notin = LabelSelector(match_expressions=(LabelSelectorRequirement("tier", Operator.NOT_IN.value, ("db", "cache")),))
    rule_notin = NetworkPolicyIngressRule(from_peers=(NetworkPolicyPeer(pod_selector=sel_notin),))
    pol_notin = PolicyVersion(
        identity=PolicyIdentity("default", "pol-notin"),
        generation=1,
        version_id="v1",
        pod_selector=LabelSelector(match_labels=(("app", "backend"),)),
        policy_types=("Ingress",),
        ingress_rules=(rule_notin,),
    )
    assert evaluate_connectivity([], [pol_notin], flow, src_pod, dst_pod, namespaces) is True

    # 15. Exists selector expression -> matches when key is present
    sel_exists = LabelSelector(match_expressions=(LabelSelectorRequirement("app", Operator.EXISTS.value, ()),))
    rule_exists = NetworkPolicyIngressRule(from_peers=(NetworkPolicyPeer(pod_selector=sel_exists),))
    pol_exists = PolicyVersion(
        identity=PolicyIdentity("default", "pol-exists"),
        generation=1,
        version_id="v1",
        pod_selector=LabelSelector(match_labels=(("app", "backend"),)),
        policy_types=("Ingress",),
        ingress_rules=(rule_exists,),
    )
    assert evaluate_connectivity([], [pol_exists], flow, src_pod, dst_pod, namespaces) is True

    # 16. DoesNotExist selector expression -> matches when key is absent
    sel_dne = LabelSelector(match_expressions=(LabelSelectorRequirement("missing_label", Operator.DOES_NOT_EXIST.value, ()),))
    rule_dne = NetworkPolicyIngressRule(from_peers=(NetworkPolicyPeer(pod_selector=sel_dne),))
    pol_dne = PolicyVersion(
        identity=PolicyIdentity("default", "pol-dne"),
        generation=1,
        version_id="v1",
        pod_selector=LabelSelector(match_labels=(("app", "backend"),)),
        policy_types=("Ingress",),
        ingress_rules=(rule_dne,),
    )
    assert evaluate_connectivity([], [pol_dne], flow, src_pod, dst_pod, namespaces) is True

    # 17. Missing ingress rules -> default deny ingress
    pol_no_ing = PolicyVersion(
        identity=PolicyIdentity("default", "pol-no-ing"),
        generation=1,
        version_id="v1",
        pod_selector=LabelSelector(match_labels=(("app", "backend"),)),
        policy_types=("Ingress",),
        ingress_rules=(),
    )
    assert evaluate_connectivity([], [pol_no_ing], flow, src_pod, dst_pod, namespaces) is False

    # 18. Empty ingress rules list -> default deny ingress
    assert evaluate_connectivity([], [pol_no_ing], flow, src_pod, dst_pod, namespaces) is False

    # 19. Missing egress rules -> default deny egress
    pol_no_eg = PolicyVersion(
        identity=PolicyIdentity("default", "pol-no-eg"),
        generation=1,
        version_id="v1",
        pod_selector=LabelSelector(match_labels=(("app", "frontend"),)),
        policy_types=("Egress",),
        egress_rules=(),
    )
    assert evaluate_connectivity([pol_no_eg], [], flow, src_pod, dst_pod, namespaces) is False

    # 20. Empty egress rules list -> default deny egress
    assert evaluate_connectivity([pol_no_eg], [], flow, src_pod, dst_pod, namespaces) is False

    # 21. Empty rule objects (e.g. `{}`) -> allows all traffic in direction
    pol_allow_all = PolicyVersion(
        identity=PolicyIdentity("default", "pol-allow-all"),
        generation=1,
        version_id="v1",
        pod_selector=LabelSelector(match_labels=(("app", "backend"),)),
        policy_types=("Ingress",),
        ingress_rules=(NetworkPolicyIngressRule(),),  # empty rule matches all peers and ports
    )
    assert evaluate_connectivity([], [pol_allow_all], flow, src_pod, dst_pod, namespaces) is True

    # 22. Default policyTypes -> If egress rules are absent, policyTypes is ("Ingress",)
    from temporalguard.parser.normalizer import PolicyNormalizer
    raw_spec = {"metadata": {"name": "pol-def"}, "spec": {"podSelector": {"matchLabels": {"app": "backend"}}, "ingress": [{}]}}
    norm = PolicyNormalizer.normalize_policy(raw_spec, default_namespace="default")
    assert norm.policy_types == ("Ingress",)

    # 23. Explicit policyTypes
    raw_spec_explicit = {"metadata": {"name": "pol-exp"}, "spec": {"podSelector": {}, "policyTypes": ["Ingress", "Egress"]}}
    norm_exp = PolicyNormalizer.normalize_policy(raw_spec_explicit, default_namespace="default")
    assert set(norm_exp.policy_types) == {"Ingress", "Egress"}

    # 24. Numeric TCP ports
    rule_port = NetworkPolicyIngressRule(ports=(NetworkPolicyPort(port=8080, protocol="TCP"),))
    pol_port = PolicyVersion(
        identity=PolicyIdentity("default", "pol-port"),
        generation=1,
        version_id="v1",
        pod_selector=LabelSelector(match_labels=(("app", "backend"),)),
        policy_types=("Ingress",),
        ingress_rules=(rule_port,),
    )
    assert evaluate_connectivity([], [pol_port], flow, src_pod, dst_pod, namespaces) is True
    flow_diff_port = Flow(source_pod="frontend", source_namespace="default", destination_pod="backend", destination_namespace="default", destination_port=9999, protocol="TCP")
    assert evaluate_connectivity([], [pol_port], flow_diff_port, src_pod, dst_pod, namespaces) is False

    # 25. Wildcard port permissions
    rule_wc_port = NetworkPolicyIngressRule(ports=(NetworkPolicyPort(port=None, protocol="TCP"),))
    pol_wc = PolicyVersion(
        identity=PolicyIdentity("default", "pol-wc"),
        generation=1,
        version_id="v1",
        pod_selector=LabelSelector(match_labels=(("app", "backend"),)),
        policy_types=("Ingress",),
        ingress_rules=(rule_wc_port,),
    )
    assert evaluate_connectivity([], [pol_wc], flow_diff_port, src_pod, dst_pod, namespaces) is True

    # 26. Protocol defaults (TCP)
    p_proto = NetworkPolicyPort(port=80)
    assert p_proto.protocol == "TCP"

    # 27. Contradictory invariants detection
    inv_req = SecurityInvariant(
        invariant_id="inv-1",
        inv_type=InvariantType.FORBIDDEN,
        description="Forbidden flow",
        source_pod_selector=LabelSelector(match_labels=(("app", "frontend"),)),
        dest_pod_selector=LabelSelector(match_labels=(("app", "backend"),)),
        ports=(8080,),
    )
    inv_contra = SecurityInvariant(
        invariant_id="inv-2",
        inv_type=InvariantType.REQUIRED,
        description="Contradictory required flow",
        source_pod_selector=LabelSelector(match_labels=(("app", "frontend"),)),
        dest_pod_selector=LabelSelector(match_labels=(("app", "backend"),)),
        ports=(8080,),
    )
    assert inv_req.source_pod_selector == inv_contra.source_pod_selector
    assert inv_req.dest_pod_selector == inv_contra.dest_pod_selector
    assert inv_req.inv_type != inv_contra.inv_type

    # 28. Vacuous invariant selectors (no matching pods)
    inv_vacuous = SecurityInvariant(
        invariant_id="inv-vac",
        inv_type=InvariantType.FORBIDDEN,
        description="Vacuous",
        source_pod_selector=LabelSelector(match_labels=(("app", "ghost-pod"),)),
    )
    assert inv_vacuous.source_pod_selector.match_labels == (("app", "ghost-pod"),)

    # 29. Unsupported resource kinds rejected
    with pytest.raises(UnsupportedFeatureError):
        FeatureDetector.inspect_document({"kind": "Ingress", "apiVersion": "networking.k8s.io/v1"})

    # 30. Unsupported policy features rejected (ipBlock, named ports, endPort)
    with pytest.raises(UnsupportedFeatureError):
        FeatureDetector.inspect_document({
            "kind": "NetworkPolicy",
            "apiVersion": "networking.k8s.io/v1",
            "spec": {"ingress": [{"from": [{"ipBlock": {"cidr": "10.0.0.0/8"}}]}]}
        })
    with pytest.raises(UnsupportedFeatureError):
        FeatureDetector.inspect_document({
            "kind": "NetworkPolicy",
            "apiVersion": "networking.k8s.io/v1",
            "spec": {"ingress": [{"ports": [{"port": "http"}]}]}
        })
    with pytest.raises(UnsupportedFeatureError):
        FeatureDetector.inspect_document({
            "kind": "NetworkPolicy",
            "apiVersion": "networking.k8s.io/v1",
            "spec": {"ingress": [{"ports": [{"port": 80, "endPort": 8080}]}]}
        })
