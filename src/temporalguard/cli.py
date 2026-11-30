from __future__ import annotations
import sys
from pathlib import Path

# Ensure src is on python path when cli.py is invoked directly
src_dir = Path(__file__).resolve().parent.parent
if str(src_dir) not in sys.path:
    sys.path.insert(0, str(src_dir))

import argparse
import json

from temporalguard.parser import (
    ManifestLoader,
    FeatureDetector,
    SchemaValidator,
    PolicyNormalizer,
    UnsupportedFeatureError,
    ManifestValidationError,
)
from temporalguard.models import (
    PolicyOperation,
    PolicyOperationType,
    PolicyIdentity,
)
from temporalguard.transitions import ModelM0, ModelM1, ModelM2
from temporalguard.verification import (
    ExactVerifier,
    CounterexampleReplayer,
    EnvelopePruningVerifier,
    PartialOrderVerifier,
    HybridVerifier,
)
from temporalguard.reporting import JsonReportGenerator, GraphExporter


def _load_scenario_components(scenario_dir: Path):
    workloads_file = scenario_dir / "workloads.yaml"
    initial_file = scenario_dir / "initial.yaml"
    invariants_file = scenario_dir / "invariants.yaml"
    updates_file = scenario_dir / "updates.yaml"

    if not (workloads_file.exists() and initial_file.exists() and invariants_file.exists()):
        raise FileNotFoundError(f"Scenario directory {scenario_dir} missing required YAML files")

    namespaces, pods = ManifestLoader.load_workload_inventory(workloads_file)
    namespaces_map = {n.name: n for n in namespaces}
    initial_pols = ManifestLoader.load_manifest_file(initial_file)
    inv_set = ManifestLoader.load_invariant_set(invariants_file)

    operations: list[PolicyOperation] = []
    if updates_file.exists():
        import yaml
        with open(updates_file, "r", encoding="utf-8") as f:
            raw_updates = yaml.safe_load(f).get("operations", [])
        for raw_op in raw_updates:
            op_id = int(raw_op["id"])
            op_type = PolicyOperationType(raw_op["type"].upper())
            pol_id = PolicyIdentity(raw_op.get("namespace", "default"), raw_op["name"])
            target_ver = None
            if "spec" in raw_op:
                doc = {"metadata": {"name": pol_id.name, "namespace": pol_id.namespace}, "spec": raw_op["spec"]}
                target_ver = PolicyNormalizer.normalize_policy(doc, default_namespace=pol_id.namespace, version_id=f"op_{op_id}")
            deps = tuple(int(d) for d in raw_op.get("depends_on", ()))
            operations.append(PolicyOperation(op_id, op_type, pol_id, target_ver, depends_on=deps))

    return namespaces_map, pods, initial_pols, operations, inv_set


def cmd_validate(args: argparse.Namespace) -> int:
    """Validates a Kubernetes NetworkPolicy manifest file."""
    path = Path(args.manifest)
    if not path.exists():
        print(f"Error: file not found: {path}", file=sys.stderr)
        return 1
    try:
        policies = ManifestLoader.load_manifest_file(path)
        print(f"SUCCESS: Manifest valid. Loaded {len(policies)} PolicyVersion resource(s).")
        for pol in policies:
            print(f"  - {pol.identity.qualified_name} (version={pol.version_id}, gen={pol.generation}, types={pol.policy_types})")
        return 0
    except (UnsupportedFeatureError, ManifestValidationError, ValueError) as e:
        print(f"VALIDATION FAILED: {type(e).__name__}: {e}", file=sys.stderr)
        return 2


def cmd_normalize(args: argparse.Namespace) -> int:
    """Normalizes and prints canonical representation of a manifest."""
    path = Path(args.manifest)
    try:
        policies = ManifestLoader.load_manifest_file(path)
        for pol in policies:
            print(f"--- Policy: {pol.identity.qualified_name} ---")
            print(f"Types: {list(pol.policy_types)}")
            print(f"PodSelector: matchLabels={dict(pol.pod_selector.match_labels)}")
            print(f"Ingress Rules: {len(pol.ingress_rules)}")
            print(f"Egress Rules:  {len(pol.egress_rules)}")
        return 0
    except Exception as e:
        print(f"Error: {e}", file=sys.stderr)
        return 1


def cmd_verify(args: argparse.Namespace) -> int:
    """Verifies a scenario using the requested operational model and verifier."""
    scenario_dir = Path(args.scenario)
    if not scenario_dir.is_dir():
        print(f"Error: Scenario directory not found: {scenario_dir}", file=sys.stderr)
        return 1

    try:
        namespaces_map, pods, initial_pols, operations, inv_set = _load_scenario_components(scenario_dir)

        model_name = args.model.lower()
        if model_name == "m0":
            target_file = scenario_dir / "target.yaml"
            target_pols = ManifestLoader.load_manifest_file(target_file) if target_file.exists() else initial_pols
            model = ModelM0(initial_policies=initial_pols, target_policies=target_pols, pods=pods)
        elif model_name == "m1":
            model = ModelM1(initial_policies=initial_pols, operations=operations, pods=pods)
        elif model_name == "m2":
            model = ModelM2(initial_policies=initial_pols, operations=operations, pods=pods)
        else:
            print(f"Error: Unknown model '{args.model}'. Choose m0, m1, or m2.", file=sys.stderr)
            return 1

        algo = getattr(args, "algorithm", "exact").lower()
        if algo == "exact":
            verifier = ExactVerifier(
                transition_model=model,
                invariant_set=inv_set,
                pods=pods,
                namespaces=namespaces_map,
                scenario_id=scenario_dir.name,
                timeout_seconds=float(args.timeout),
            )
        elif algo == "env-basic":
            verifier = EnvelopePruningVerifier(
                transition_model=model,
                invariant_set=inv_set,
                pods=pods,
                namespaces=namespaces_map,
                scenario_id=scenario_dir.name,
                use_joint_bounds=False,
                timeout_seconds=float(args.timeout),
            )
        elif algo == "env-joint":
            verifier = EnvelopePruningVerifier(
                transition_model=model,
                invariant_set=inv_set,
                pods=pods,
                namespaces=namespaces_map,
                scenario_id=scenario_dir.name,
                use_joint_bounds=True,
                timeout_seconds=float(args.timeout),
            )
        elif algo == "por":
            verifier = PartialOrderVerifier(
                transition_model=model,
                invariant_set=inv_set,
                pods=pods,
                namespaces=namespaces_map,
                scenario_id=scenario_dir.name,
                use_invariant_visibility=False,
                timeout_seconds=float(args.timeout),
            )
        elif algo == "ipor":
            verifier = PartialOrderVerifier(
                transition_model=model,
                invariant_set=inv_set,
                pods=pods,
                namespaces=namespaces_map,
                scenario_id=scenario_dir.name,
                use_invariant_visibility=True,
                timeout_seconds=float(args.timeout),
            )
        elif algo == "hybrid":
            verifier = HybridVerifier(
                transition_model=model,
                invariant_set=inv_set,
                pods=pods,
                namespaces=namespaces_map,
                scenario_id=scenario_dir.name,
                timeout_seconds=float(args.timeout),
            )
        else:
            print(f"Error: Unknown algorithm '{algo}'", file=sys.stderr)
            return 1

        result = verifier.verify()

        if args.output:
            JsonReportGenerator.save_report(result, args.output)
            print(f"Report saved to: {args.output}")

        print(f"VERDICT: {result.status.value}")
        print(f"Model: {result.model_name} | States Discovered: {result.metrics.states_discovered} | Expanded: {result.metrics.states_expanded} | Time: {round(result.metrics.runtime_ns/1e6, 2)} ms")
        if result.is_unsafe and result.counterexample:
            print(f"Counterexample Trace ({len(result.counterexample.steps)} steps) demonstrating violation of {result.counterexample.invariant_id}")
            for step in result.counterexample.steps:
                print(f"  Step {step.step_index}: {repr(step.action)}")

        return 0 if result.is_safe else (3 if result.is_unsafe else 4)

    except Exception as e:
        print(f"Verification error: {type(e).__name__}: {e}", file=sys.stderr)
        return 1


def cmd_replay(args: argparse.Namespace) -> int:
    """Replays a counterexample trace from a verification report."""
    report_path = Path(args.report)
    scenario_dir = Path(args.scenario)

    if not report_path.exists():
        print(f"Error: Report file not found: {report_path}", file=sys.stderr)
        return 1
    if not scenario_dir.is_dir():
        print(f"Error: Scenario directory not found: {scenario_dir}", file=sys.stderr)
        return 1

    try:
        with open(report_path, "r", encoding="utf-8") as f:
            data = json.load(f)

        if data.get("status") != "UNSAFE_WITHIN_MODEL":
            print(f"Cannot replay: Report status is {data.get('status')}, not UNSAFE_WITHIN_MODEL.", file=sys.stderr)
            return 1

        ce_data = data.get("counterexample")
        if not ce_data:
            print("Cannot replay: No counterexample trace found in report.", file=sys.stderr)
            return 1

        namespaces_map, pods, initial_pols, operations, inv_set = _load_scenario_components(scenario_dir)

        model_name = data.get("model", "M1_SEQUENTIAL")
        if "M0" in model_name:
            target_file = scenario_dir / "target.yaml"
            target_pols = ManifestLoader.load_manifest_file(target_file) if target_file.exists() else initial_pols
            model = ModelM0(initial_pols, target_pols, pods)
        elif "M1" in model_name:
            model = ModelM1(initial_pols, operations, pods)
        elif "M2" in model_name:
            model = ModelM2(initial_pols, operations, pods)
        else:
            print(f"Error: Unknown model {model_name} in report", file=sys.stderr)
            return 1

        # Re-verify through TG-EXACT to obtain re-executable trace object
        verifier = ExactVerifier(model, inv_set, pods, namespaces_map, scenario_id=scenario_dir.name)
        re_result = verifier.verify()
        if not re_result.is_unsafe or not re_result.counterexample:
            print("Replay Validation FAILED: Verifier could not reproduce the unsafe state.", file=sys.stderr)
            return 1

        valid, msg = CounterexampleReplayer.replay_trace(re_result.counterexample, model, pods, namespaces_map, inv_set)
        if valid:
            print(f"SUCCESS: Counterexample replayed successfully on {model_name}.")
            print(f"Diagnostic: {msg}")
            return 0
        else:
            print(f"REPLAY FAILED: {msg}", file=sys.stderr)
            return 2

    except Exception as e:
        print(f"Replay error: {type(e).__name__}: {e}", file=sys.stderr)
        return 1


def main() -> None:
    parser = argparse.ArgumentParser(prog="temporalguard", description="TemporalGuard: Transient NetworkPolicy Verifier")
    subparsers = parser.add_subparsers(dest="command", required=True)

    # validate
    val_p = subparsers.add_parser("validate", help="Validate a Kubernetes NetworkPolicy YAML manifest")
    val_p.add_argument("manifest", help="Path to YAML file")

    # normalize
    norm_p = subparsers.add_parser("normalize", help="Normalize and print canonical policy structure")
    norm_p.add_argument("manifest", help="Path to YAML file")

    # verify
    ver_p = subparsers.add_parser("verify", help="Verify a scenario against security invariants")
    ver_p.add_argument("--scenario", required=True, help="Path to scenario directory")
    ver_p.add_argument("--model", default="m1", choices=["m0", "m1", "m2"], help="Operational model (m0, m1, m2)")
    ver_p.add_argument("--algorithm", default="exact", choices=["exact", "env-basic", "env-joint", "por", "ipor", "hybrid"], help="Verification algorithm")
    ver_p.add_argument("--timeout", default="60.0", help="Verification timeout in seconds")
    ver_p.add_argument("--output", help="Path to save JSON verification report")

    # replay
    rep_p = subparsers.add_parser("replay", help="Replay a previously exported counterexample report")
    rep_p.add_argument("--scenario", required=True, help="Path to scenario directory")
    rep_p.add_argument("--report", required=True, help="Path to verification JSON report")

    args = parser.parse_args()
    if args.command == "validate":
        sys.exit(cmd_validate(args))
    elif args.command == "normalize":
        sys.exit(cmd_normalize(args))
    elif args.command == "verify":
        sys.exit(cmd_verify(args))
    elif args.command == "replay":
        sys.exit(cmd_replay(args))


if __name__ == "__main__":
    main()
