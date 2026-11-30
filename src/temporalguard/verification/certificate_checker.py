from __future__ import annotations
from typing import Sequence, Mapping
from temporalguard.models.pod import Pod
from temporalguard.models.namespace import Namespace
from temporalguard.models.invariant import SecurityInvariantSet
from temporalguard.models.state import CanonicalState
from temporalguard.transitions.base import TransitionModel
from temporalguard.semantics.connectivity import extract_invariant_flows
from temporalguard.verification.connectivity_bounds import DirectionalConnectivityBounds
from temporalguard.verification.version_domains import FutureVersionDomainBuilder
from temporalguard.verification.certificates import SafetyCertificate, FlowBoundProof


class CertificateChecker:
    """
    Independent certificate checker validating inductive safety certificates.
    Performs integrity, semantic consistency, future-domain containment,
    and ground-truth envelope bound recalculation.
    """

    @classmethod
    def check_certificate(
        cls,
        certificate: SafetyCertificate,
        state: CanonicalState,
        invariant_set: SecurityInvariantSet,
        model: TransitionModel | None = None,
        pods: Sequence[Pod] | None = None,
        namespaces: Mapping[str, Namespace] | None = None,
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

        # 3. Model match check
        if model is not None and certificate.model_name != model.model_name:
            return False, f"MODEL_MISMATCH: Certificate model {certificate.model_name} != {model.model_name}"

        # 4. Invariant completeness check
        required_inv_ids = set(inv.invariant_id for inv in invariant_set.invariants)
        certified_inv_ids = set(certificate.certified_invariants)
        if not required_inv_ids.issubset(certified_inv_ids):
            missing = required_inv_ids - certified_inv_ids
            return False, f"INCOMPLETE_INVARIANTS: Missing invariants {missing}"

        # 5. Proof soundness check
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

        # 6. Independent mathematical recalculation (zero-trust check if model and pods provided)
        if model is not None and pods is not None and namespaces is not None:
            future_domains = FutureVersionDomainBuilder.build_future_domains(state, model, pods)
            pods_map = {p.qualified_name: p for p in pods}
            invariant_flows = extract_invariant_flows(invariant_set, pods, namespaces)

            proofs_map = {p.flow_key: p for p in certificate.flow_proofs}

            for inv, flow in invariant_flows:
                flow_key = f"{flow.source_qualified_name}->{flow.destination_qualified_name}:{flow.destination_port}"
                if flow_key not in proofs_map:
                    return False, f"MISSING_FLOW_PROOF: Flow {flow_key} has no proof in certificate"

                proof = proofs_map[flow_key]
                src_pod = pods_map[flow.source_qualified_name]
                dst_pod = pods_map[flow.destination_qualified_name]

                src_doms = list(future_domains.get(src_pod.qualified_name, {}).values())
                dst_doms = list(future_domains.get(dst_pod.qualified_name, {}).values())

                use_joint = "JOINT" in certificate.algorithm or "HYBRID" in certificate.algorithm
                if use_joint:
                    eg_low, eg_up = DirectionalConnectivityBounds.compute_joint_bounds(src_doms, flow, src_pod, dst_pod, "Egress", namespaces)
                    in_low, in_up = DirectionalConnectivityBounds.compute_joint_bounds(dst_doms, flow, dst_pod, src_pod, "Ingress", namespaces)
                else:
                    eg_low, eg_up = DirectionalConnectivityBounds.compute_basic_bounds(src_doms, flow, src_pod, dst_pod, "Egress", namespaces)
                    in_low, in_up = DirectionalConnectivityBounds.compute_basic_bounds(dst_doms, flow, dst_pod, src_pod, "Ingress", namespaces)

                recomputed_low = eg_low and in_low
                recomputed_up = eg_up and in_up

                if proof.lower_bound != recomputed_low or proof.upper_bound != recomputed_up:
                    return False, (
                        f"CLAIMED_BOUND_MISMATCH: For flow {flow_key}, certificate claimed "
                        f"(low={proof.lower_bound}, up={proof.upper_bound}) but recomputation yielded "
                        f"(low={recomputed_low}, up={recomputed_up})"
                    )

        return True, "CERTIFICATE_VALID"
