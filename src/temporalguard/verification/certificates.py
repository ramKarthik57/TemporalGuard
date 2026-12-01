from __future__ import annotations
from dataclasses import dataclass, field
import hashlib
import json
from typing import Sequence, Any


@dataclass(frozen=True, slots=True)
class FlowBoundProof:
    """Proof record for a specific invariant flow envelope bounds."""
    flow_key: str
    invariant_id: str
    invariant_type: str
    lower_bound: bool
    upper_bound: bool
    is_safe: bool


@dataclass(frozen=True, slots=True)
class SafetyCertificate:
    """
    Independently checkable inductive safety certificate for a pruned state subtree.
    Enables zero-expansion verification of invariant satisfaction for all reachable descendants.
    """
    state_hash: str
    scenario_id: str
    algorithm: str
    model_name: str
    certified_invariants: tuple[str, ...]
    flow_proofs: tuple[FlowBoundProof, ...]
    integrity_digest: str

    @classmethod
    def create(
        cls,
        state_hash: str,
        scenario_id: str,
        algorithm: str,
        certified_invariants: Sequence[str],
        flow_proofs: Sequence[FlowBoundProof],
        model_name: str,
    ) -> SafetyCertificate:
        if not model_name:
            raise ValueError("Explicit model_name is required for SafetyCertificate.create")
        invs_tuple = tuple(sorted(certified_invariants))
        proofs_tuple = tuple(sorted(flow_proofs, key=lambda x: (x.invariant_id, x.flow_key)))

        # Compute tamper-evident digest over certificate fields
        hasher = hashlib.sha256()
        hasher.update(state_hash.encode("utf-8"))
        hasher.update(scenario_id.encode("utf-8"))
        hasher.update(algorithm.encode("utf-8"))
        hasher.update(model_name.encode("utf-8"))
        for inv in invs_tuple:
            hasher.update(inv.encode("utf-8"))
        for p in proofs_tuple:
            hasher.update(f"{p.flow_key}:{p.invariant_id}:{p.invariant_type}:{p.lower_bound}:{p.upper_bound}:{p.is_safe}".encode("utf-8"))
        digest = hasher.hexdigest()

        return cls(
            state_hash=state_hash,
            scenario_id=scenario_id,
            algorithm=algorithm,
            model_name=model_name,
            certified_invariants=invs_tuple,
            flow_proofs=proofs_tuple,
            integrity_digest=digest,
        )

    def verify_integrity(self) -> bool:
        """Verifies that the certificate contents match its cryptographic digest."""
        hasher = hashlib.sha256()
        hasher.update(self.state_hash.encode("utf-8"))
        hasher.update(self.scenario_id.encode("utf-8"))
        hasher.update(self.algorithm.encode("utf-8"))
        hasher.update(self.model_name.encode("utf-8"))
        for inv in self.certified_invariants:
            hasher.update(inv.encode("utf-8"))
        for p in self.flow_proofs:
            hasher.update(f"{p.flow_key}:{p.invariant_id}:{p.invariant_type}:{p.lower_bound}:{p.upper_bound}:{p.is_safe}".encode("utf-8"))
        expected = hasher.hexdigest()
        return self.integrity_digest == expected
