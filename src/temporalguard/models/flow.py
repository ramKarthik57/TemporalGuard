from __future__ import annotations
from dataclasses import dataclass


@dataclass(frozen=True, slots=True)
class Flow:
    """
    Representation of a discrete Layer 4 TCP communication attempt.
    f = (source_pod, destination_pod, TCP, destination_port)
    """
    source_pod: str
    source_namespace: str
    destination_pod: str
    destination_namespace: str
    protocol: str = "TCP"
    destination_port: int = 80

    def __post_init__(self) -> None:
        if self.source_pod == self.destination_pod and self.source_namespace == self.destination_namespace:
            raise ValueError("Loopback flow to same pod is not modeled as inter-pod communication")
        if self.protocol.upper() != "TCP":
            raise ValueError(f"Flow protocol must be TCP, got {self.protocol}")
        if not (1 <= self.destination_port <= 65535):
            raise ValueError(f"Port must be between 1 and 65535, got {self.destination_port}")

    @property
    def source_qualified_name(self) -> str:
        return f"{self.source_namespace}/{self.source_pod}"

    @property
    def destination_qualified_name(self) -> str:
        return f"{self.destination_namespace}/{self.destination_pod}"

    def __repr__(self) -> str:
        return f"Flow({self.source_qualified_name} -> {self.destination_qualified_name}:{self.destination_port}/{self.protocol})"
