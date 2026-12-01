import json
import time
import numpy as np
from pathlib import Path
from experiments.runners.heldout_generator import make_instance_by_class
from temporalguard.transitions import ModelM2
from temporalguard.verification import EnvelopePruningVerifier
from temporalguard.verification.certificate_checker import CertificateChecker


def main():
    rows = []
    for idx in range(20):
        inst = make_instance_by_class("H_JOINT_ICEP_PRECISION", idx, 3027, num_ops=3, num_pods=3)
        m2 = ModelM2(inst.initial_policies, inst.operations, inst.pods)
        s0 = m2.get_initial_state()

        # 1. Basic ICEP (search + certificate creation only; 324 leaf certs not individually re-checked)
        t0 = time.perf_counter_ns()
        v_basic = EnvelopePruningVerifier(m2, inst.invariant_set, inst.pods, inst.namespaces, scenario_id=inst.scenario_id, use_joint_bounds=False)
        r_basic = v_basic.verify()
        t_basic_search = time.perf_counter_ns() - t0

        # 2. Joint ICEP (search + certificate creation, then separate zero-trust CertificateChecker validation on s0)
        t0 = time.perf_counter_ns()
        v_joint = EnvelopePruningVerifier(m2, inst.invariant_set, inst.pods, inst.namespaces, scenario_id=inst.scenario_id, use_joint_bounds=True)
        r_joint = v_joint.verify()
        t_joint_search = time.perf_counter_ns() - t0

        t1 = time.perf_counter_ns()
        all_ok = True
        for c in v_joint.certificates:
            ok, msg = CertificateChecker.check_certificate(
                c, s0, inst.invariant_set, model=m2, pods=inst.pods, namespaces=inst.namespaces,
                expected_scenario_id=inst.scenario_id,
            )
            if not ok:
                all_ok = False
                raise AssertionError(f"Certificate validation failed: {msg}")
        t_joint_val = time.perf_counter_ns() - t1

        rows.append({
            "scenario_id": inst.scenario_id,
            "basic_states": r_basic.metrics.states_discovered,
            "basic_certs_generated": len(v_basic.certificates),
            "basic_search_only_ms": t_basic_search / 1e6,
            "joint_states": r_joint.metrics.states_discovered,
            "joint_certs_generated": len(v_joint.certificates),
            "joint_search_only_ms": t_joint_search / 1e6,
            "joint_cert_validation_ms": t_joint_val / 1e6,
            "joint_end_to_end_ms": (t_joint_search + t_joint_val) / 1e6,
            "joint_certs_all_valid": all_ok,
        })

    summary = {
        "note": "Search+cert-creation timings are compared apples-to-apples (basic_search_only_ms vs joint_search_only_ms). Joint certificate validation time (joint_cert_validation_ms) is reported separately.",
        "instances": len(rows),
        "basic_median_states": float(np.median([r["basic_states"] for r in rows])),
        "basic_median_certs_generated": float(np.median([r["basic_certs_generated"] for r in rows])),
        "basic_median_search_only_ms": round(float(np.median([r["basic_search_only_ms"] for r in rows])), 3),
        "joint_median_states": float(np.median([r["joint_states"] for r in rows])),
        "joint_median_certs_generated": float(np.median([r["joint_certs_generated"] for r in rows])),
        "joint_median_search_only_ms": round(float(np.median([r["joint_search_only_ms"] for r in rows])), 3),
        "joint_median_cert_validation_ms": round(float(np.median([r["joint_cert_validation_ms"] for r in rows])), 3),
        "joint_median_end_to_end_ms": round(float(np.median([r["joint_end_to_end_ms"] for r in rows])), 3),
        "all_joint_certs_valid": all(r["joint_certs_all_valid"] for r in rows),
    }
    out = Path("reports/final/cert_validated_e11_benchmark.json")
    out.write_text(json.dumps({"summary": summary, "rows": rows}, indent=2), encoding="utf-8")
    print("Separated E11 benchmark summary:", json.dumps(summary, indent=2))


if __name__ == "__main__":
    main()
