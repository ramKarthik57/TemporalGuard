from __future__ import annotations
import json
import pytest
from pathlib import Path
from temporalguard.parser import ManifestLoader, PolicyNormalizer
from temporalguard.models import PolicyOperation, PolicyOperationType, PolicyIdentity
from temporalguard.transitions import ModelM1
from temporalguard.verification import ExactVerifier, CounterexampleReplayer


def test_scenario_s01_transient_violation():
    s_dir = Path("scenarios/s01")
    namespaces, pods = ManifestLoader.load_workload_inventory(s_dir / "workloads.yaml")
    namespaces_map = {n.name: n for n in namespaces}
    initial_pols = ManifestLoader.load_manifest_file(s_dir / "initial.yaml")
    inv_set = ManifestLoader.load_invariant_set(s_dir / "invariants.yaml")

    import yaml
    with open(s_dir / "updates.yaml", "r", encoding="utf-8") as f:
        raw_ops = yaml.safe_load(f)["operations"]

    operations = []
    for ro in raw_ops:
        op_id = int(ro["id"])
        op_type = PolicyOperationType(ro["type"])
        pol_id = PolicyIdentity(ro["namespace"], ro["name"])
        target_ver = None
        if "spec" in ro:
            doc = {"metadata": {"name": pol_id.name, "namespace": pol_id.namespace}, "spec": ro["spec"]}
            target_ver = PolicyNormalizer.normalize_policy(doc, default_namespace=pol_id.namespace, version_id=f"v_{op_id}")
        operations.append(PolicyOperation(op_id, op_type, pol_id, target_ver))

    m1 = ModelM1(initial_pols, operations, pods)
    verifier = ExactVerifier(m1, inv_set, pods, namespaces_map, scenario_id="s01")
    res = verifier.verify()

    assert res.is_unsafe is True
    assert res.counterexample is not None
    # Verify counterexample replay
    ok, msg = CounterexampleReplayer.replay_trace(res.counterexample, m1, pods, namespaces_map, inv_set)
    assert ok is True, msg


def test_scenario_s02_availability_violation():
    s_dir = Path("scenarios/s02")
    namespaces, pods = ManifestLoader.load_workload_inventory(s_dir / "workloads.yaml")
    namespaces_map = {n.name: n for n in namespaces}
    initial_pols = ManifestLoader.load_manifest_file(s_dir / "initial.yaml")
    inv_set = ManifestLoader.load_invariant_set(s_dir / "invariants.yaml")

    import yaml
    with open(s_dir / "updates.yaml", "r", encoding="utf-8") as f:
        raw_ops = yaml.safe_load(f)["operations"]

    operations = []
    for ro in raw_ops:
        op_id = int(ro["id"])
        op_type = PolicyOperationType(ro["type"])
        pol_id = PolicyIdentity(ro["namespace"], ro["name"])
        target_ver = None
        if "spec" in ro:
            doc = {"metadata": {"name": pol_id.name, "namespace": pol_id.namespace}, "spec": ro["spec"]}
            target_ver = PolicyNormalizer.normalize_policy(doc, default_namespace=pol_id.namespace, version_id=f"v_{op_id}")
        operations.append(PolicyOperation(op_id, op_type, pol_id, target_ver))

    m1 = ModelM1(initial_pols, operations, pods)
    verifier = ExactVerifier(m1, inv_set, pods, namespaces_map, scenario_id="s02")
    res = verifier.verify()

    assert res.is_unsafe is True
    assert res.counterexample is not None
    ok, msg = CounterexampleReplayer.replay_trace(res.counterexample, m1, pods, namespaces_map, inv_set)
    assert ok is True, msg
