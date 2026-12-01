from __future__ import annotations
import pytest
from temporalguard.models import (
    Namespace,
    Pod,
    PolicyIdentity,
    PolicyVersion,
    LabelSelector,
    NetworkPolicyIngressRule,
    NetworkPolicyPeer,
    NetworkPolicyPort,
    PolicyOperation,
    PolicyOperationType,
    SecurityInvariant,
    SecurityInvariantSet,
    VerificationStatus,
)
from temporalguard.transitions import ModelM0, ModelM2
from temporalguard.transitions.base import TransitionModel
from temporalguard.verification import (
    ExactVerifier,
    EnvelopePruningVerifier,
    PartialOrderVerifier,
    HybridVerifier,
)
from temporalguard.verification.certificates import SafetyCertificate, FlowBoundProof
from temporalguard.verification.certificate_checker import CertificateChecker
from temporalguard.verification.version_domains import FutureVersionDomainBuilder
from temporalguard.planning import BarrierOptimizer, PlanningStatus
from temporalguard.planning.batch_verifier import BatchVerifier
from temporalguard.planning.boundary_graph import EdgeValidity
from temporalguard.planning.plan_cache import PlanVerificationCache
from experiments.runners.heldout_generator import make_instance_by_class


def _base_setup():
    ns = {"default": Namespace.create("default")}
    web = Pod.create("web", "default", {"app": "web"})
    api = Pod.create("api", "default", {"app": "api"})
    pods = [web, api]
    inv = SecurityInvariant.create(
        "SEC-1", "forbidden-connectivity",
        source_pod_selector=LabelSelector.create({"app": "web"}),
        dest_pod_selector=LabelSelector.create({"app": "api"}),
        ports=(80,),
    )
    inv_set = SecurityInvariantSet.create("invs", [inv])
    return ns, pods, inv, inv_set


def test_p0_1_m0_envelope_soundness_all_combinations():
    ns, pods, _, inv_set = _base_setup()
    p1 = PolicyIdentity("default", "deny-api")
    v_deny = PolicyVersion.create(p1, "v1", LabelSelector.create({"app": "api"}), ["Ingress"], ingress_rules=())
    allow_rule = NetworkPolicyIngressRule.create(
        from_peers=[NetworkPolicyPeer.create(pod_selector=LabelSelector.create({"app": "web"}))],
        ports=[NetworkPolicyPort.create("TCP", 80)],
    )
    v_allow = PolicyVersion.create(p1, "v2", LabelSelector.create({"app": "api"}), ["Ingress"], ingress_rules=[allow_rule])

    cases = [
        # (init, target, expected_status)
        ([v_deny], [], VerificationStatus.UNSAFE_WITHIN_MODEL),      # Safe initial, unsafe target (deletion)
        ([], [v_deny], VerificationStatus.UNSAFE_WITHIN_MODEL),      # Unsafe initial, safe target (creation)
        ([v_deny], [v_allow], VerificationStatus.UNSAFE_WITHIN_MODEL), # Safe initial, unsafe target (replace)
        ([v_deny], [v_deny], VerificationStatus.SAFE_WITHIN_MODEL),  # Safe initial & target
    ]

    for init_p, tgt_p, exp in cases:
        m0 = ModelM0(init_p, tgt_p, pods)
        for v in (
            ExactVerifier(m0, inv_set, pods, ns),
            EnvelopePruningVerifier(m0, inv_set, pods, ns, use_joint_bounds=False),
            EnvelopePruningVerifier(m0, inv_set, pods, ns, use_joint_bounds=True),
            PartialOrderVerifier(m0, inv_set, pods, ns, use_invariant_visibility=False),
            PartialOrderVerifier(m0, inv_set, pods, ns, use_invariant_visibility=True),
            HybridVerifier(m0, inv_set, pods, ns),
        ):
            res = v.verify()
            assert res.status == exp, f"{v._algorithm} failed M0 case: expected {exp}, got {res.status}"


def test_p0_1_unsupported_model_rejected():
    class DummyUnsupportedModel(TransitionModel):
        @property
        def model_name(self): return "UNKNOWN_MODEL_X"
        def get_initial_state(self): raise NotImplementedError
        def get_enabled_actions(self, s): return []
        def generate_successors(self, s, a): return []
        def is_goal(self, s): return True
        def get_effective_policies(self, s, ep): return ()

    ns, pods, _, _ = _base_setup()
    m2 = ModelM2([], [], pods)
    s0 = m2.get_initial_state()
    with pytest.raises(ValueError, match="Unsupported model"):
        FutureVersionDomainBuilder.build_future_domains(s0, DummyUnsupportedModel(), pods)


def test_p0_2_generated_certificates_have_actual_model_and_validate():
    # Class H precision instance under M2
    inst = make_instance_by_class("H_JOINT_ICEP_PRECISION", 0, 2027, num_ops=2, num_pods=3)
    m2 = ModelM2(inst.initial_policies, inst.operations, inst.pods)
    s0 = m2.get_initial_state()

    for alg_cls, kwargs in [
        (EnvelopePruningVerifier, {"use_joint_bounds": False}),
        (EnvelopePruningVerifier, {"use_joint_bounds": True}),
        (HybridVerifier, {}),
    ]:
        v = alg_cls(m2, inst.invariant_set, inst.pods, inst.namespaces, scenario_id=inst.scenario_id, **kwargs)
        res = v.verify()
        assert res.status == VerificationStatus.SAFE_WITHIN_MODEL
        assert len(v.certificates) >= 1
        for cert in v.certificates:
            assert cert.model_name == "M2_ASYNCHRONOUS"
        # First certificate is s0 if Joint/Hybrid, or leaf cert; validate cert[0] on s0 when s0 was certified
        if kwargs.get("use_joint_bounds", True):
            ok, msg = CertificateChecker.check_certificate(
                v.certificates[0], s0, inst.invariant_set,
                model=m2, pods=inst.pods, namespaces=inst.namespaces,
                expected_scenario_id=inst.scenario_id,
            )
            assert ok is True, msg
            assert msg == "CERTIFICATE_VALID"


def test_p0_3_certificate_checker_case_a_and_case_b_bypass_fixes():
    ns, pods, inv, inv_set = _base_setup()
    m2 = ModelM2([], [], pods)
    s0 = m2.get_initial_state()
    flow_key = "default/web->default/api:80"

    # Case A: Invariant-type substitution with recomputed SHA256 digest
    spoofed_proof = FlowBoundProof(
        flow_key=flow_key,
        invariant_id="SEC-1",
        invariant_type="required-connectivity",  # substituted!
        lower_bound=True,
        upper_bound=True,
        is_safe=True,
    )
    cert_a = SafetyCertificate.create(
        state_hash=s0.canonical_hash(),
        scenario_id="s-case-a",
        algorithm="TG-ENV-JOINT",
        certified_invariants=["SEC-1"],
        flow_proofs=[spoofed_proof],
        model_name="M2_ASYNCHRONOUS",
    )
    ok_a, reason_a = CertificateChecker.check_certificate(cert_a, s0, inv_set, model=m2, pods=pods, namespaces=ns)
    assert ok_a is False
    assert "INVARIANT_TYPE_MISMATCH" in reason_a

    # Case B: Empty flow_proofs + missing context
    cert_b = SafetyCertificate.create(
        state_hash=s0.canonical_hash(),
        scenario_id="s-case-b",
        algorithm="TG-ENV-JOINT",
        certified_invariants=["SEC-1"],
        flow_proofs=[],
        model_name="M2_ASYNCHRONOUS",
    )
    ok_b1, reason_b1 = CertificateChecker.check_certificate(cert_b, s0, inv_set)
    assert ok_b1 is False
    assert "INSUFFICIENT_CONTEXT" in reason_b1

    ok_b2, reason_b2 = CertificateChecker.check_certificate(cert_b, s0, inv_set, model=m2, pods=pods, namespaces=ns)
    assert ok_b2 is False
    assert "PROOF_COUNT_MISMATCH" in reason_b2

    # Scenario mismatch
    ok_sc, reason_sc = CertificateChecker.check_certificate(
        cert_a, s0, inv_set, model=m2, pods=pods, namespaces=ns, expected_scenario_id="other-scenario"
    )
    assert ok_sc is False
    assert "SCENARIO_MISMATCH" in reason_sc


def test_p0_4_empty_plan_validation():
    ns, pods, _, inv_set = _base_setup()

    # 1. Unsafe empty deployment (no policies blocking forbidden flow)
    opt_unsafe = BarrierOptimizer([], [], pods, ns, inv_set, scenario_id="empty-unsafe")
    res_unsafe = opt_unsafe.plan()
    assert res_unsafe.status == PlanningStatus.PLAN_VALIDATION_FAILED
    assert res_unsafe.plan is None

    # 2. Safe empty deployment (deny policy already present)
    p1 = PolicyIdentity("default", "deny")
    v1 = PolicyVersion.create(p1, "v1", LabelSelector.create({"app": "api"}), ["Ingress"], ingress_rules=())
    opt_safe = BarrierOptimizer([v1], [], pods, ns, inv_set, scenario_id="empty-safe")
    res_safe = opt_safe.plan()
    assert res_safe.status == PlanningStatus.ROBUST_SAFE_PLAN_FOUND
    assert res_safe.internal_barrier_count == 0
    assert res_safe.validation_result is not None and res_safe.validation_result.is_valid is True

    # 3. Incomplete empty-plan validation (timeout)
    opt_to = BarrierOptimizer([v1], [], pods, ns, inv_set, scenario_id="empty-to")
    opt_to.validator.timeout_seconds = 1e-9
    res_to = opt_to.plan()
    assert res_to.status == PlanningStatus.PLAN_SEARCH_INCOMPLETE


def test_p1_1_and_p1_2_batch_completion_and_cache_isolation():
    ns, pods, _, inv_set = _base_setup()
    p1 = PolicyIdentity("default", "p1")
    v_deny = PolicyVersion.create(p1, "v1", LabelSelector.create({"app": "api"}), ["Ingress"], ingress_rules=())
    v_allow = PolicyVersion.create(p1, "v1", LabelSelector.create({"app": "other"}), ["Ingress"], ingress_rules=())

    cache = PlanVerificationCache()
    bv = BatchVerifier(pods, ns, inv_set, cache=cache, use_icep=True)

    # Semantically distinct initial policies sharing identical identity/version_id ("default/p1@v1")
    op_del = PolicyOperation(1, PolicyOperationType.DELETE, p1, None)
    val1, _ = bv.verify_batch([v_deny], [op_del])
    val2, _ = bv.verify_batch([v_allow], [op_del])
    # Both may be INVALID here, but cache misses must be 2 (no key collision!)
    assert cache.misses == 2

    # Invalid lifecycle (CREATE already-existing policy) -> INVALID deadlock/lifecycle
    op_dup_create = PolicyOperation(2, PolicyOperationType.CREATE, p1, v_deny)
    val_deadlock, reason_dl = bv.verify_batch([v_deny], [op_dup_create])
    assert val_deadlock == EdgeValidity.INVALID
    assert "BATCH_DEADLOCK" in reason_dl


def test_p1_3_corrected_class_m_required_interruption():
    inst = make_instance_by_class("M_REQUIRED_INTERRUPTION", 0, 2027, num_ops=2, num_pods=3)
    m2 = ModelM2(inst.initial_policies, inst.operations, inst.pods)
    res = ExactVerifier(m2, inst.invariant_set, inst.pods, inst.namespaces).verify()
    assert res.status == VerificationStatus.UNSAFE_WITHIN_MODEL
