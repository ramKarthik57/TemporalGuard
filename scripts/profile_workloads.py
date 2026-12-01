import cProfile
import io
import json
import pstats
from pathlib import Path
from temporalguard.parser import load_scenario
from temporalguard.transitions import ModelM2
from temporalguard.verification import ExactVerifier, EnvelopePruningVerifier, HybridVerifier
from temporalguard.planning import BarrierOptimizer


def profile_fn(fn, label: str) -> dict:
    pr = cProfile.Profile()
    pr.enable()
    fn()
    pr.disable()
    s = io.StringIO()
    ps = pstats.Stats(pr, stream=s).sort_stats("tottime")
    ps.print_stats(8)
    lines = [l.strip() for l in s.getvalue().splitlines() if l.strip()]
    return {
        "workload": label,
        "total_calls": ps.total_calls,
        "primitive_calls": ps.prim_calls,
        "total_tt_sec": round(ps.total_tt, 4),
        "top_functions": lines[3:11],
    }


def main():
    results = []
    for s_id in ("s31", "s51", "s69", "s70"):
        init_pols, ops, pods, ns_map, inv_set = load_scenario(f"scenarios/{s_id}")
        m2 = ModelM2(init_pols, ops, pods)

        results.append(profile_fn(
            lambda: ExactVerifier(m2, inv_set, pods, ns_map, scenario_id=s_id).verify(),
            f"{s_id}_TG-EXACT",
        ))
        results.append(profile_fn(
            lambda: EnvelopePruningVerifier(m2, inv_set, pods, ns_map, scenario_id=s_id, use_joint_bounds=True).verify(),
            f"{s_id}_TG-ENV-JOINT",
        ))
        results.append(profile_fn(
            lambda: HybridVerifier(m2, inv_set, pods, ns_map, scenario_id=s_id).verify(),
            f"{s_id}_TG-HYBRID",
        ))
        results.append(profile_fn(
            lambda: BarrierOptimizer(init_pols, ops, pods, ns_map, inv_set, scenario_id=s_id, use_icep=True).plan(),
            f"{s_id}_BMRUP",
        ))

    out_dir = Path("reports/tests/stage10")
    out_dir.mkdir(parents=True, exist_ok=True)
    with open(out_dir / "profiling_summary.json", "w", encoding="utf-8") as f:
        json.dump(results, f, indent=2)
    print(f"Profiling complete for {len(results)} workloads -> reports/tests/stage10/profiling_summary.json")


if __name__ == "__main__":
    main()
