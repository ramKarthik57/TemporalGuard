from __future__ import annotations
import pytest
from itertools import permutations
from temporalguard.models import (
    Namespace,
    Pod,
    PolicyIdentity,
    PolicyVersion,
    LabelSelector,
    NetworkPolicyIngressRule,
    NetworkPolicyPeer,
    PolicyOperation,
    PolicyOperationType,
    SecurityInvariant,
    SecurityInvariantSet,
)
from temporalguard.transitions import ModelM1, ModelM2
from temporalguard.verification import ExactVerifier


def test_independent_schedule_enumeration_oracle_m1():
    """
    Independent Schedule Enumeration Oracle for Model M1.
    Derives all valid operation permutations independently, executes each schedule,
    accumulates reachable canonical states, and compares against TG-EXACT.
    """
    ns = Namespace.create("default")
    namespaces = {"default": ns}
    web = Pod.create("web", "default", {"app": "web"})
    api = Pod.create("api", "default", {"app": "api"})
    pods = [web, api]

    p1 = PolicyIdentity("default", "p1")
    p2 = PolicyIdentity("default", "p2")

    rule = NetworkPolicyIngressRule.create(from_peers=[NetworkPolicyPeer.create(pod_selector=LabelSelector.create({"app": "web"}))])
    v1 = PolicyVersion.create(p1, "v1", LabelSelector.create({"app": "api"}), ["Ingress"], ingress_rules=[rule])
    v2 = PolicyVersion.create(p2, "v1", LabelSelector.create({"app": "api"}), ["Ingress"], ingress_rules=[rule])

    op1 = PolicyOperation(1, PolicyOperationType.CREATE, p1, v1)
    op2 = PolicyOperation(2, PolicyOperationType.CREATE, p2, v2)
    operations = [op1, op2]

    # Independent Oracle: enumerate all valid execution schedules (permutations of ops)
    oracle_reachable_states = set()
    initial_m1 = ModelM1(initial_policies=[], operations=operations, pods=pods)
    s0 = initial_m1.get_initial_state()
    oracle_reachable_states.add(s0)

    for schedule in permutations(operations):
        curr = s0
        for op in schedule:
            enabled = initial_m1.get_enabled_actions(curr)
            matching_act = next((a for a in enabled if a.op_id == op.op_id), None)
            if matching_act:
                curr = initial_m1.generate_successors(curr, matching_act)[0]
                oracle_reachable_states.add(curr)

    # Now run TG-EXACT on same model
    inv = SecurityInvariant.create("DUMMY", "required-connectivity", source_pod_selector=LabelSelector.create({"app": "web"}), dest_pod_selector=LabelSelector.create({"app": "api"}))
    inv_set = SecurityInvariantSet.create("test", [inv])

    verifier = ExactVerifier(initial_m1, inv_set, pods, namespaces)
    res = verifier.verify()

    # In M1 with 2 independent creates: initial state + 2 intermediate + 1 final = 4 reachable states!
    assert len(oracle_reachable_states) == 4
    assert res.metrics.states_discovered == len(oracle_reachable_states), (
        f"TG-EXACT discovered {res.metrics.states_discovered} states, oracle enumerated {len(oracle_reachable_states)}"
    )
