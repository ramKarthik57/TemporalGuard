from __future__ import annotations
from typing import Sequence, Mapping
from temporalguard.models.pod import Pod
from temporalguard.models.namespace import Namespace
from temporalguard.models.invariant import SecurityInvariantSet
from temporalguard.models.state import CanonicalState
from temporalguard.transitions.base import TransitionModel
from temporalguard.semantics.connectivity import extract_invariant_flows
from temporalguard.verification.connectivity_bounds import DirectionalConnectivityBounds
from temporalguard.verification.version_domains import FutureVersionDomainBuilder, SUPPORTED_DOMAIN_MODELS
from temporalguard.verification.certificates import SafetyCertificate, FlowBoundProof


class CertificateChecker:
    """
    Independent certificate checker validating inductive safety certificates.
    Performs integrity, semantic consistency, future-domain containment,
    and ground-truth envelope bound recalculation.
    """

    @classmethod
    def check_integrity_only(cls, certificate: SafetyCertificate) -> tuple[bool, str]:
        """Checks unkeyed SHA-256 integrity only; does NOT establish semantic validity."""
        if not certificate.verify_integrity():
            return False, "TAMPER_DETECTED: Cryptographic digest mismatch"
        return True, "INTEGRITY_VALID_ONLY"

    @classmethod
    def check_certificate(
        cls,
        certificate: SafetyCertificate,
        state: CanonicalState,
        invariant_set: SecurityInvariantSet,
        model: TransitionModel | None = None,
        pods: Sequence[Pod] | None = None,
        namespaces: Mapping[str, Namespace] | None = None,
        expected_scenario_id: str | None = None,
    ) -> tuple[bool, str]:
        """
        Validates safety certificate for a given state with full trusted context.
        Returns: (is_valid, reason).
        """
        # 0. Trusted context is mandatory for semantic validation
        if model is None or pods is None or namespaces is None:
            return False, "INSUFFICIENT_CONTEXT: Full semantic validation requires model, pods, and namespaces"

        # 1. Cryptographic integrity check
        if not certificate.verify_integrity():
            return False, "TAMPER_DETECTED: Cryptographic digest mismatch"

        # 2. Scenario identity check (when provided)
        if expected_scenario_id is not None and certificate.scenario_id != expected_scenario_id:
            return False, f"SCENARIO_MISMATCH: Certificate scenario {certificate.scenario_id} != {expected_scenario_id}"

        # 3. State hash match check
        actual_hash = state.canonical_hash()
        if certificate.state_hash != actual_hash:
            return False, f"STATE_MISMATCH: Certificate state_hash {certificate.state_hash} != {actual_hash}"

        # 4. Model match & compatibility check
        if model.model_name not in SUPPORTED_DOMAIN_MODELS:
            return False, f"UNSUPPORTED_MODEL: {model.model_name}"
        if certificate.model_name != model.model_name:
            return False, f"MODEL_MISMATCH: Certificate model {certificate.model_name} != {model.model_name}"

        # 5. Invariant completeness check (exact set equality)
        required_inv_ids = {inv.invariant_id for inv in invariant_set.invariants}
        certified_inv_ids = set(certificate.certified_invariants)
        if required_inv_ids != certified_inv_ids:
            missing = required_inv_ids - certified_inv_ids
            extra = certified_inv_ids - required_inv_ids
            return False, f"INCOMPLETE_OR_EXTRA_INVARIANTS: missing={missing}, extra={extra}"

        # 6. Duplicate/inconsistent proof check & indexing by (invariant_id, flow_key)
        proofs_map: dict[tuple[str, str], FlowBoundProof] = {}
        for proof in certificate.flow_proofs:
            key = (proof.invariant_id, proof.flow_key)
            if key in proofs_map:
                return False, f"DUPLICATE_FLOW_PROOF: Duplicate proof for {key}"
            if not proof.is_safe:
                return False, f"UNSAFE_PROOF: Flow {proof.flow_key} ({proof.invariant_id}) marked is_safe=False"
            proofs_map[key] = proof

        # 7. Independent mathematical recalculation using TRUSTED invariant definitions
        future_domains = FutureVersionDomainBuilder.build_future_domains(state, model, pods)
        pods_map = {p.qualified_name: p for p in pods}
        invariant_flows = extract_invariant_flows(invariant_set, pods, namespaces)

        if len(proofs_map) != len(invariant_flows):
            return False, f"PROOF_COUNT_MISMATCH: Expected {len(invariant_flows)} flow proofs, got {len(proofs_map)}"

        use_joint = "JOINT" in certificate.algorithm or "HYBRID" in certificate.algorithm

        for inv, flow in invariant_flows:
            flow_key = f"{flow.source_qualified_name}->{flow.destination_qualified_name}:{flow.destination_port}"
            key = (inv.invariant_id, flow_key)
            if key not in proofs_map:
                return False, f"MISSING_FLOW_PROOF: Flow {flow_key} for invariant {inv.invariant_id} has no proof"

            proof = proofs_map[key]

            # Bind proof invariant_type strictly to trusted invariant's inv_type
            if proof.invariant_type != inv.inv_type:
                return False, f"INVARIANT_TYPE_MISMATCH: Proof declared '{proof.invariant_type}', trusted invariant is '{inv.inv_type}'"

            if inv.inv_type not in ("forbidden-connectivity", "required-connectivity"):
                return False, f"UNKNOWN_INVARIANT_TYPE: '{inv.inv_type}'"

            src_pod = pods_map[flow.source_qualified_name]
            dst_pod = pods_map[flow.destination_qualified_name]
            src_doms = list(future_domains.get(src_pod.qualified_name, {}).values())
            dst_doms = list(future_domains.get(dst_pod.qualified_name, {}).values())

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
                    f"CLAIMED_BOUND_MISMATCH: For flow {flow_key} ({inv.invariant_id}), certificate claimed "
                    f"(low={proof.lower_bound}, up={proof.upper_bound}) but recomputation yielded "
                    f"(low={recomputed_low}, up={recomputed_up})"
                )

            # Evaluate safety against trusted inv.inv_type
            if inv.inv_type == "forbidden-connectivity" and recomputed_up is not False:
                return False, f"INVALID_BOUND: forbidden-connectivity requires upper_bound=False, got {recomputed_up}"
            if inv.inv_type == "required-connectivity" and recomputed_low is not True:
                return False, f"INVALID_BOUND: required-connectivity requires lower_bound=True, got {recomputed_low}"

        return True, "CERTIFICATE_VALID"
