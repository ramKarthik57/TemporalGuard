from __future__ import annotations
from typing import Sequence, Mapping
from temporalguard.models.pod import Pod
from temporalguard.models.namespace import Namespace
from temporalguard.models.invariant import SecurityInvariantSet
from temporalguard.models.state import CanonicalState
from temporalguard.verification.certificates import SafetyCertificate, FlowBoundProof


class CertificateChecker:
    """
    Independent certificate checker validating inductive safety certificates.
    Performs integrity, semantic consistency, and envelope bound checks.
    """

    @classmethod
    def check_certificate(
        cls,
        certificate: SafetyCertificate,
        state: CanonicalState,
        invariant_set: SecurityInvariantSet,
    ) -> tuple[bool, str]:
        """
        Validates safety certificate for a given state.
        Returns: (is_valid, reason).
        """
        # 1. Cryptographic integrity check
        if not certificate.verify_integrity():
            return False, "TAMPER_DETECTED: Cryptographic digest mismatch"

        # 2. State hash match check
        actual_hash = state.canonical_hash()
        if certificate.state_hash != actual_hash:
            return False, f"STATE_MISMATCH: Certificate state_hash {certificate.state_hash} != {actual_hash}"

        # 3. Invariant completeness check
        required_inv_ids = set(inv.invariant_id for inv in invariant_set.invariants)
        certified_inv_ids = set(certificate.certified_invariants)
        if not required_inv_ids.issubset(certified_inv_ids):
            missing = required_inv_ids - certified_inv_ids
            return False, f"INCOMPLETE_INVARIANTS: Missing invariants {missing}"

        # 4. Proof soundness check
        for proof in certificate.flow_proofs:
            if not proof.is_safe:
                return False, f"UNSAFE_PROOF: Flow {proof.flow_key} marked is_safe=False"

            if proof.invariant_type == "forbidden-connectivity":
                # For forbidden connectivity, upper bound must be False (flow cannot occur)
                if proof.upper_bound is not False:
                    return False, f"INVALID_BOUND: forbidden-connectivity requires upper_bound=False, got {proof.upper_bound}"
            elif proof.invariant_type == "required-connectivity":
                # For required connectivity, lower bound must be True (flow always occurs)
                if proof.lower_bound is not True:
                    return False, f"INVALID_BOUND: required-connectivity requires lower_bound=True, got {proof.lower_bound}"

        return True, "CERTIFICATE_VALID"
