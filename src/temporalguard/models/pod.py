from __future__ import annotations
from dataclasses import dataclass
from typing import Mapping


@dataclass(frozen=True, slots=True)
class Pod:
    """Immutable representation of a Kubernetes Pod endpoint."""
    name: str
    namespace: str
    labels: tuple[tuple[str, str], ...] = ()

    @classmethod
    def create(cls, name: str, namespace: str, labels: Mapping[str, str] | None = None) -> Pod:
        if not name:
            raise ValueError("Pod name cannot be empty")
        if not namespace:
            raise ValueError("Pod namespace cannot be empty")
        sorted_labels = tuple(sorted(labels.items())) if labels else ()
        return cls(name=name, namespace=namespace, labels=sorted_labels)

    @property
    def qualified_name(self) -> str:
        return f"{self.namespace}/{self.name}"

    def get_labels_dict(self) -> dict[str, str]:
        return dict(self.labels)

    def __repr__(self) -> str:
        return f"Pod({self.qualified_name})"
