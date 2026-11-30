from __future__ import annotations
import time
from typing import Sequence, Mapping

from temporalguard.models.pod import Pod
from temporalguard.models.namespace import Namespace
from temporalguard.models.invariant import SecurityInvariantSet
from temporalguard.models.policy import PolicyVersion, PolicyOperation
from temporalguard.models.result import VerificationResult, VerificationStatus
from temporalguard.transitions.asynchronous_model import ModelM2
from temporalguard.verification.exhaustive import ExactVerifier
from temporalguard.verification.envelope_pruning import EnvelopePruningVerifier
from temporalguard.planning.models import PlanBatch, DeploymentPlan
from temporalguard.planning.plan_cache import PlanVerificationCache, BatchCacheKey
from temporalguard.planning.boundary_graph import EdgeValidity


class BatchVerifier:
    """
    Evaluates safety of a candidate batch (i, j) under asynchronous endpoint enforcement.
    
    A batch of operations (op_i, ..., op_{j-1}) starting from converged state C_i is safe
    iff all reachable asynchronous intermediate states under M2 satisfy invariant I.
    """

    def __init__(
        self,
        pods: Sequence[Pod],
        namespaces: Mapping[str, Namespace],
        invariants: SecurityInvariantSet,
        cache: PlanVerificationCache | None = None,
        use_icep: bool = True,
        max_states: int = 20_000,
        timeout_seconds: float = 10.0,
    ) -> None:
        self.pods = tuple(pods)
        self.namespaces = namespaces
        self.invariants = invariants
        self.cache = cache or PlanVerificationCache()
        self.use_icep = use_icep
        self.max_states = max_states
        self.timeout_seconds = timeout_seconds
        self.verification_calls = 0

    def verify_batch(
        self,
        initial_policies: Sequence[PolicyVersion],
        batch_operations: Sequence[PolicyOperation],
    ) -> tuple[EdgeValidity, str]:
        if not batch_operations:
            return EdgeValidity.VALID, "EMPTY_BATCH"

        self.verification_calls += 1

        # Check memoization cache
        init_hash = "".join(f"{p.identity.qualified_name}@{p.version_id}" for p in sorted(initial_policies, key=lambda x: x.identity.qualified_name))
        op_ids = tuple(op.op_id for op in batch_operations)
        inv_hash = "".join(inv.invariant_id for inv in sorted(self.invariants.invariants, key=lambda x: x.invariant_id))
        cache_key = BatchCacheKey.create(init_hash, op_ids, inv_hash)

        cached_res = self.cache.get(cache_key)
        if cached_res is not None:
            if cached_res.status == VerificationStatus.SAFE_WITHIN_MODEL:
                return EdgeValidity.VALID, f"CACHED_SAFE ({cached_res.algorithm})"
            elif cached_res.status == VerificationStatus.UNSAFE_WITHIN_MODEL:
                return EdgeValidity.INVALID, f"CACHED_UNSAFE ({cached_res.algorithm})"
            else:
                return EdgeValidity.UNKNOWN, f"CACHED_UNKNOWN ({cached_res.algorithm})"

        # Instantiate asynchronous transition model M2 for this isolated batch
        model_m2 = ModelM2(
            initial_policies=initial_policies,
            operations=batch_operations,
            pods=self.pods,
        )

        verifier: Any
        if self.use_icep:
            verifier = EnvelopePruningVerifier(
                transition_model=model_m2,
                invariant_set=self.invariants,
                pods=self.pods,
                namespaces=self.namespaces,
                scenario_id="batch-verification",
                max_states=self.max_states,
                timeout_seconds=self.timeout_seconds,
            )
        else:
            verifier = ExactVerifier(
                transition_model=model_m2,
                invariant_set=self.invariants,
                pods=self.pods,
                namespaces=self.namespaces,
                scenario_id="batch-verification",
                max_states=self.max_states,
                timeout_seconds=self.timeout_seconds,
            )

        res = verifier.verify()
        self.cache.put(cache_key, res)

        if res.status == VerificationStatus.SAFE_WITHIN_MODEL:
            return EdgeValidity.VALID, f"{res.algorithm}_SAFE"
        elif res.status == VerificationStatus.UNSAFE_WITHIN_MODEL:
            return EdgeValidity.INVALID, f"{res.algorithm}_UNSAFE"
        else:
            return EdgeValidity.UNKNOWN, f"{res.algorithm}_{res.status.value}"
