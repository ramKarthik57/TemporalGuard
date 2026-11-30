from __future__ import annotations
import pytest
from pathlib import Path

from temporalguard.cli import _load_scenario_components
from temporalguard.models import (
    Pod,
    Namespace,
    PolicyIdentity,
    PolicyVersion,
    LabelSelector,
    SecurityInvariant,
    SecurityInvariantSet,
    VerificationStatus,
    Action,
    ActionType,
    PendingEvent,
)
from temporalguard.transitions import ModelM1, ModelM2
from temporalguard.verification import (
    ExactVerifier,
    EnvelopePruningVerifier,
    PartialOrderVerifier,
    HybridVerifier,
    CounterexampleReplayer,
)
from temporalguard.verification.dependency_analysis import DependencyAnalyzer


def test_dependency_analyzer_independence_and_visibility():
    ns = Namespace.create("default")
    namespaces = {"default": ns}
    p1 = Pod.create("web", "default", {"app": "web"})
    p2 = Pod.create("api", "default", {"app": "api"})
    p3 = Pod.create("db", "default", {"app": "db"})
    pods = [p1, p2, p3]

    pol_a = PolicyIdentity("default", "pol-a")
    pol_b = PolicyIdentity("default", "pol-b")

    inv = SecurityInvariant.create(
        "SEC-001",
        "forbidden-connectivity",
        source_pod_selector=LabelSelector.create({"app": "web"}),
        dest_pod_selector=LabelSelector.create({"app": "api"}),
        ports=[80],
    )
    inv_set = SecurityInvariantSet.create("test", [inv])

    analyzer = DependencyAnalyzer(inv_set, pods, namespaces)

    # 1. Monitored endpoints
    assert "default/web" in analyzer.monitored_endpoints
    assert "default/api" in analyzer.monitored_endpoints
    assert "default/db" not in analyzer.monitored_endpoints

    # 2. Endpoint Independence
    a1 = Action(ActionType.COMMIT_ENDPOINT, endpoint="default/web", policy_identity=pol_a)
    a2 = Action(ActionType.COMMIT_ENDPOINT, endpoint="default/api", policy_identity=pol_a)
    assert analyzer.are_actions_independent(a1, a2) is True

    # 3. Same endpoint, different policies
    a3 = Action(ActionType.COMMIT_ENDPOINT, endpoint="default/web", policy_identity=pol_b)
    assert analyzer.are_actions_independent(a1, a3) is True

    # 4. Same endpoint, same policy -> dependent
    a4 = Action(ActionType.COMMIT_ENDPOINT, endpoint="default/web", policy_identity=pol_a)
    assert analyzer.are_actions_independent(a1, a4) is False

    # 5. Visibility: unmonitored endpoint default/db is property-invisible
    a_db = Action(ActionType.COMMIT_ENDPOINT, endpoint="default/db", policy_identity=pol_a)
    assert analyzer.is_action_visible(a_db) is False

    # 6. Monitored endpoint default/web is visible
    assert analyzer.is_action_visible(a1) is True


def test_ample_set_c0_c1_c2_c3_conditions():
    r"""
    Validates adherence to ample-set conditions:
    C0 (Emptiness): Ample(s) == empty iff Enabled(s) == empty
    C1 (Dependency preservation): If Ample(s) != Enabled(s), actions in Ample(s) independent of Enabled \ Ample
    C2 (Property invisibility): If Ample(s) != Enabled(s), actions in Ample(s) are property-invisible
    C3 (Cycle proviso): Trivially satisfied by finite model DAG acyclicity ranking function.
    """
    ns = Namespace.create("default")
    namespaces = {"default": ns}
    web = Pod.create("web", "default", {"app": "web"})
    api = Pod.create("api", "default", {"app": "api"})
    db = Pod.create("db", "default", {"app": "db"})
    pods = [web, api, db]

    inv = SecurityInvariant.create(
        "SEC-001", "forbidden-connectivity",
        source_pod_selector=LabelSelector.create({"app": "web"}),
        dest_pod_selector=LabelSelector.create({"app": "api"}),
        ports=[80],
    )
    inv_set = SecurityInvariantSet.create("test", [inv])

    m2 = ModelM2([], [], pods)
    verifier = PartialOrderVerifier(m2, inv_set, pods, namespaces, use_invariant_visibility=True)

    # Test C0: Empty enabled -> empty ample
    assert verifier._compute_ample_set(m2.get_initial_state(), []) == []

    # Test C0: Singleton enabled -> singleton ample
    a1 = Action(ActionType.COMMIT_ENDPOINT, endpoint="default/db", policy_identity=PolicyIdentity("default", "p1"))
    assert verifier._compute_ample_set(m2.get_initial_state(), [a1]) == [a1]

    # Test C1 + C2: Two actions, one on unmonitored db (invisible & independent)
    a_web = Action(ActionType.COMMIT_ENDPOINT, endpoint="default/web", policy_identity=PolicyIdentity("default", "p1"))
    ample = verifier._compute_ample_set(m2.get_initial_state(), [a_web, a1])
    # The ample set should pick the independent invisible action on db!
    assert ample == [a1]
    assert all(verifier.analyzer.are_actions_independent(a, a_web) for a in ample)
    assert all(not verifier.analyzer.is_action_visible(a) for a in ample)


def test_all_algorithms_on_challenge_scenarios():
    for s_name in ["s01", "s03", "s31"]:
        s_dir = Path("scenarios") / s_name
        ns_map, pods, initial_pols, operations, inv_set = _load_scenario_components(s_dir)

        # Run TG-EXACT, TG-ENV-BASIC, TG-ENV-JOINT, TG-POR, TG-IPOR, TG-HYBRID on M1
        m1 = ModelM1(initial_pols, operations, pods)
        r_exact = ExactVerifier(m1, inv_set, pods, ns_map, scenario_id=s_name).verify()
        r_eb = EnvelopePruningVerifier(m1, inv_set, pods, ns_map, scenario_id=s_name, use_joint_bounds=False).verify()
        r_ej = EnvelopePruningVerifier(m1, inv_set, pods, ns_map, scenario_id=s_name, use_joint_bounds=True).verify()
        r_por = PartialOrderVerifier(m1, inv_set, pods, ns_map, scenario_id=s_name, use_invariant_visibility=False).verify()
        r_ipor = PartialOrderVerifier(m1, inv_set, pods, ns_map, scenario_id=s_name, use_invariant_visibility=True).verify()
        r_hyb = HybridVerifier(m1, inv_set, pods, ns_map, scenario_id=s_name).verify()

        # All must agree on status
        assert r_eb.status == r_exact.status
        assert r_ej.status == r_exact.status
        assert r_por.status == r_exact.status
        assert r_ipor.status == r_exact.status
        assert r_hyb.status == r_exact.status


def test_hybrid_verifier_limits_and_counterexample_replay():
    s_dir = Path("scenarios/s31")
    ns_map, pods, initial_pols, operations, inv_set = _load_scenario_components(s_dir)

    # Test M2 counterexample replay with TG-HYBRID
    m2 = ModelM2(initial_pols, operations, pods)
    verifier = HybridVerifier(m2, inv_set, pods, ns_map, scenario_id="s31")
    res = verifier.verify()

    assert res.status == VerificationStatus.UNSAFE_WITHIN_MODEL
    assert res.counterexample is not None

    replayer = ModelM2(initial_pols, operations, pods)
    valid, msg = CounterexampleReplayer.replay_trace(res.counterexample, replayer, pods, ns_map, inv_set)
    assert valid is True
