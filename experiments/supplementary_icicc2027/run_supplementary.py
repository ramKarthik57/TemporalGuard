import json
import platform
import sys
import time
import numpy as np
from pathlib import Path
from experiments.runners.heldout_generator import make_instance_by_class
from temporalguard.transitions import ModelM2
from temporalguard.verification import CertificateChecker, EnvelopePruningVerifier, ExactVerifier

OUT_DIR = Path("experiments/supplementary_icicc2027")
OUT_DIR.mkdir(parents=True, exist_ok=True)


def run_scalability_sweep():
    rows = []
    for num_ops in [2, 3, 4, 5]:
        for idx in range(5):
            inst = make_instance_by_class("H_JOINT_ICEP_PRECISION", idx, 4000 + num_ops, num_ops=num_ops, num_pods=3)
            m2 = ModelM2(inst.initial_policies, inst.operations, inst.pods)
            for alg_name, cls, kwargs in [
                ("TG-EXACT", ExactVerifier, {}),
                ("TG-ENV-BASIC", EnvelopePruningVerifier, {"use_joint_bounds": False}),
                ("TG-ENV-JOINT", EnvelopePruningVerifier, {"use_joint_bounds": True}),
            ]:
                t0 = time.perf_counter_ns()
                v = cls(m2, inst.invariant_set, inst.pods, inst.namespaces, max_states=1000, **kwargs)
                r = v.verify()
                dt_ms = (time.perf_counter_ns() - t0) / 1e6
                certs_valid = None
                if alg_name == "TG-ENV-JOINT" and hasattr(v, "certificates") and v.certificates:
                    s0 = m2.get_initial_state()
                    certs_valid = all(
                        CertificateChecker.check_certificate(
                            c, s0, inst.invariant_set, model=m2, pods=inst.pods, namespaces=inst.namespaces
                        )[0]
                        for c in v.certificates
                    )
                rows.append({
                    "num_ops": num_ops,
                    "idx": idx,
                    "algorithm": alg_name,
                    "verdict": str(r.status),
                    "states_discovered": r.metrics.states_discovered,
                    "runtime_ms": round(dt_ms, 3),
                    "certs_valid": certs_valid,
                })
    return rows


def main():
    scalability = run_scalability_sweep()
    summary = {}
    for num_ops in [2, 3, 4, 5]:
        summary[str(num_ops)] = {}
        for alg in ["TG-EXACT", "TG-ENV-BASIC", "TG-ENV-JOINT"]:
            sub = [r for r in scalability if r["num_ops"] == num_ops and r["algorithm"] == alg]
            summary[str(num_ops)][alg] = {
                "median_states": float(np.median([r["states_discovered"] for r in sub])),
                "median_ms": round(float(np.median([r["runtime_ms"] for r in sub])), 3),
                "unknown_count": sum(1 for r in sub if "UNKNOWN" in r["verdict"]),
            }
    out = {
        "environment": {"python": sys.version.split()[0], "platform": platform.platform()},
        "scalability_summary": summary,
        "joint_certs_validated": sum(1 for r in scalability if r["certs_valid"] is True),
        "raw_rows": scalability,
    }
    (OUT_DIR / "supplementary_results.json").write_text(json.dumps(out, indent=2), encoding="utf-8")
    print(json.dumps(summary, indent=2))


if __name__ == "__main__":
    main()
