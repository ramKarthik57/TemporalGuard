from __future__ import annotations
from pathlib import Path
import pytest
from temporalguard.parser import ManifestLoader, PolicyNormalizer
from temporalguard.models import PolicyOperation, PolicyOperationType, PolicyIdentity, VerificationStatus
from temporalguard.transitions import ModelM1, ModelM2
from temporalguard.verification import ExactVerifier, CounterexampleReplayer


def test_scenario_s31_asynchronous_rollout_anomaly():
    """
    Mandatory Asynchronous Demonstration Scenario S31.
    Demonstrates that a rollout sequence (CREATE B then DELETE A) that is
    provably SAFE under sequential atomic Model M1 exhibits a transient
    security violation under asynchronous endpoint Model M2.
    """
    s_dir = Path("scenarios/s31")
    namespaces, pods = ManifestLoader.load_workload_inventory(s_dir / "workloads.yaml")
    ns_map = {n.name: n for n in namespaces}
    initial_pols = ManifestLoader.load_manifest_file(s_dir / "initial.yaml")
    inv_set = ManifestLoader.load_invariant_set(s_dir / "invariants.yaml")

    import yaml
    with open(s_dir / "updates.yaml", "r", encoding="utf-8") as f:
        raw_ops = yaml.safe_load(f)["operations"]

    operations: list[PolicyOperation] = []
    for ro in raw_ops:
        op_id = int(ro["id"])
        op_type = PolicyOperationType(ro["type"])
        pol_id = PolicyIdentity(ro["namespace"], ro["name"])
        target_ver = None
        if "spec" in ro:
            doc = {"metadata": {"name": pol_id.name, "namespace": pol_id.namespace}, "spec": ro["spec"]}
            target_ver = PolicyNormalizer.normalize_policy(doc, default_namespace=pol_id.namespace, version_id=f"v_{op_id}")
        deps = tuple(int(d) for d in ro.get("depends_on", ()))
        operations.append(PolicyOperation(op_id, op_type, pol_id, target_ver, depends_on=deps))

    # 1. Verify under Model M1 -> Must be SAFE_WITHIN_MODEL
    m1 = ModelM1(initial_pols, operations, pods)
    verifier_m1 = ExactVerifier(m1, inv_set, pods, ns_map, scenario_id="s31")
    res_m1 = verifier_m1.verify()

    assert res_m1.status == VerificationStatus.SAFE_WITHIN_MODEL
    assert res_m1.is_safe is True
    assert res_m1.counterexample is None

    # 2. Verify under Model M2 -> Must be UNSAFE_WITHIN_MODEL
    m2 = ModelM2(initial_pols, operations, pods)
    verifier_m2 = ExactVerifier(m2, inv_set, pods, ns_map, scenario_id="s31")
    res_m2 = verifier_m2.verify()

    assert res_m2.status == VerificationStatus.UNSAFE_WITHIN_MODEL
    assert res_m2.is_unsafe is True
    assert res_m2.counterexample is not None

    # 3. Validate counterexample replay under M2
    replayer_m2 = ModelM2(initial_pols, operations, pods)
    valid, msg = CounterexampleReplayer.replay_trace(res_m2.counterexample, replayer_m2, pods, ns_map, inv_set)
    assert valid is True, f"Replay failed: {msg}"
