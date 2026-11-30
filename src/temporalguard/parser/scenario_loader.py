from __future__ import annotations
from pathlib import Path
from typing import Sequence, Mapping
import yaml

from temporalguard.parser import ManifestLoader, PolicyNormalizer
from temporalguard.models import (
    Pod,
    Namespace,
    PolicyVersion,
    PolicyOperation,
    PolicyOperationType,
    PolicyIdentity,
    SecurityInvariantSet,
)


def load_scenario(scenario_path: str | Path) -> tuple[
    list[PolicyVersion],
    list[PolicyOperation],
    list[Pod],
    dict[str, Namespace],
    SecurityInvariantSet,
]:
    s_dir = Path(scenario_path)
    namespaces, pods = ManifestLoader.load_workload_inventory(s_dir / "workloads.yaml")
    ns_map = {n.name: n for n in namespaces}
    initial_pols = ManifestLoader.load_manifest_file(s_dir / "initial.yaml")
    inv_set = ManifestLoader.load_invariant_set(s_dir / "invariants.yaml")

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

    return initial_pols, operations, pods, ns_map, inv_set
