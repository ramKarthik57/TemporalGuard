from __future__ import annotations
import json
from pathlib import Path
from itertools import chain, combinations, product
import pytest


def test_2801_joint_envelope_exhaustive_validation():
    """
    Exhaustively verifies Theorems J1-J3 over all 2,801 non-empty version-set tuples
    across up to 4 policies.
    Confirms:
    1. Zero unsoundness discrepancies (JointLower <= TrueUniversalAllowed).
    2. Precision dominance (BasicLower => JointLower).
    3. Product exactness (JointLower == TrueUniversalAllowed) across all 2,801 configurations.
    4. Exactly 26 strict precision improvements where JointLower is True and BasicLower is False.
    """
    behaviors = [(0, 0), (1, 0), (1, 1)]  # (Select, Permit)
    # 2^3 - 1 = 7 non-empty subsets
    subsets = [s for s in chain.from_iterable(combinations(behaviors, r) for r in range(1, 4))]
    assert len(subsets) == 7

    total_evaluated = 0
    strict_improvements = 0
    unsound_joint = 0
    unsound_basic = 0
    exact_matches = 0

    improvement_cases = []

    for k in range(5):
        if k == 0:
            tuples = [()]
        else:
            tuples = list(product(subsets, repeat=k))

        for dom_tuple in tuples:
            total_evaluated += 1

            if k == 0:
                u_exact = True
                basic_lower = True
                joint_lower = True
            else:
                profiles = list(product(*dom_tuple))
                u_exact = all((not any(v[0] for v in prof)) or any(v[1] for v in prof) for prof in profiles)

                may_sel = any(any(v[0] for v in dom) for dom in dom_tuple)
                must_per = any(all(v[1] for v in dom) for dom in dom_tuple)
                basic_lower = (not may_sel) or must_per

                may_block = any(any(v[0] and not v[1] for v in dom) for dom in dom_tuple)
                joint_lower = must_per or (not may_block)

            # Mathematical validation checks
            # Theorem J1: Soundness
            if joint_lower and not u_exact:
                unsound_joint += 1
            if basic_lower and not u_exact:
                unsound_basic += 1

            # Theorem J2: Exactness
            if joint_lower == u_exact:
                exact_matches += 1

            # Theorem J3: Precision dominance & Strict improvement
            assert not (basic_lower and not joint_lower), "Precision dominance violated: BasicLower=True but JointLower=False"

            if joint_lower and not basic_lower:
                strict_improvements += 1
                improvement_cases.append({
                    "k": k,
                    "domains": [[list(b) for b in dom] for dom in dom_tuple],
                })

    assert total_evaluated == 2801
    assert unsound_joint == 0
    assert unsound_basic == 0
    assert exact_matches == 2801
    assert strict_improvements == 26

    # Export report to reports/tests/joint_envelope_validation.json
    out_dir = Path("reports/tests")
    out_dir.mkdir(parents=True, exist_ok=True)
    report_file = out_dir / "joint_envelope_validation.json"

    data = {
        "total_evaluated": total_evaluated,
        "strict_improvements": strict_improvements,
        "unsound_joint": unsound_joint,
        "unsound_basic": unsound_basic,
        "exact_matches": exact_matches,
        "theorems_validated": ["Theorem J1 (Soundness)", "Theorem J2 (Product Exactness)", "Theorem J3 (Precision Dominance)"],
        "improvement_count_by_k": {
            str(k): sum(1 for c in improvement_cases if c["k"] == k) for k in range(5)
        },
        "sample_strict_improvements": improvement_cases[:5],
    }

    with open(report_file, "w", encoding="utf-8") as f:
        json.dump(data, f, indent=2)
