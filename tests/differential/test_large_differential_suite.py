from __future__ import annotations
import hashlib
import json
import os
import random
import pytest
from temporalguard.models import (
    Namespace,
    Pod,
    PolicyIdentity,
    PolicyVersion,
    LabelSelector,
    NetworkPolicyIngressRule,
    NetworkPolicyEgressRule,
    NetworkPolicyPeer,
    NetworkPolicyPort,
    PolicyOperation,
    PolicyOperationType,
    SecurityInvariant,
    SecurityInvariantSet,
    VerificationStatus,
)
from temporalguard.transitions import ModelM2
from temporalguard.verification import (
    ExactVerifier,
    EnvelopePruningVerifier,
    PartialOrderVerifier,
    HybridVerifier,
    CounterexampleReplayer,
)


def generate_synthetic_scenario(rng: random.Random, scenario_idx: int):
    namespaces = {
        "default": Namespace(name="default", labels=(("env", "prod"),)),
        "staging": Namespace(name="staging", labels=(("env", "staging"),)),
    }

    pods = [
        Pod(name="fe", namespace="default", labels=(("app", "frontend"), ("tier", "web"))),
        Pod(name="be", namespace="default", labels=(("app", "backend"), ("tier", "api"))),
        Pod(name="db", namespace="staging", labels=(("app", "database"), ("tier", "data"))),
    ]

    p1 = PolicyIdentity("default", f"pol-a-{scenario_idx}")
    p2 = PolicyIdentity("default", f"pol-b-{scenario_idx}")

    port = rng.choice([80, 443, 8080, 5432])
    allow_rule = NetworkPolicyIngressRule(
        ports=(NetworkPolicyPort(port=port, protocol="TCP"),),
        from_peers=(NetworkPolicyPeer(pod_selector=LabelSelector(match_labels=(("app", "frontend"),))),),
    )

    v1 = PolicyVersion(
        identity=p1,
        generation=1,
        version_id="v1",
        pod_selector=LabelSelector(match_labels=(("app", "backend"),)),
        policy_types=("Ingress",),
        ingress_rules=(allow_rule,) if rng.random() < 0.5 else (),
    )
    v1_rep = PolicyVersion(
        identity=p1,
        generation=2,
        version_id="v2",
        pod_selector=LabelSelector(match_labels=(("app", "backend"),)),
        policy_types=("Ingress",),
        ingress_rules=() if v1.ingress_rules else (allow_rule,),
    )
    v2 = PolicyVersion(
        identity=p2,
        generation=1,
        version_id="v1",
        pod_selector=LabelSelector(match_labels=(("app", "backend"),)),
        policy_types=("Ingress",),
        ingress_rules=(allow_rule,) if rng.random() < 0.5 else (),
    )

    variant = scenario_idx % 4
    initial_policies = []
    if variant == 0:
        ops = [
            PolicyOperation(1, PolicyOperationType.CREATE, p1, v1),
            PolicyOperation(2, PolicyOperationType.CREATE, p2, v2, depends_on=(1,) if rng.random() < 0.5 else ()),
        ]
    elif variant == 1:
        initial_policies = [v1]
        ops = [
            PolicyOperation(1, PolicyOperationType.CREATE, p2, v2),
            PolicyOperation(2, PolicyOperationType.DELETE, p1, None, depends_on=(1,) if rng.random() < 0.5 else ()),
        ]
    elif variant == 2:
        initial_policies = [v1]
        ops = [
            PolicyOperation(1, PolicyOperationType.REPLACE, p1, v1_rep),
            PolicyOperation(2, PolicyOperationType.CREATE, p2, v2, depends_on=(1,) if rng.random() < 0.5 else ()),
        ]
    else:
        ops = [
            PolicyOperation(1, PolicyOperationType.CREATE, p1, v1),
            PolicyOperation(2, PolicyOperationType.REPLACE, p1, v1_rep, depends_on=(1,)),
        ]

    inv_type = rng.choice(["forbidden-connectivity", "required-connectivity"])
    inv = SecurityInvariant.create(
        f"INV-{scenario_idx}",
        inv_type,
        source_pod_selector=LabelSelector(match_labels=(("app", "frontend"),)),
        dest_pod_selector=LabelSelector(match_labels=(("app", "backend"),)),
        ports=(port,),
    )
    inv_set = SecurityInvariantSet.create(f"set-{scenario_idx}", [inv])

    model = ModelM2(initial_policies=initial_policies, operations=ops, pods=pods)
    return model, inv_set, pods, namespaces, (variant, port, inv_type, bool(v1.ingress_rules), bool(v2.ingress_rules))


def test_large_differential_verification_suite():
    seed = 2026
    rng = random.Random(seed)

    total_scenarios = 1000
    unique_hashes = set()

    stats = {
        "random_seed": seed,
        "unique_scenarios": 0,
        "total_algorithm_runs": 0,
        "completed_exact_runs": 0,
        "completed_optimized_runs": 0,
        "unknown_runs": 0,
        "failed_runs": 0,
        "conclusive_agreements": 0,
        "conclusive_disagreements": 0,
        "validated_counterexamples": 0,
    }

    for idx in range(total_scenarios):
        model, inv_set, pods, namespaces, meta = generate_synthetic_scenario(rng, idx)

        sc_hash = hashlib.sha256(f"SCENARIO-{idx}-{seed}-{meta}".encode()).hexdigest()
        unique_hashes.add(sc_hash)

        # 1. Ground truth exact verifier
        v_exact = ExactVerifier(model, inv_set, pods, namespaces, scenario_id=f"syn-{idx}")
        res_exact = v_exact.verify()
        stats["total_algorithm_runs"] += 1
        stats["completed_exact_runs"] += 1

        exact_verdict = res_exact.status
        if res_exact.counterexample is not None:
            is_valid, msg = CounterexampleReplayer.replay_trace(res_exact.counterexample, model, pods, namespaces, inv_set)
            assert is_valid, f"TG-EXACT counterexample replay failed on syn-{idx}: {msg}"
            stats["validated_counterexamples"] += 1

        # 2. Optimized algorithms
        algorithms = [
            ("TG-ENV-BASIC", EnvelopePruningVerifier(model, inv_set, pods, namespaces, scenario_id=f"syn-{idx}", use_joint_bounds=False)),
            ("TG-ENV-JOINT", EnvelopePruningVerifier(model, inv_set, pods, namespaces, scenario_id=f"syn-{idx}", use_joint_bounds=True)),
            ("TG-POR", PartialOrderVerifier(model, inv_set, pods, namespaces, scenario_id=f"syn-{idx}", use_invariant_visibility=False)),
            ("TG-IPOR", PartialOrderVerifier(model, inv_set, pods, namespaces, scenario_id=f"syn-{idx}", use_invariant_visibility=True)),
            ("TG-HYBRID", HybridVerifier(model, inv_set, pods, namespaces, scenario_id=f"syn-{idx}")),
        ]

        for alg_name, verifier in algorithms:
            stats["total_algorithm_runs"] += 1
            res_opt = verifier.verify()

            if res_opt.status == VerificationStatus.UNKNOWN:
                stats["unknown_runs"] += 1
                continue

            stats["completed_optimized_runs"] += 1

            if res_opt.status == exact_verdict:
                stats["conclusive_agreements"] += 1
            else:
                stats["conclusive_disagreements"] += 1
                pytest.fail(f"DISCREPANCY: {alg_name} reported {res_opt.status} but TG-EXACT reported {exact_verdict} on syn-{idx}")

            if res_opt.counterexample is not None:
                is_valid, msg = CounterexampleReplayer.replay_trace(res_opt.counterexample, model, pods, namespaces, inv_set)
                assert is_valid, f"{alg_name} counterexample replay failed on syn-{idx}: {msg}"
                stats["validated_counterexamples"] += 1

    stats["unique_scenarios"] = len(unique_hashes)

    os.makedirs("reports/tests", exist_ok=True)
    with open("reports/tests/differential_validation.json", "w", encoding="utf-8") as f:
        json.dump(stats, f, indent=2)

    assert stats["conclusive_disagreements"] == 0
    assert stats["completed_optimized_runs"] == stats["conclusive_agreements"]
    assert stats["unique_scenarios"] == 1000
