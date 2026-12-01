from __future__ import annotations
import hashlib
import json
import random
from dataclasses import dataclass
from typing import Sequence
from temporalguard.models import (
    Namespace,
    Pod,
    PolicyIdentity,
    PolicyVersion,
    LabelSelector,
    LabelSelectorRequirement,
    NetworkPolicyIngressRule,
    NetworkPolicyEgressRule,
    NetworkPolicyPeer,
    NetworkPolicyPort,
    PolicyOperation,
    PolicyOperationType,
    SecurityInvariant,
    SecurityInvariantSet,
)


@dataclass
class GeneratedInstance:
    scenario_id: str
    scenario_hash: str
    seed: int
    workload_class: str
    initial_policies: list[PolicyVersion]
    operations: list[PolicyOperation]
    pods: list[Pod]
    namespaces: dict[str, Namespace]
    invariant_set: SecurityInvariantSet
    operation_count: int
    policy_count: int
    endpoint_count: int


def _base_inventory(num_pods: int = 4) -> tuple[list[Pod], dict[str, Namespace]]:
    namespaces = {
        "default": Namespace.create("default", {"env": "prod"}),
        "staging": Namespace.create("staging", {"env": "staging"}),
    }
    roles = ["web", "api", "db", "cache", "worker", "auth", "metrics", "proxy"]
    pods: list[Pod] = []
    for i in range(num_pods):
        role = roles[i % len(roles)]
        ns = "default" if i % 2 == 0 else "staging"
        pods.append(Pod.create(f"{role}-{i}", ns, {"app": role, "idx": str(i)}))
    return pods, namespaces


def make_instance_by_class(
    w_class: str,
    idx: int,
    seed: int,
    num_ops: int = 4,
    num_pods: int = 4,
) -> GeneratedInstance:
    rng = random.Random(seed + idx * 97)
    pods, namespaces = _base_inventory(num_pods)
    src_pod = pods[0]
    dst_pod = pods[1]
    port = rng.choice([80, 443, 5432, 8080])

    allow_src_rule = NetworkPolicyIngressRule.create(
        from_peers=[NetworkPolicyPeer.create(pod_selector=LabelSelector.create({"app": src_pod.get_labels_dict()["app"]}), namespace_selector=LabelSelector.create({"env": namespaces[src_pod.namespace].get_labels_dict()["env"]}))],
        ports=[NetworkPolicyPort.create("TCP", port)],
    )
    allow_other_rule = NetworkPolicyIngressRule.create(
        from_peers=[NetworkPolicyPeer.create(pod_selector=LabelSelector.create({"app": "unrelated"}))],
        ports=[NetworkPolicyPort.create("TCP", port)],
    )
    dst_sel = LabelSelector.create({"app": dst_pod.get_labels_dict()["app"]})
    other_sel = LabelSelector.create({"app": "unrelated"})

    inv_forbid = SecurityInvariant.create(
        f"INV-F-{idx}", "forbidden-connectivity",
        source_pod_selector=LabelSelector.create({"app": src_pod.get_labels_dict()["app"]}),
        dest_pod_selector=dst_sel,
        ports=(port,),
    )
    inv_req = SecurityInvariant.create(
        f"INV-R-{idx}", "required-connectivity",
        source_pod_selector=LabelSelector.create({"app": src_pod.get_labels_dict()["app"]}),
        dest_pod_selector=dst_sel,
        ports=(port,),
    )

    initial_policies: list[PolicyVersion] = []
    operations: list[PolicyOperation] = []
    inv_set = SecurityInvariantSet.create(f"set-{idx}", [inv_forbid])

    if w_class in ("A_SAFE", "G_BASIC_ICEP_SAFE"):
        # Safe initial, intermediate, target: dst is default-denied initially and stays denied
        p0 = PolicyIdentity(dst_pod.namespace, f"pol-guard-{idx}")
        v0 = PolicyVersion.create(p0, "v0", dst_sel, ["Ingress"], ingress_rules=())
        initial_policies = [v0]
        for k in range(1, num_ops + 1):
            pk = PolicyIdentity(dst_pod.namespace, f"pol-extra-{idx}-{k}")
            vk = PolicyVersion.create(pk, "v1", dst_sel, ["Ingress"], ingress_rules=[allow_other_rule])
            operations.append(PolicyOperation(k, PolicyOperationType.CREATE, pk, vk))

    elif w_class in ("B_ASYNC_RACE", "N_BARRIER_REPAIRABLE", "E_EARLY_CE"):
        # Safe initial & target, unsafe async intermediate (S31-style overlapping migration)
        p_old = PolicyIdentity(dst_pod.namespace, f"pol-old-{idx}")
        p_new = PolicyIdentity(dst_pod.namespace, f"pol-new-{idx}")
        v_old = PolicyVersion.create(p_old, "v1", dst_sel, ["Ingress"], ingress_rules=())
        v_new = PolicyVersion.create(p_new, "v1", dst_sel, ["Ingress"], ingress_rules=())
        initial_policies = [v_old]
        operations.append(PolicyOperation(1, PolicyOperationType.CREATE, p_new, v_new))
        operations.append(PolicyOperation(2, PolicyOperationType.DELETE, p_old, None, depends_on=(1,)))
        for k in range(3, num_ops + 1):
            pk = PolicyIdentity("default", f"pol-pad-{idx}-{k}")
            vk = PolicyVersion.create(pk, "v1", other_sel, ["Ingress"], ingress_rules=())
            operations.append(PolicyOperation(k, PolicyOperationType.CREATE, pk, vk))

    elif w_class == "H_JOINT_ICEP_PRECISION":
        # Safe region where Basic ICEP is inconclusive (MaySelect=True, MustPermit=False)
        # while Joint ICEP proves safe (Required flow: p1 selects-and-permits or doesn't-select; Basic sees MaySelect=True, MustPermit=False)
        inv_set = SecurityInvariantSet.create(f"set-{idx}", [inv_req])
        p1 = PolicyIdentity(dst_pod.namespace, f"pol-j1-{idx}")
        # v1 does not select dst, v2 selects dst AND permits src!
        v1 = PolicyVersion.create(p1, "v1", other_sel, ["Ingress"], ingress_rules=())
        v2 = PolicyVersion.create(p1, "v2", dst_sel, ["Ingress"], ingress_rules=[allow_src_rule])
        initial_policies = [v1]
        operations.append(PolicyOperation(1, PolicyOperationType.REPLACE, p1, v2))
        for k in range(2, num_ops + 1):
            pk = PolicyIdentity("default", f"pol-jpad-{idx}-{k}")
            vk = PolicyVersion.create(pk, "v1", other_sel, ["Ingress"], ingress_rules=())
            operations.append(PolicyOperation(k, PolicyOperationType.CREATE, pk, vk))

    elif w_class in ("C_UNSAFE_INITIAL", "O_INFEASIBLE_PLAN"):
        # Initially unsafe (no policy -> allow all, forbidden invariant)
        p1 = PolicyIdentity(dst_pod.namespace, f"pol-fix-{idx}")
        v1 = PolicyVersion.create(p1, "v1", dst_sel, ["Ingress"], ingress_rules=())
        operations.append(PolicyOperation(1, PolicyOperationType.CREATE, p1, v1))

    elif w_class == "D_UNSAFE_TARGET":
        # Safe initially, becomes unsafe at target
        p1 = PolicyIdentity(dst_pod.namespace, f"pol-open-{idx}")
        v1 = PolicyVersion.create(p1, "v1", dst_sel, ["Ingress"], ingress_rules=())
        initial_policies = [v1]
        operations.append(PolicyOperation(1, PolicyOperationType.DELETE, p1, None))

    elif w_class == "M_REQUIRED_INTERRUPTION":
        inv_set = SecurityInvariantSet.create(f"set-{idx}", [inv_req])
        p_guard = PolicyIdentity(dst_pod.namespace, f"pol-req-guard-{idx}")
        p_old = PolicyIdentity(dst_pod.namespace, f"pol-req-old-{idx}")
        p_new = PolicyIdentity(dst_pod.namespace, f"pol-req-new-{idx}")
        v_guard = PolicyVersion.create(p_guard, "v1", dst_sel, ["Ingress"], ingress_rules=())
        v_old = PolicyVersion.create(p_old, "v1", dst_sel, ["Ingress"], ingress_rules=[allow_src_rule])
        v_new = PolicyVersion.create(p_new, "v1", dst_sel, ["Ingress"], ingress_rules=[allow_src_rule])
        initial_policies = [v_guard, v_old]
        # Safe initial & target; M2 async race can commit DELETE(p_old) before CREATE(p_new), leaving only v_guard (DENIED)
        operations.append(PolicyOperation(1, PolicyOperationType.CREATE, p_new, v_new))
        operations.append(PolicyOperation(2, PolicyOperationType.DELETE, p_old, None, depends_on=(1,)))

    elif w_class in ("J_INDEPENDENT_OPS", "K_DEPENDENT_OPS", "L_INVARIANT_IRRELEVANT"):
        p0 = PolicyIdentity(dst_pod.namespace, f"pol-safe-{idx}")
        v0 = PolicyVersion.create(p0, "v0", dst_sel, ["Ingress"], ingress_rules=())
        initial_policies = [v0]
        for k in range(1, num_ops + 1):
            pk = PolicyIdentity("default", f"pol-irrel-{idx}-{k}")
            vk = PolicyVersion.create(pk, "v1", other_sel, ["Ingress"], ingress_rules=())
            deps = (k - 1,) if (w_class == "K_DEPENDENT_OPS" and k > 1) else ()
            operations.append(PolicyOperation(k, PolicyOperationType.CREATE, pk, vk, depends_on=deps))

    else:
        # F_LATE_CE or I_INCONCLUSIVE
        p0 = PolicyIdentity(dst_pod.namespace, f"pol-base-{idx}")
        v0 = PolicyVersion.create(p0, "v0", dst_sel, ["Ingress"], ingress_rules=())
        initial_policies = [v0]
        for k in range(1, num_ops):
            pk = PolicyIdentity("default", f"pol-dep-{idx}-{k}")
            vk = PolicyVersion.create(pk, "v1", other_sel, ["Ingress"], ingress_rules=())
            deps = (k - 1,) if k > 1 else ()
            operations.append(PolicyOperation(k, PolicyOperationType.CREATE, pk, vk, depends_on=deps))
        # Last op deletes p0 causing late violation
        operations.append(PolicyOperation(num_ops, PolicyOperationType.DELETE, p0, None, depends_on=(num_ops - 1,) if num_ops > 1 else ()))

    raw_str = f"{w_class}|{idx}|{seed}|{num_ops}|{num_pods}|{port}|{len(initial_policies)}"
    s_hash = hashlib.sha256(raw_str.encode()).hexdigest()

    return GeneratedInstance(
        scenario_id=f"{w_class.lower()}_{idx}",
        scenario_hash=s_hash,
        seed=seed,
        workload_class=w_class,
        initial_policies=initial_policies,
        operations=operations,
        pods=pods,
        namespaces=namespaces,
        invariant_set=inv_set,
        operation_count=len(operations),
        policy_count=len({op.identity for op in operations} | {p.identity for p in initial_policies}),
        endpoint_count=len(pods),
    )
