from __future__ import annotations
import json
import os
import pytest
from collections import deque
from temporalguard.models import (
    Namespace,
    Pod,
    PolicyIdentity,
    PolicyVersion,
    LabelSelector,
    NetworkPolicyIngressRule,
    PolicyOperation,
    PolicyOperationType,
    CanonicalState,
)
from temporalguard.transitions import ModelM2
from temporalguard.verification.version_domains import FutureVersionDomainBuilder


def test_future_version_domain_containment_exhaustive():
    """
    Exhaustively verifies Future-Version Domain Containment:
    For every reachable state s, endpoint e, and policy identity k:
    For all descendants t in Reach(s):
        EffectiveVersion(t, e, k) in Domain(s, e, k).
    """
    web = Pod.create("web", "default", {"app": "web"})
    api = Pod.create("api", "default", {"app": "api"})
    pods = [web, api]

    p1 = PolicyIdentity("default", "p1")
    p2 = PolicyIdentity("default", "p2")

    rule1 = NetworkPolicyIngressRule.create()
    rule2 = NetworkPolicyIngressRule.create()

    v1_1 = PolicyVersion.create(p1, "v1_1", LabelSelector.create({"app": "web"}), ["Ingress"], ingress_rules=[rule1])
    v1_2 = PolicyVersion.create(p1, "v1_2", LabelSelector.create({"app": "web"}), ["Ingress"], ingress_rules=[rule2])
    v2_1 = PolicyVersion.create(p2, "v2_1", LabelSelector.create({"app": "api"}), ["Ingress"], ingress_rules=[rule1])

    # Scenario with Creation, Replacement, and Deletion
    op1 = PolicyOperation(1, PolicyOperationType.CREATE, p1, v1_1)
    op2 = PolicyOperation(2, PolicyOperationType.REPLACE, p1, v1_2, depends_on=(1,))
    op3 = PolicyOperation(3, PolicyOperationType.CREATE, p2, v2_1)
    op4 = PolicyOperation(4, PolicyOperationType.DELETE, p2, None, depends_on=(3,))

    operations = [op1, op2, op3, op4]

    m2 = ModelM2(initial_policies=[], operations=operations, pods=pods)
    s0 = m2.get_initial_state()

    # 1. Enumerate full state space and build descendant graph
    all_states: set[CanonicalState] = {s0}
    transitions: dict[CanonicalState, set[CanonicalState]] = {}
    queue = deque([s0])

    while queue:
        curr = queue.popleft()
        succs = set()
        for act in m2.get_enabled_actions(curr):
            for s in m2.generate_successors(curr, act):
                succs.add(s)
                if s not in all_states:
                    all_states.add(s)
                    queue.append(s)
        transitions[curr] = succs

    # Helper: compute all reachable descendants of a state s
    def get_descendants(start_state: CanonicalState) -> set[CanonicalState]:
        desc = {start_state}
        d_queue = deque([start_state])
        while d_queue:
            u = d_queue.popleft()
            for v in transitions.get(u, set()):
                if v not in desc:
                    desc.add(v)
                    d_queue.append(v)
        return desc

    # 2. Verify containment for each reachable state s
    containment_checks = 0
    overapprox_ratios = []

    for s in all_states:
        future_domains = FutureVersionDomainBuilder.build_future_domains(s, m2, pods)
        descendants = get_descendants(s)

        for pod in pods:
            ep_name = pod.qualified_name
            ep_domains = future_domains[ep_name]

            for pol_id in [p1, p2]:
                allowed_versions = set(ep_domains[pol_id])
                actual_future_versions = set()

                for t in descendants:
                    # Get effective version at t for ep_name and pol_id
                    cur_ver_id = t.get_endpoint_view(ep_name).get(pol_id, ("None", 0))[0]
                    if cur_ver_id == "None":
                        actual_ver = None
                    else:
                        actual_ver = m2._policy_registry.get((pol_id, cur_ver_id))
                    actual_future_versions.add(actual_ver)

                    # Containment Theorem Check
                    assert actual_ver in allowed_versions, (
                        f"Domain containment violated! In state {t.canonical_hash()[:8]}, "
                        f"endpoint {ep_name} has version {actual_ver}, but Domain({s.canonical_hash()[:8]}) "
                        f"only permits {allowed_versions}"
                    )
                    containment_checks += 1

                # Measure overapproximation ratio: len(Domain) / len(ActualFuture)
                ratio = len(allowed_versions) / len(actual_future_versions)
                overapprox_ratios.append(ratio)

    avg_overapprox = sum(overapprox_ratios) / len(overapprox_ratios) if overapprox_ratios else 1.0

    # Save JSON report
    os.makedirs("reports/tests", exist_ok=True)
    report_data = {
        "reachable_states_evaluated": len(all_states),
        "total_containment_checks": containment_checks,
        "containment_violations": 0,
        "average_overapproximation_ratio": round(avg_overapprox, 3),
        "containment_theorem_status": "PROVEN_EXHAUSTIVE",
    }
    with open("reports/tests/domain_containment_validation.json", "w", encoding="utf-8") as f:
        json.dump(report_data, f, indent=2)

    assert containment_checks > 0
