from __future__ import annotations
from dataclasses import dataclass
from typing import Mapping
from temporalguard.models.policy import PolicyIdentity, PolicyVersion


@dataclass(frozen=True, slots=True)
class PendingEvent:
    """
    Explicit, uniquely identified pending policy delivery event.
    PendingEvent = (event_id, op_id, endpoint, endpoint_namespace, policy_identity, generation, version)
    """
    event_id: int
    op_id: int
    endpoint: str
    endpoint_namespace: str
    policy_identity: PolicyIdentity
    generation: int
    version: PolicyVersion | None  # None indicates deletion/absence

    @property
    def endpoint_qualified_name(self) -> str:
        return f"{self.endpoint_namespace}/{self.endpoint}"

    def __repr__(self) -> str:
        ver_str = self.version.version_id if self.version else "None"
        return f"PendingEvt({self.event_id}#op{self.op_id} -> {self.endpoint_qualified_name} for {self.policy_identity.qualified_name}@{ver_str}#gen{self.generation})"


@dataclass(frozen=True, slots=True)
class CanonicalState:
    """
    Canonical representation of a search state.
    Two states are equal iff their structural representations match exactly.
    """
    completed_ops: int  # Bitmask of completed operation IDs
    desired_versions: tuple[tuple[PolicyIdentity, tuple[str, int]], ...]  # policy -> (version_id, generation)
    endpoint_views: tuple[tuple[str, tuple[tuple[PolicyIdentity, tuple[str, int]], ...]], ...]  # endpoint -> policy -> (version_id, generation)
    pending_events: tuple[PendingEvent, ...]
    sync_stage: int = 0

    @classmethod
    def create(
        cls,
        completed_ops: int,
        desired_versions: Mapping[PolicyIdentity, tuple[str, int]],
        endpoint_views: Mapping[str, Mapping[PolicyIdentity, tuple[str, int]]],
        pending_events: tuple[PendingEvent, ...],
        sync_stage: int = 0,
    ) -> CanonicalState:
        sorted_desired = tuple(sorted(desired_versions.items(), key=lambda x: x[0].qualified_name))
        sorted_endpoints = tuple(
            sorted(
                (ep, tuple(sorted(pols.items(), key=lambda x: x[0].qualified_name)))
                for ep, pols in endpoint_views.items()
            )
        )
        sorted_events = tuple(sorted(pending_events, key=lambda x: x.event_id))
        return cls(
            completed_ops=completed_ops,
            desired_versions=sorted_desired,
            endpoint_views=sorted_endpoints,
            pending_events=sorted_events,
            sync_stage=sync_stage,
        )

    def get_desired_map(self) -> dict[PolicyIdentity, tuple[str, int]]:
        return dict(self.desired_versions)

    def get_endpoint_view(self, endpoint_qualified_name: str) -> dict[PolicyIdentity, tuple[str, int]]:
        for ep, pols in self.endpoint_views:
            if ep == endpoint_qualified_name:
                return dict(pols)
        return {}

    def is_op_completed(self, op_id: int) -> bool:
        return bool(self.completed_ops & (1 << op_id))

    def canonical_hash(self) -> str:
        """Returns a deterministic SHA-256 hash of the canonical state representation."""
        import hashlib
        hasher = hashlib.sha256()
        hasher.update(str(self.completed_ops).encode("utf-8"))
        hasher.update(str(self.desired_versions).encode("utf-8"))
        hasher.update(str(self.endpoint_views).encode("utf-8"))
        hasher.update(str(self.pending_events).encode("utf-8"))
        hasher.update(str(self.sync_stage).encode("utf-8"))
        return hasher.hexdigest()
