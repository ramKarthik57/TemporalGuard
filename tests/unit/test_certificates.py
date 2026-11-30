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

    # Check certificate via independent CertificateChecker
    s0 = m1.get_initial_state()
    valid, msg = CertificateChecker.check_certificate(cert, s0, inv_set)
    assert valid is True
    assert msg == "CERTIFICATE_VALID"


def test_certificate_tamper_detection():
    # 1. Digest tamper
    p = FlowBoundProof("web->db:5432", "SEC-001", "forbidden-connectivity", False, False, True)
    cert = SafetyCertificate("hash123", "s01", "TG-ENV-JOINT", ("SEC-001",), (p,), "invalid_digest")
    assert cert.verify_integrity() is False

    # 2. Bound tamper
    p_tampered = FlowBoundProof("web->db:5432", "SEC-001", "forbidden-connectivity", False, True, True)  # upper_bound=True is NOT safe for forbidden!
    cert2 = SafetyCertificate.create("dummy_hash", "s01", "TG-ENV-JOINT", ["SEC-001"], [p_tampered])
    assert cert2.verify_integrity() is True  # crypto digest valid

    # But checker detects invalid bound
    ns = Namespace.create("default")
    web = Pod.create("web", "default", {"app": "web"})
    m1 = ModelM1([], [], [web])
    s0 = m1.get_initial_state()
    # Mock matching state hash
    cert3 = SafetyCertificate.create(s0.canonical_hash(), "s01", "TG-ENV-JOINT", ["SEC-001"], [p_tampered])
    inv = SecurityInvariant.create("SEC-001", "forbidden-connectivity")
    inv_set = SecurityInvariantSet.create("test", [inv])

    valid, reason = CertificateChecker.check_certificate(cert3, s0, inv_set)
    assert valid is False
    assert "INVALID_BOUND" in reason
