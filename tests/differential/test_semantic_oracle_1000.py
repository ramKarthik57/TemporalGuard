from __future__ import annotations
import hashlib
import json
import random
import os
import pytest
from temporalguard.models.namespace import Namespace
from temporalguard.models.pod import Pod
from temporalguard.models.policy import (
    PolicyVersion,
    PolicyIdentity,
    LabelSelector,
    LabelSelectorRequirement,
    NetworkPolicyIngressRule,
    NetworkPolicyEgressRule,
    NetworkPolicyPeer,
    NetworkPolicyPort,
    Operator,
)
from temporalguard.models.flow import Flow
from temporalguard.semantics.connectivity import evaluate_connectivity
from temporalguard.semantics.oracle import IndependentSemanticOracle


def generate_random_selector(rng: random.Random) -> LabelSelector:
    r = rng.random()
    if r < 0.15:
        return LabelSelector()  # empty matches all
    elif r < 0.55:
        keys = ["app", "tier", "role", "service", "version", "zone", "group"]
        vals = ["frontend", "backend", "database", "cache", "api", "v1", "v2", "east", "west", "blue", "green"]
        num_pairs = rng.randint(1, 2)
        selected_keys = rng.sample(keys, num_pairs)
        pairs = tuple(sorted((k, rng.choice(vals)) for k in selected_keys))
        return LabelSelector(match_labels=pairs)
    else:
        key = rng.choice(["tier", "role", "env", "zone"])
        op = rng.choice(["In", "NotIn", "Exists", "DoesNotExist"])
        if op in ("In", "NotIn"):
            vals = tuple(sorted(rng.sample(["frontend", "backend", "cache", "prod", "dev", "east"], 2)))
        else:
            vals = ()
        req = LabelSelectorRequirement(key=key, operator=op, values=vals)
        return LabelSelector(match_expressions=(req,))


def generate_random_policy(rng: random.Random, ns: str, name: str, is_ingress: bool) -> PolicyVersion:
    sel = generate_random_selector(rng)
    ptypes = ("Ingress",) if is_ingress else ("Egress",)
    
    ports: list[NetworkPolicyPort] = []
    if rng.random() < 0.6:
        p_val = None if rng.random() < 0.25 else rng.choice([80, 443, 8080, 5432, 3306, 6379, 9090])
        ports.append(NetworkPolicyPort(port=p_val, protocol="TCP"))
    
    peers: list[NetworkPolicyPeer] = []
    if rng.random() < 0.75:
        has_pod_sel = rng.random() < 0.8
        has_ns_sel = rng.random() < 0.4
        p_sel = generate_random_selector(rng) if has_pod_sel else None
        ns_sel = generate_random_selector(rng) if has_ns_sel else None
        if p_sel or ns_sel:
            peers.append(NetworkPolicyPeer(pod_selector=p_sel, namespace_selector=ns_sel))
        else:
            peers.append(NetworkPolicyPeer())  # empty matches all
            
    if is_ingress:
        ing_rules = (NetworkPolicyIngressRule(ports=tuple(ports), from_peers=tuple(peers)),)
        eg_rules = ()
    else:
        ing_rules = ()
        eg_rules = (NetworkPolicyEgressRule(ports=tuple(ports), to_peers=tuple(peers)),)
        
    return PolicyVersion(
        identity=PolicyIdentity(namespace=ns, name=name),
        generation=1,
        version_id="v1",
        pod_selector=sel,
        policy_types=ptypes,
        ingress_rules=ing_rules,
        egress_rules=eg_rules,
    )


def test_independent_semantic_oracle_1000_unique_cases():
    seed = 42
    rng = random.Random(seed)
    
    namespaces = {
        "default": Namespace(name="default", labels=(("env", "prod"), ("zone", "east"))),
        "staging": Namespace(name="staging", labels=(("env", "staging"), ("zone", "west"))),
        "prod": Namespace(name="prod", labels=(("env", "prod"), ("zone", "east"))),
        "dev": Namespace(name="dev", labels=(("env", "dev"), ("zone", "west"))),
    }
    
    pods = [
        Pod(name="fe-1", namespace="default", labels=(("app", "frontend"), ("tier", "web"), ("role", "ui"))),
        Pod(name="be-1", namespace="default", labels=(("app", "backend"), ("tier", "api"), ("role", "srv"))),
        Pod(name="db-1", namespace="prod", labels=(("app", "database"), ("tier", "db"), ("role", "data"))),
        Pod(name="cache-1", namespace="staging", labels=(("app", "cache"), ("tier", "cache"))),
        Pod(name="admin-1", namespace="dev", labels=(("app", "admin"), ("tier", "mgmt"))),
        Pod(name="worker-1", namespace="prod", labels=(("app", "worker"), ("tier", "batch"))),
    ]
    
    unique_hashes: set[str] = set()
    results = []
    discrepancies = []
    
    target_count = 1000
    attempts = 0
    max_attempts = 35000
    
    while len(unique_hashes) < target_count and attempts < max_attempts:
        attempts += 1
        src_pod = rng.choice(pods)
        dst_pod = rng.choice([p for p in pods if p != src_pod])
        port = rng.choice([80, 443, 8080, 5432, 3306, 6379, 9090, 9999])
        flow = Flow(
            source_pod=src_pod.name,
            source_namespace=src_pod.namespace,
            destination_pod=dst_pod.name,
            destination_namespace=dst_pod.namespace,
            protocol="TCP",
            destination_port=port,
        )
        
        num_src_pols = rng.randint(0, 3)
        num_dst_pols = rng.randint(0, 3)
        
        src_policies = [
            generate_random_policy(rng, src_pod.namespace, f"src-pol-{i}-{attempts}", is_ingress=False)
            for i in range(num_src_pols)
        ]
        dst_policies = [
            generate_random_policy(rng, dst_pod.namespace, f"dst-pol-{i}-{attempts}", is_ingress=True)
            for i in range(num_dst_pols)
        ]
        
        # Unique representation hash
        fixture_repr = (
            f"SRC:{src_pod.namespace}/{src_pod.name}|"
            f"DST:{dst_pod.namespace}/{dst_pod.name}|PORT:{port}|"
            f"SRC_POLS:{tuple(str(p) for p in src_policies)}|"
            f"DST_POLS:{tuple(str(p) for p in dst_policies)}"
        )
        h = hashlib.sha256(fixture_repr.encode("utf-8")).hexdigest()
        if h in unique_hashes:
            continue
        unique_hashes.add(h)
        
        primary_verdict = evaluate_connectivity(
            src_policies, dst_policies, flow, src_pod, dst_pod, namespaces
        )
        oracle_verdict = IndependentSemanticOracle.evaluate_oracle_connectivity(
            src_policies, dst_policies, flow, src_pod, dst_pod, namespaces
        )
        
        if primary_verdict != oracle_verdict:
            discrepancies.append({
                "hash": h,
                "primary": primary_verdict,
                "oracle": oracle_verdict,
                "flow": str(flow),
            })
            
        results.append({
            "fixture_hash": h,
            "flow": f"{flow.source_namespace}/{flow.source_pod} -> {flow.destination_namespace}/{flow.destination_pod}:{flow.destination_port}",
            "primary_verdict": primary_verdict,
            "oracle_verdict": oracle_verdict,
            "match": primary_verdict == oracle_verdict,
        })
        
    # Write JSON report
    os.makedirs("reports/tests", exist_ok=True)
    report_data = {
        "random_seed": seed,
        "unique_fixtures_evaluated": len(unique_hashes),
        "total_discrepancies": len(discrepancies),
        "agreement_rate": (len(unique_hashes) - len(discrepancies)) / len(unique_hashes) * 100,
        "discrepancies": discrepancies,
    }
    with open("reports/tests/semantic_validation.json", "w", encoding="utf-8") as f:
        json.dump(report_data, f, indent=2)
        
    assert len(unique_hashes) >= 1000, f"Expected >=1000 unique fixtures, got {len(unique_hashes)}"
    assert len(discrepancies) == 0, f"Encountered {len(discrepancies)} semantic discrepancies!"
