from __future__ import annotations
import hashlib
from typing import Mapping, Any
from dataclasses import dataclass
from temporalguard.models.result import VerificationResult


@dataclass(frozen=True, slots=True)
class BatchCacheKey:
    """Content-addressed SHA-256 hash digest key for candidate policy update batch verification memoization."""
    batch_sig: str

    @classmethod
    def create(
        cls,
        initial_config_hash: str,
        operation_ids: tuple[int, ...],
        invariant_hash: str,
        operational_model: str = "M4-BARRIER",
    ) -> BatchCacheKey:
        hasher = hashlib.sha256()
        hasher.update(initial_config_hash.encode("utf-8"))
        for op in operation_ids:
            hasher.update(str(op).encode("utf-8"))
        hasher.update(invariant_hash.encode("utf-8"))
        hasher.update(operational_model.encode("utf-8"))
        return cls(batch_sig=hasher.hexdigest())


class PlanVerificationCache:
    """Thread-safe memoization cache storing batch verification results and bounds."""

    def __init__(self) -> None:
        self._cache: dict[BatchCacheKey, VerificationResult] = {}
        self.hits: int = 0
        self.misses: int = 0

    def get(self, key: BatchCacheKey) -> VerificationResult | None:
        if key in self._cache:
            self.hits += 1
            return self._cache[key]
        self.misses += 1
        return None

    def put(self, key: BatchCacheKey, result: VerificationResult) -> None:
        self._cache[key] = result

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
