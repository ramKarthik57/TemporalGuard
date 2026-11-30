from __future__ import annotations
from dataclasses import dataclass
from typing import Mapping


@dataclass(frozen=True, slots=True)
class Namespace:
    """Immutable representation of a Kubernetes namespace."""
    name: str
    labels: tuple[tuple[str, str], ...] = ()

    @classmethod
    def create(cls, name: str, labels: Mapping[str, str] | None = None) -> Namespace:
        if not name:
            raise ValueError("Namespace name cannot be empty")
        sorted_labels = tuple(sorted(labels.items())) if labels else ()
        return cls(name=name, labels=sorted_labels)

    def get_labels_dict(self) -> dict[str, str]:
        return dict(self.labels)

    def __repr__(self) -> str:
        return f"Namespace({self.name})"
