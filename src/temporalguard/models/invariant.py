from __future__ import annotations
from dataclasses import dataclass
from enum import Enum
from typing import Sequence
from temporalguard.models.policy import LabelSelector


class InvariantType(str, Enum):
    FORBIDDEN = "forbidden-connectivity"
    REQUIRED = "required-connectivity"


@dataclass(frozen=True, slots=True)
class SecurityInvariant:
    """A formal security invariant specification."""
    invariant_id: str
    inv_type: InvariantType
    description: str
    source_namespace_selector: LabelSelector | None = None
    source_pod_selector: LabelSelector | None = None
    dest_namespace_selector: LabelSelector | None = None
    dest_pod_selector: LabelSelector | None = None
    protocol: str = "TCP"
    ports: tuple[int, ...] = ()

    @classmethod
    def create(
        cls,
        invariant_id: str,
        inv_type: InvariantType | str,
        description: str = "",
        source_namespace_selector: LabelSelector | None = None,
        source_pod_selector: LabelSelector | None = None,
        dest_namespace_selector: LabelSelector | None = None,
        dest_pod_selector: LabelSelector | None = None,
        protocol: str = "TCP",
        ports: Sequence[int] | None = None,
    ) -> SecurityInvariant:
        itype = InvariantType(inv_type) if isinstance(inv_type, str) else inv_type
        proto_norm = protocol.upper().strip()
        if proto_norm != "TCP":
            raise ValueError(f"Unsupported invariant protocol: {protocol}")
        sorted_ports = tuple(sorted(ports)) if ports else ()
        return cls(
            invariant_id=invariant_id,
            inv_type=itype,
            description=description,
            source_namespace_selector=source_namespace_selector,
            source_pod_selector=source_pod_selector,
            dest_namespace_selector=dest_namespace_selector,
            dest_pod_selector=dest_pod_selector,
            protocol=proto_norm,
            ports=sorted_ports,
        )

    @property
    def is_forbidden(self) -> bool:
        return self.inv_type == InvariantType.FORBIDDEN

    @property
    def is_required(self) -> bool:
        return self.inv_type == InvariantType.REQUIRED

    def __repr__(self) -> str:
        return f"Invariant({self.invariant_id}: {self.inv_type.value} '{self.description}')"


@dataclass(frozen=True, slots=True)
class SecurityInvariantSet:
    """Collection of security invariants."""
    name: str
    invariants: tuple[SecurityInvariant, ...] = ()

    @classmethod
    def create(cls, name: str, invariants: Sequence[SecurityInvariant] | None = None) -> SecurityInvariantSet:
        invs = tuple(invariants) if invariants is not None else ()
        return cls(name=name, invariants=invs)
