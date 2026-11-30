from __future__ import annotations
from typing import Any
from temporalguard.models.policy import (
    LabelSelector,
    LabelSelectorRequirement,
    NetworkPolicyPeer,
    NetworkPolicyPort,
    NetworkPolicyIngressRule,
    NetworkPolicyEgressRule,
    PolicyIdentity,
    PolicyVersion,
)


class PolicyNormalizer:
    """Normalizes raw dictionary representations into canonical immutable PolicyVersions."""

    @classmethod
    def normalize_selector(cls, sel_dict: dict[str, Any] | None) -> LabelSelector:
        if not sel_dict:
            return LabelSelector.match_all()

        match_labels = sel_dict.get("matchLabels") or {}
        raw_exprs = sel_dict.get("matchExpressions") or []

        requirements: list[LabelSelectorRequirement] = []
        for expr in raw_exprs:
            key = expr.get("key", "").strip()
            operator = expr.get("operator", "").strip()
            values = expr.get("values")
            requirements.append(LabelSelectorRequirement.create(key=key, operator=operator, values=values))

        return LabelSelector.create(match_labels=match_labels, match_expressions=requirements)

    @classmethod
    def normalize_port(cls, port_dict: dict[str, Any]) -> NetworkPolicyPort:
        proto = str(port_dict.get("protocol", "TCP")).upper()
        port_num = port_dict.get("port")
        if port_num is not None:
            port_num = int(port_num)
        return NetworkPolicyPort.create(protocol=proto, port=port_num)

    @classmethod
    def normalize_peer(cls, peer_dict: dict[str, Any]) -> NetworkPolicyPeer:
        pod_sel = None
        ns_sel = None
        if "podSelector" in peer_dict and peer_dict["podSelector"] is not None:
            pod_sel = cls.normalize_selector(peer_dict["podSelector"])
        if "namespaceSelector" in peer_dict and peer_dict["namespaceSelector"] is not None:
            ns_sel = cls.normalize_selector(peer_dict["namespaceSelector"])
        return NetworkPolicyPeer.create(pod_selector=pod_sel, namespace_selector=ns_sel)

    @classmethod
    def normalize_ingress_rule(cls, rule_dict: dict[str, Any]) -> NetworkPolicyIngressRule:
        ports = tuple(cls.normalize_port(p) for p in rule_dict.get("ports", []))
        from_peers = tuple(cls.normalize_peer(peer) for peer in rule_dict.get("from", []))
        return NetworkPolicyIngressRule.create(from_peers=from_peers, ports=ports)

    @classmethod
    def normalize_egress_rule(cls, rule_dict: dict[str, Any]) -> NetworkPolicyEgressRule:
        ports = tuple(cls.normalize_port(p) for p in rule_dict.get("ports", []))
        to_peers = tuple(cls.normalize_peer(peer) for peer in rule_dict.get("to", []))
        return NetworkPolicyEgressRule.create(to_peers=to_peers, ports=ports)

    @classmethod
    def normalize_policy(
        cls,
        doc: dict[str, Any],
        default_namespace: str = "default",
        generation: int = 1,
        version_id: str = "v1",
    ) -> PolicyVersion:
        metadata = doc["metadata"]
        name = metadata["name"]
        namespace = metadata.get("namespace", default_namespace)
        if not namespace:
            namespace = default_namespace

        identity = PolicyIdentity(namespace=namespace, name=name)
        spec = doc.get("spec", {})

        pod_selector = cls.normalize_selector(spec.get("podSelector"))

        # Default policyTypes per Kubernetes API specification
        raw_types = spec.get("policyTypes")
        if raw_types is not None:
            policy_types = tuple(raw_types)
        else:
            if "egress" in spec:
                policy_types = ("Ingress", "Egress")
            else:
                policy_types = ("Ingress",)

        ingress_rules = [cls.normalize_ingress_rule(r) for r in spec.get("ingress", [])]
        egress_rules = [cls.normalize_egress_rule(r) for r in spec.get("egress", [])]

        return PolicyVersion.create(
            identity=identity,
            generation=generation,
            version_id=version_id,
            pod_selector=pod_selector,
            policy_types=policy_types,
            ingress_rules=ingress_rules,
            egress_rules=egress_rules,
        )
