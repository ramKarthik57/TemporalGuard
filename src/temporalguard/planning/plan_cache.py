from __future__ import annotations
import hashlib
import json
from typing import Any
from dataclasses import dataclass
from temporalguard.planning.boundary_graph import EdgeValidity


@dataclass(frozen=True, slots=True)
class BatchCacheKey:
    """Content-addressed SHA-256 hash digest key for candidate policy update batch verification memoization."""
    batch_sig: str

    @classmethod
    def create_canonical(cls, payload: dict[str, Any]) -> BatchCacheKey:
        """Creates a collision-resistant SHA-256 key from canonical structured JSON."""
        canonical_bytes = json.dumps(payload, sort_keys=True, separators=(",", ":")).encode("utf-8")
        return cls(batch_sig=hashlib.sha256(canonical_bytes).hexdigest())

    @classmethod
    def create(
        cls,
        initial_config_hash: str,
        operation_ids: tuple[int, ...],
        invariant_hash: str,
        operational_model: str = "M4-BARRIER",
    ) -> BatchCacheKey:
        return cls.create_canonical({
            "initial": initial_config_hash,
            "ops": list(operation_ids),
            "invariants": invariant_hash,
            "model": operational_model,
        })


class PlanVerificationCache:
    """Memoization cache storing final conclusive batch validity decisions (validity, reason)."""

    def __init__(self) -> None:
        self._cache: dict[BatchCacheKey, tuple[EdgeValidity, str]] = {}
        self.hits: int = 0
        self.misses: int = 0

    def get(self, key: BatchCacheKey) -> tuple[EdgeValidity, str] | None:
        if key in self._cache:
            self.hits += 1
            return self._cache[key]
        self.misses += 1
        return None

    def put(self, key: BatchCacheKey, decision: tuple[EdgeValidity, str]) -> None:
        validity, _ = decision
        # Never cache incomplete/UNKNOWN outcomes as reusable results
        if validity in (EdgeValidity.VALID, EdgeValidity.INVALID):
            self._cache[key] = decision

    def clear(self) -> None:
        self._cache.clear()
        self.hits = 0
        self.misses = 0

    @property
    def total_lookups(self) -> int:
        return self.hits + self.misses

    @property
    def hit_ratio(self) -> float:
        if self.total_lookups == 0:
            return 0.0
        return self.hits / self.total_lookups
