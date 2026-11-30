from __future__ import annotations
from dataclasses import dataclass, field
from enum import Enum
from typing import Mapping


class EdgeValidity(str, Enum):
    VALID = "VALID"
    INVALID = "INVALID"
    UNKNOWN = "UNKNOWN"


@dataclass(frozen=True, slots=True)
class BoundaryEdge:
    """Directed edge in the BMRUP boundary graph representing candidate batch (i, j)."""
    source_index: int
    target_index: int
    operation_ids: tuple[int, ...]
    validity: EdgeValidity
    cost: int = 1  # Unit batch weight (internal barrier minimization)
    reason: str = ""


class BoundaryGraph:
    """
    BMRUP Deployment Boundary Graph G_BMRUP = (V, E).
    
    Vertices V = {0, 1, ..., n} represent converged synchronization configuration boundaries.
    Edges E subset V x V represent candidate batches (i, j) with i < j.
    """

    def __init__(self, n: int) -> None:
        self.n = n
        self.adj: dict[int, list[BoundaryEdge]] = {i: [] for i in range(n + 1)}
        self.edges: dict[tuple[int, int], BoundaryEdge] = {}

    def add_edge(self, edge: BoundaryEdge) -> None:
        self.adj[edge.source_index].append(edge)
        self.edges[(edge.source_index, edge.target_index)] = edge

    def get_edge(self, i: int, j: int) -> BoundaryEdge | None:
        return self.edges.get((i, j))

    def outgoing_edges(self, u: int) -> list[BoundaryEdge]:
        return self.adj.get(u, [])
