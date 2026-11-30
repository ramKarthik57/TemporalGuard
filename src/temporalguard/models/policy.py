from __future__ import annotations
from dataclasses import dataclass
from enum import Enum
from typing import Mapping, Sequence


class Operator(str, Enum):
    IN = "In"
    NOT_IN = "NotIn"
    EXISTS = "Exists"
    DOES_NOT_EXIST = "DoesNotExist"


@dataclass(frozen=True, slots=True)
class LabelSelectorRequirement:
    """Requirement in a matchExpression."""
    key: str
    operator: str
    values: tuple[str, ...] = ()

    @classmethod
    def create(cls, key: str, operator: str, values: Sequence[str] | None = None) -> LabelSelectorRequirement:
        op_norm = operator.strip()
        vals = tuple(sorted(values)) if values else ()
        if op_norm in (Operator.IN.value, Operator.NOT_IN.value) and not vals:
            raise ValueError(f"Operator {op_norm} requires at least one value")
        if op_norm in (Operator.EXISTS.value, Operator.DOES_NOT_EXIST.value) and vals:
            raise ValueError(f"Operator {op_norm} cannot have values")
        return cls(key=key, operator=op_norm, values=vals)


@dataclass(frozen=True, slots=True)
class LabelSelector:
    """Kubernetes LabelSelector containing matchLabels and matchExpressions."""
    match_labels: tuple[tuple[str, str], ...] = ()
    match_expressions: tuple[LabelSelectorRequirement, ...] = ()

    @classmethod
    def create(
        cls,
        match_labels: Mapping[str, str] | None = None,
        match_expressions: Sequence[LabelSelectorRequirement] | None = None,
    ) -> LabelSelector:
        sorted_labels = tuple(sorted(match_labels.items())) if match_labels else ()
        sorted_exprs = tuple(sorted(match_expressions, key=lambda x: (x.key, x.operator))) if match_expressions else ()
        return cls(match_labels=sorted_labels, match_expressions=sorted_exprs)

    @classmethod
    def match_all(cls) -> LabelSelector:
        """An empty selector selecting all items within scope."""
        return cls()

    @property
    def is_empty(self) -> bool:
        return len(self.match_labels) == 0 and len(self.match_expressions) == 0


@dataclass(frozen=True, slots=True)
class NetworkPolicyPort:
    """NetworkPolicyPort specification. Currently restricted to TCP."""
    protocol: str = "TCP"
    port: int | None = None  # None indicates wildcard (all ports)

    @classmethod
    def create(cls, protocol: str = "TCP", port: int | None = None) -> NetworkPolicyPort:
        proto_norm = protocol.upper().strip()
        if proto_norm != "TCP":
            raise ValueError(f"Unsupported protocol: {protocol}. Initial research scope supports TCP only.")
        if port is not None and not (1 <= port <= 65535):
            raise ValueError(f"Port must be between 1 and 65535, got {port}")
        return cls(protocol=proto_norm, port=port)

    @property
    def is_wildcard(self) -> bool:
        return self.port is None


@dataclass(frozen=True, slots=True)
class NetworkPolicyPeer:
    """Peer specification in an ingress or egress rule."""
    pod_selector: LabelSelector | None = None
    namespace_selector: LabelSelector | None = None

    @classmethod
    def create(
        cls,
        pod_selector: LabelSelector | None = None,
        namespace_selector: LabelSelector | None = None,
    ) -> NetworkPolicyPeer:
        return cls(pod_selector=pod_selector, namespace_selector=namespace_selector)

    @property
    def is_all_pods(self) -> bool:
        """True if peer matches all pods (empty peer object: {})."""
        return self.pod_selector is None and self.namespace_selector is None


@dataclass(frozen=True, slots=True)
class NetworkPolicyIngressRule:
    """Ingress rule with from peers and ports."""
    from_peers: tuple[NetworkPolicyPeer, ...] = ()
    ports: tuple[NetworkPolicyPort, ...] = ()

    @classmethod
    def create(
        cls,
        from_peers: Sequence[NetworkPolicyPeer] | None = None,
        ports: Sequence[NetworkPolicyPort] | None = None,
    ) -> NetworkPolicyIngressRule:
        return cls(
            from_peers=tuple(from_peers) if from_peers is not None else (),
            ports=tuple(ports) if ports is not None else (),
        )


@dataclass(frozen=True, slots=True)
class NetworkPolicyEgressRule:
    """Egress rule with to peers and ports."""
    to_peers: tuple[NetworkPolicyPeer, ...] = ()
    ports: tuple[NetworkPolicyPort, ...] = ()

    @classmethod
    def create(
        cls,
        to_peers: Sequence[NetworkPolicyPeer] | None = None,
        ports: Sequence[NetworkPolicyPort] | None = None,
    ) -> NetworkPolicyEgressRule:
        return cls(
            to_peers=tuple(to_peers) if to_peers is not None else (),
            ports=tuple(ports) if ports is not None else (),
        )


@dataclass(frozen=True, slots=True)
class PolicyIdentity:
    """Unique namespace-qualified identity of a NetworkPolicy resource."""
    namespace: str
    name: str

    @property
    def qualified_name(self) -> str:
        return f"{self.namespace}/{self.name}"

    def __repr__(self) -> str:
        return f"PolicyIdentity({self.qualified_name})"


@dataclass(frozen=True, slots=True)
class PolicyVersion:
    """Concrete version of a NetworkPolicy."""
    identity: PolicyIdentity
    generation: int
    version_id: str
    pod_selector: LabelSelector
    policy_types: tuple[str, ...]
    ingress_rules: tuple[NetworkPolicyIngressRule, ...] = ()
    egress_rules: tuple[NetworkPolicyEgressRule, ...] = ()

    @classmethod
    def create(
        cls,
        identity: PolicyIdentity,
        version_id: str,
        pod_selector: LabelSelector,
        policy_types: Sequence[str],
        generation: int = 1,
        ingress_rules: Sequence[NetworkPolicyIngressRule] | None = None,
        egress_rules: Sequence[NetworkPolicyEgressRule] | None = None,
    ) -> PolicyVersion:
        types_norm = tuple(sorted(set(t.strip().capitalize() for t in policy_types)))
        for t in types_norm:
            if t not in ("Ingress", "Egress"):
                raise ValueError(f"Invalid policyType: {t}. Must be Ingress or Egress.")
        return cls(
            identity=identity,
            generation=generation,
            version_id=version_id,
            pod_selector=pod_selector,
            policy_types=types_norm,
            ingress_rules=tuple(ingress_rules) if ingress_rules is not None else (),
            egress_rules=tuple(egress_rules) if egress_rules is not None else (),
        )

    @property
    def isolates_ingress(self) -> bool:
        return "Ingress" in self.policy_types

    @property
    def isolates_egress(self) -> bool:
        return "Egress" in self.policy_types

    def __repr__(self) -> str:
        return f"PolicyVersion({self.identity.qualified_name}@{self.version_id}#gen{self.generation})"


class PolicyOperationType(str, Enum):
    CREATE = "CREATE"
    REPLACE = "REPLACE"
    DELETE = "DELETE"


@dataclass(frozen=True, slots=True)
class PolicyOperation:
    """An authorized policy update operation in a deployment plan."""
    op_id: int
    op_type: PolicyOperationType
    identity: PolicyIdentity
    target_version: PolicyVersion | None = None
    depends_on: tuple[int, ...] = ()

    def __repr__(self) -> str:
        ver_str = self.target_version.version_id if self.target_version else "None"
        deps_str = f" deps={list(self.depends_on)}" if self.depends_on else ""
        return f"Op({self.op_id}: {self.op_type.value} {self.identity.qualified_name} -> {ver_str}{deps_str})"
