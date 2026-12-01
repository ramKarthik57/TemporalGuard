from __future__ import annotations
from typing import Sequence, Mapping, Any

from temporalguard.models.pod import Pod
from temporalguard.models.namespace import Namespace
from temporalguard.models.invariant import SecurityInvariantSet
from temporalguard.models.policy import PolicyVersion, PolicyOperation, PolicyOperationType
from temporalguard.models.result import VerificationStatus
from temporalguard.transitions.asynchronous_model import ModelM2
from temporalguard.verification.exhaustive import ExactVerifier
from temporalguard.verification.envelope_pruning import EnvelopePruningVerifier
from temporalguard.planning.plan_cache import PlanVerificationCache, BatchCacheKey
from temporalguard.planning.boundary_graph import EdgeValidity


class BatchVerifier:
    """
    Evaluates safety and completion of a candidate batch (i, j) under asynchronous endpoint enforcement.

    A batch of operations (op_i, ..., op_{j-1}) starting from converged state C_i is VALID iff:
      1. Its operations satisfy resource lifecycle and intra-batch dependency completion (no deadlock).
      2. All reachable asynchronous intermediate states under M2 satisfy invariant I.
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

    @staticmethod
    def _serialize_policy(p: PolicyVersion | None) -> dict[str, Any] | None:
        if p is None:
            return None
        return {
            "id": p.identity.qualified_name,
            "ver": p.version_id,
            "gen": p.generation,
            "sel": repr(p.pod_selector),
            "types": list(p.policy_types),
            "in": [repr(r) for r in p.ingress_rules],
            "eg": [repr(r) for r in p.egress_rules],
        }

    def _build_canonical_key(
        self,
        initial_policies: Sequence[PolicyVersion],
        batch_operations: Sequence[PolicyOperation],
    ) -> BatchCacheKey:
        payload = {
            "model": "M2_ASYNCHRONOUS",
            "algorithm": "TG-ENV-JOINT" if self.use_icep else "TG-EXACT",
            "max_states": self.max_states,
            "timeout_seconds": self.timeout_seconds,
            "pods": [{"name": p.qualified_name, "labels": list(p.labels)} for p in sorted(self.pods, key=lambda x: x.qualified_name)],
            "namespaces": [{"name": k, "labels": list(v.labels)} for k, v in sorted(self.namespaces.items())],
            "initial": [self._serialize_policy(p) for p in sorted(initial_policies, key=lambda x: x.identity.qualified_name)],
            "ops": [
                {
                    "op_id": op.op_id,
                    "type": op.op_type.value,
                    "pol": op.identity.qualified_name,
                    "deps": list(op.depends_on),
                    "target": self._serialize_policy(op.target_version),
                }
                for op in batch_operations
            ],
            "invariants": [
                {
                    "id": inv.invariant_id,
                    "type": inv.inv_type,
                    "src_ns": repr(inv.source_namespace_selector),
                    "src_pod": repr(inv.source_pod_selector),
                    "dst_ns": repr(inv.dest_namespace_selector),
                    "dst_pod": repr(inv.dest_pod_selector),
                    "proto": inv.protocol,
                    "ports": list(inv.ports),
                }
                for inv in sorted(self.invariants.invariants, key=lambda x: x.invariant_id)
            ],
        }
        return BatchCacheKey.create_canonical(payload)

    @staticmethod
    def _check_batch_completion_feasible(
        initial_policies: Sequence[PolicyVersion],
        batch_operations: Sequence[PolicyOperation],
    ) -> tuple[bool, str, list[PolicyOperation]]:
        """
        Strips satisfied prefix dependencies and verifies batch-local completion
        (no intra-batch dependency deadlocks or invalid resource lifecycles).
        """
        batch_op_ids = {op.op_id for op in batch_operations}
        normalized_ops: list[PolicyOperation] = []
        for op in batch_operations:
            intra_deps = tuple(d for d in op.depends_on if d in batch_op_ids)
            normalized_ops.append(
                PolicyOperation(op.op_id, op.op_type, op.identity, op.target_version, depends_on=intra_deps)
            )

        # Simulate topological completion of normalized_ops against initial_policies
        active = {p.identity.qualified_name for p in initial_policies}
        completed: set[int] = set()
        remaining = list(normalized_ops)
        while remaining:
            progressed = False
            next_rem: list[PolicyOperation] = []
            for op in remaining:
                if all(d in completed for d in op.depends_on):
                    pk = op.identity.qualified_name
                    if op.op_type == PolicyOperationType.CREATE and pk not in active:
                        active.add(pk)
                        completed.add(op.op_id)
                        progressed = True
                        continue
                    elif op.op_type == PolicyOperationType.REPLACE and pk in active:
                        completed.add(op.op_id)
                        progressed = True
                        continue
                    elif op.op_type == PolicyOperationType.DELETE and pk in active:
                        active.remove(pk)
                        completed.add(op.op_id)
                        progressed = True
                        continue
                next_rem.append(op)
            if not progressed:
                return False, "BATCH_DEADLOCK_OR_LIFECYCLE_INVALID", normalized_ops
            remaining = next_rem

        return True, "OK", normalized_ops

    def verify_batch(
        self,
        initial_policies: Sequence[PolicyVersion],
        batch_operations: Sequence[PolicyOperation],
    ) -> tuple[EdgeValidity, str]:
        if not batch_operations:
            return EdgeValidity.VALID, "EMPTY_BATCH"

        self.verification_calls += 1

        cache_key = self._build_canonical_key(initial_policies, batch_operations)
        cached_res = self.cache.get(cache_key)
        if cached_res is not None:
            if cached_res.status == VerificationStatus.SAFE_WITHIN_MODEL:
                return EdgeValidity.VALID, f"CACHED_SAFE ({cached_res.algorithm})"
            elif cached_res.status == VerificationStatus.UNSAFE_WITHIN_MODEL:
                return EdgeValidity.INVALID, f"CACHED_UNSAFE ({cached_res.algorithm})"

        feasible, f_reason, norm_ops = self._check_batch_completion_feasible(initial_policies, batch_operations)
        if not feasible:
            return EdgeValidity.INVALID, f_reason

        model_m2 = ModelM2(
            initial_policies=initial_policies,
            operations=norm_ops,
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
            if res.metrics.deadlocks_observed > 0:
                return EdgeValidity.INVALID, f"{res.algorithm}_DEADLOCK_DETECTED"
            return EdgeValidity.VALID, f"{res.algorithm}_SAFE"
        elif res.status == VerificationStatus.UNSAFE_WITHIN_MODEL:
            return EdgeValidity.INVALID, f"{res.algorithm}_UNSAFE"
        else:
            return EdgeValidity.UNKNOWN, f"{res.algorithm}_{res.status.value}"
