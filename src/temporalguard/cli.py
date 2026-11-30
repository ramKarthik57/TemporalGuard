from __future__ import annotations
import sys
from pathlib import Path

# Ensure src is on python path when cli.py is invoked directly
src_dir = Path(__file__).resolve().parent.parent
if str(src_dir) not in sys.path:
    sys.path.insert(0, str(src_dir))

import argparse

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
from temporalguard.verification import ExactVerifier, CounterexampleReplayer
from temporalguard.reporting import JsonReportGenerator, GraphExporter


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

    workloads_file = scenario_dir / "workloads.yaml"
    initial_file = scenario_dir / "initial.yaml"
    invariants_file = scenario_dir / "invariants.yaml"
    updates_file = scenario_dir / "updates.yaml"

    if not (workloads_file.exists() and initial_file.exists() and invariants_file.exists()):
        print("Error: Scenario must contain workloads.yaml, initial.yaml, and invariants.yaml", file=sys.stderr)
        return 1

    try:
        namespaces, pods = ManifestLoader.load_workload_inventory(workloads_file)
        namespaces_map = {n.name: n for n in namespaces}
        initial_pols = ManifestLoader.load_manifest_file(initial_file)
        inv_set = ManifestLoader.load_invariant_set(invariants_file)

        # Load operations if updates.yaml exists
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
                operations.append(PolicyOperation(op_id, op_type, pol_id, target_ver))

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

        verifier = ExactVerifier(
            transition_model=model,
            invariant_set=inv_set,
            pods=pods,
            namespaces=namespaces_map,
            scenario_id=scenario_dir.name,
            timeout_seconds=float(args.timeout),
        )

        result = verifier.verify()
        report_json = JsonReportGenerator.to_json(result)

        if args.output:
            JsonReportGenerator.save_report(result, args.output)
            print(f"Report saved to: {args.output}")

        print(f"VERDICT: {result.status.value}")
        print(f"Model: {result.model_name} | Unique States: {result.metrics.unique_states} | Time: {round(result.metrics.runtime_ns/1e6, 2)} ms")
        if result.is_unsafe and result.counterexample:
            print(f"Counterexample Trace ({len(result.counterexample.steps)} steps) demonstrating violation of {result.counterexample.invariant_id}")
            for step in result.counterexample.steps:
                print(f"  Step {step.step_index}: {repr(step.action)}")

        return 0 if result.is_safe else (3 if result.is_unsafe else 4)

    except Exception as e:
        print(f"Verification error: {type(e).__name__}: {e}", file=sys.stderr)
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
    ver_p.add_argument("--timeout", default="60.0", help="Verification timeout in seconds")
    ver_p.add_argument("--output", help="Path to save JSON verification report")

    args = parser.parse_args()
    if args.command == "validate":
        sys.exit(cmd_validate(args))
    elif args.command == "normalize":
        sys.exit(cmd_normalize(args))
    elif args.command == "verify":
        sys.exit(cmd_verify(args))


if __name__ == "__main__":
    main()
