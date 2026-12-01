from __future__ import annotations
import pytest
from temporalguard.models import (
    Pod,
    Namespace,
    PolicyIdentity,
    PolicyVersion,
    LabelSelector,
    SecurityInvariant,
    SecurityInvariantSet,
    NetworkPolicyIngressRule,
    NetworkPolicyPeer,
    PolicyOperation,
    PolicyOperationType,
    VerificationStatus,
)
from temporalguard.transitions import ModelM1
from temporalguard.verification.envelope_pruning import EnvelopePruningVerifier
from temporalguard.verification.certificates import SafetyCertificate, FlowBoundProof
from temporalguard.verification.certificate_checker import CertificateChecker


def test_certificate_synthesis_and_validation():
    ns = Namespace.create("default")
    namespaces = {"default": ns}
    web = Pod.create("web", "default", {"app": "web"})
    db = Pod.create("db", "default", {"app": "db"})
    pods = [web, db]

    p1 = PolicyIdentity("default", "deny-all")
    v1 = PolicyVersion.create(p1, "v1", LabelSelector.create({"app": "db"}), ["Ingress"])
    initial_pols = [v1]

    inv = SecurityInvariant.create(
        "SEC-001",
        "forbidden-connectivity",
        source_pod_selector=LabelSelector.create({"app": "web"}),
        dest_pod_selector=LabelSelector.create({"app": "db"}),
        ports=[5432],
    )
    inv_set = SecurityInvariantSet.create("test", [inv])

    m1 = ModelM1(initial_pols, [], pods)
    verifier = EnvelopePruningVerifier(m1, inv_set, pods, namespaces, use_joint_bounds=True)
    res = verifier.verify()

    assert res.status == VerificationStatus.SAFE_WITHIN_MODEL
    assert len(verifier.certificates) >= 1
    cert = verifier.certificates[0]

    # Full zero-trust check via CertificateChecker (including model, pods, namespaces)
    s0 = m1.get_initial_state()
    valid, msg = CertificateChecker.check_certificate(cert, s0, inv_set, model=m1, pods=pods, namespaces=namespaces)
    assert valid is True
    assert msg == "CERTIFICATE_VALID"


def test_certificate_tamper_detection():
    # 1. Digest tamper
    p = FlowBoundProof("web->db:5432", "SEC-001", "forbidden-connectivity", False, False, True)
    cert = SafetyCertificate("hash123", "s01", "TG-ENV-JOINT", "M1_SEQUENTIAL", ("SEC-001",), (p,), "invalid_digest")
    assert cert.verify_integrity() is False

    # 2. Bound semantic tamper
    p_tampered = FlowBoundProof("web->db:5432", "SEC-001", "forbidden-connectivity", False, True, True)
    cert2 = SafetyCertificate.create("dummy_hash", "s01", "TG-ENV-JOINT", ["SEC-001"], [p_tampered], model_name="M1_SEQUENTIAL")
    assert cert2.verify_integrity() is True  # crypto digest valid
    ok_int, msg_int = CertificateChecker.check_integrity_only(cert2)
    assert ok_int is True and msg_int == "INTEGRITY_VALID_ONLY"

    ns = Namespace.create("default")
    web = Pod.create("web", "default", {"app": "web"})
    m1 = ModelM1([], [], [web])
    s0 = m1.get_initial_state()
    cert3 = SafetyCertificate.create(s0.canonical_hash(), "s01", "TG-ENV-JOINT", ["SEC-001"], [p_tampered], model_name="M1_SEQUENTIAL")
    inv = SecurityInvariant.create("SEC-001", "forbidden-connectivity")
    inv_set = SecurityInvariantSet.create("test", [inv])

    # Without trusted context -> rejected
    valid_no_ctx, reason_no_ctx = CertificateChecker.check_certificate(cert3, s0, inv_set)
    assert valid_no_ctx is False
    assert "INSUFFICIENT_CONTEXT" in reason_no_ctx

    # With full trusted context -> rejected due to proof count mismatch / invalid bound
    valid, reason = CertificateChecker.check_certificate(cert3, s0, inv_set, model=m1, pods=[web], namespaces={"default": ns})
    assert valid is False

    # 3. Forged certificate with recomputed valid hash but mathematically false bounds
    # Suppose an attacker presents a certificate claiming upper_bound=False on an unprotected workload:
    db = Pod.create("db", "default", {"app": "db"})
    pods = [web, db]
    namespaces = {"default": ns}
    m1_unprotected = ModelM1([], [], pods)  # no policies = default allow!
    s0_unprotected = m1_unprotected.get_initial_state()

    inv_forbidden = SecurityInvariant.create(
        "SEC-001", "forbidden-connectivity",
        source_pod_selector=LabelSelector.create({"app": "web"}),
        dest_pod_selector=LabelSelector.create({"app": "db"}),
        ports=[5432],
    )
    inv_set_forbidden = SecurityInvariantSet.create("test", [inv_forbidden])

    # Attacker crafts false proof: claims upper_bound=False and is_safe=True
    forged_proof = FlowBoundProof("default/web->default/db:5432", "SEC-001", "forbidden-connectivity", False, False, True)
    forged_cert = SafetyCertificate.create(
        state_hash=s0_unprotected.canonical_hash(),
        scenario_id="s01",
        algorithm="TG-ENV-JOINT",
        certified_invariants=["SEC-001"],
        flow_proofs=[forged_proof],
        model_name="M1_SEQUENTIAL",
    )
    # The cryptographic digest matches perfectly because it was recomputed with create()!
    assert forged_cert.verify_integrity() is True

    # BUT the zero-trust CertificateChecker recalculates ground truth from the future domains!
    valid, reason = CertificateChecker.check_certificate(
        forged_cert, s0_unprotected, inv_set_forbidden, model=m1_unprotected, pods=pods, namespaces=namespaces
    )
    assert valid is False
    assert "CLAIMED_BOUND_MISMATCH" in reason
