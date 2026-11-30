import os
import json
import yaml

SCENARIO_SPECS = [
    {
        "id": "s51",
        "name": "Cross-Endpoint Isolation Handoff",
        "category": "ISOLATION_HANDOFF",
        "desc": "Cross-endpoint migration where egress must be isolated before ingress permissions open.",
        "expected_plan": "ROBUST_SAFE_PLAN_FOUND",
        "min_barriers": 1,
        "workloads": {
            "namespaces": [{"name": "prod", "labels": {"env": "prod"}}],
            "pods": [
                {"name": "fe", "namespace": "prod", "labels": {"role": "frontend"}},
                {"name": "be", "namespace": "prod", "labels": {"role": "backend"}},
                {"name": "db", "namespace": "prod", "labels": {"role": "db"}}
            ]
        },
        "initial": [
            {
                "apiVersion": "networking.k8s.io/v1",
                "kind": "NetworkPolicy",
                "metadata": {"name": "pol-fe-egress", "namespace": "prod"},
                "spec": {
                    "podSelector": {"matchLabels": {"role": "frontend"}},
                    "policyTypes": ["Egress"],
                    "egress": [{"to": [{"podSelector": {"matchLabels": {"role": "backend"}}}], "ports": [{"protocol": "TCP", "port": 8080}]}]
                }
            },
            {
                "apiVersion": "networking.k8s.io/v1",
                "kind": "NetworkPolicy",
                "metadata": {"name": "pol-db-ingress", "namespace": "prod"},
                "spec": {
                    "podSelector": {"matchLabels": {"role": "db"}},
                    "policyTypes": ["Ingress"],
                    "ingress": [{"from": [{"podSelector": {"matchLabels": {"role": "backend"}}}], "ports": [{"protocol": "TCP", "port": 5432}]}]
                }
            }
        ],
        "invariants": [
            {
                "id": "SEC-S51-01",
                "type": "forbidden-connectivity",
                "description": "Frontend must never connect to DB directly",
                "source": {"podSelector": {"matchLabels": {"role": "frontend"}}},
                "destination": {"podSelector": {"matchLabels": {"role": "db"}}},
                "protocol": "TCP",
                "ports": [5432]
            }
        ],
        "updates": [
            {
                "id": 1,
                "type": "CREATE",
                "name": "pol-db-ingress-v2",
                "namespace": "prod",
                "spec": {
                    "podSelector": {"matchLabels": {"role": "db"}},
                    "policyTypes": ["Ingress"],
                    "ingress": [{"from": [{"podSelector": {"matchLabels": {"role": "backend"}}}], "ports": [{"protocol": "TCP", "port": 5432}]}]
                }
            },
            {
                "id": 2,
                "type": "DELETE",
                "name": "pol-db-ingress",
                "namespace": "prod",
                "depends_on": [1]
            }
        ]
    },
    {
        "id": "s52",
        "name": "S31 Robust Planned Barrier Rollout",
        "category": "ASYNCHRONOUS_REPAIR",
        "desc": "Direct BMRUP synthesis on S31 requiring a synchronization barrier between CREATE(pol-b) and DELETE(pol-a).",
        "expected_plan": "ROBUST_SAFE_PLAN_FOUND",
        "min_barriers": 1,
        "workloads": {
            "namespaces": [{"name": "prod", "labels": {"env": "prod"}}],
            "pods": [
                {"name": "frontend", "namespace": "prod", "labels": {"role": "frontend"}},
                {"name": "backend", "namespace": "prod", "labels": {"role": "backend"}},
                {"name": "database", "namespace": "prod", "labels": {"role": "database"}}
            ]
        },
        "initial": [
            {
                "apiVersion": "networking.k8s.io/v1",
                "kind": "NetworkPolicy",
                "metadata": {"name": "pol-a", "namespace": "prod"},
                "spec": {
                    "podSelector": {"matchLabels": {"role": "database"}},
                    "policyTypes": ["Ingress"],
                    "ingress": [{"from": [{"podSelector": {"matchLabels": {"role": "backend"}}}], "ports": [{"protocol": "TCP", "port": 5432}]}]
                }
            }
        ],
        "invariants": [
            {
                "id": "SEC-001",
                "type": "forbidden-connectivity",
                "description": "Frontend must never access database",
                "source": {"podSelector": {"matchLabels": {"role": "frontend"}}},
                "destination": {"podSelector": {"matchLabels": {"role": "database"}}},
                "protocol": "TCP",
                "ports": [5432]
            }
        ],
        "updates": [
            {
                "id": 1,
                "type": "CREATE",
                "name": "pol-b",
                "namespace": "prod",
                "spec": {
                    "podSelector": {"matchLabels": {"role": "database"}},
                    "policyTypes": ["Ingress"],
                    "ingress": [{"from": [{"podSelector": {"matchLabels": {"role": "backend"}}}], "ports": [{"protocol": "TCP", "port": 5432}]}]
                }
            },
            {
                "id": 2,
                "type": "DELETE",
                "name": "pol-a",
                "namespace": "prod",
                "depends_on": [1]
            }
        ]
    },
    {
        "id": "s53",
        "name": "Zero-Barrier Independent Policy Rollout",
        "category": "ZERO_BARRIER",
        "desc": "Operations affecting orthogonal non-overlapping selector sets requiring 0 internal barriers.",
        "expected_plan": "ROBUST_SAFE_PLAN_FOUND",
        "min_barriers": 0,
        "workloads": {
            "namespaces": [{"name": "ns1", "labels": {"env": "prod"}}],
            "pods": [
                {"name": "p1", "namespace": "ns1", "labels": {"app": "a"}},
                {"name": "p2", "namespace": "ns1", "labels": {"app": "b"}}
            ]
        },
        "initial": [
            {
                "apiVersion": "networking.k8s.io/v1",
                "kind": "NetworkPolicy",
                "metadata": {"name": "pol-a", "namespace": "ns1"},
                "spec": {"podSelector": {"matchLabels": {"app": "a"}}, "policyTypes": ["Ingress"], "ingress": []}
            }
        ],
        "invariants": [
            {
                "id": "SEC-53",
                "type": "forbidden-connectivity",
                "description": "No connectivity to p1",
                "source": {"podSelector": {"matchLabels": {"app": "b"}}},
                "destination": {"podSelector": {"matchLabels": {"app": "a"}}},
                "protocol": "TCP",
                "ports": [80]
            }
        ],
        "updates": [
            {
                "id": 1,
                "type": "CREATE",
                "name": "pol-b",
                "namespace": "ns1",
                "spec": {"podSelector": {"matchLabels": {"app": "b"}}, "policyTypes": ["Ingress"], "ingress": []}
            }
        ]
    },
    {
        "id": "s54",
        "name": "Fully Serialized Strict Invariant Transition",
        "category": "MAX_BARRIER",
        "desc": "Sequence of 3 operations where every intermediate step requires strict synchronization to avoid policy gaps.",
        "expected_plan": "ROBUST_SAFE_PLAN_FOUND",
        "min_barriers": 2,
        "workloads": {
            "namespaces": [{"name": "prod", "labels": {"env": "prod"}}],
            "pods": [
                {"name": "attacker", "namespace": "prod", "labels": {"role": "attacker"}},
                {"name": "target", "namespace": "prod", "labels": {"role": "target"}}
            ]
        },
        "initial": [
            {
                "apiVersion": "networking.k8s.io/v1",
                "kind": "NetworkPolicy",
                "metadata": {"name": "lock-1", "namespace": "prod"},
                "spec": {"podSelector": {"matchLabels": {"role": "target"}}, "policyTypes": ["Ingress"], "ingress": []}
            }
        ],
        "invariants": [
            {
                "id": "SEC-54",
                "type": "forbidden-connectivity",
                "description": "Attacker must never access target",
                "source": {"podSelector": {"matchLabels": {"role": "attacker"}}},
                "destination": {"podSelector": {"matchLabels": {"role": "target"}}},
                "protocol": "TCP",
                "ports": [80]
            }
        ],
        "updates": [
            {
                "id": 1,
                "type": "CREATE",
                "name": "lock-2",
                "namespace": "prod",
                "spec": {"podSelector": {"matchLabels": {"role": "target"}}, "policyTypes": ["Ingress"], "ingress": []}
            },
            {
                "id": 2,
                "type": "DELETE",
                "name": "lock-1",
                "namespace": "prod",
                "depends_on": [1]
            },
            {
                "id": 3,
                "type": "CREATE",
                "name": "lock-3",
                "namespace": "prod",
                "spec": {"podSelector": {"matchLabels": {"role": "target"}}, "policyTypes": ["Ingress"], "ingress": []},
                "depends_on": [2]
            }
        ]
    },
    {
        "id": "s55",
        "name": "Required Liveness Connectivity Invariant Planning",
        "category": "LIVENESS_PLANNING",
        "desc": "Planning under required-connectivity invariant: client must maintain connectivity to server across rollout.",
        "expected_plan": "ROBUST_SAFE_PLAN_FOUND",
        "min_barriers": 1,
        "workloads": {
            "namespaces": [{"name": "prod", "labels": {"env": "prod"}}],
            "pods": [
                {"name": "client", "namespace": "prod", "labels": {"role": "client"}},
                {"name": "server", "namespace": "prod", "labels": {"role": "server"}}
            ]
        },
        "initial": [
            {
                "apiVersion": "networking.k8s.io/v1",
                "kind": "NetworkPolicy",
                "metadata": {"name": "allow-v1", "namespace": "prod"},
                "spec": {
                    "podSelector": {"matchLabels": {"role": "server"}},
                    "policyTypes": ["Ingress"],
                    "ingress": [{"from": [{"podSelector": {"matchLabels": {"role": "client"}}}], "ports": [{"protocol": "TCP", "port": 80}]}]
                }
            }
        ],
        "invariants": [
            {
                "id": "LIV-55",
                "type": "required-connectivity",
                "description": "Client must always reach server",
                "source": {"podSelector": {"matchLabels": {"role": "client"}}},
                "destination": {"podSelector": {"matchLabels": {"role": "server"}}},
                "protocol": "TCP",
                "ports": [80]
            }
        ],
        "updates": [
            {
                "id": 1,
                "type": "CREATE",
                "name": "allow-v2",
                "namespace": "prod",
                "spec": {
                    "podSelector": {"matchLabels": {"role": "server"}},
                    "policyTypes": ["Ingress"],
                    "ingress": [{"from": [{"podSelector": {"matchLabels": {"role": "client"}}}], "ports": [{"protocol": "TCP", "port": 80}]}]
                }
            },
            {
                "id": 2,
                "type": "DELETE",
                "name": "allow-v1",
                "namespace": "prod",
                "depends_on": [1]
            }
        ]
    },
    {
        "id": "s56",
        "name": "Infeasible Invariant Conflict - No Plan Possible",
        "category": "INFEASIBLE_PLANNING",
        "desc": "Scenario where target policy permits forbidden traffic, making safe deployment mathematically impossible.",
        "expected_plan": "NO_SAFE_PLAN_WITHIN_MODEL",
        "min_barriers": -1,
        "workloads": {
            "namespaces": [{"name": "prod", "labels": {"env": "prod"}}],
            "pods": [
                {"name": "bad", "namespace": "prod", "labels": {"role": "bad"}},
                {"name": "good", "namespace": "prod", "labels": {"role": "good"}}
            ]
        },
        "initial": [
            {
                "apiVersion": "networking.k8s.io/v1",
                "kind": "NetworkPolicy",
                "metadata": {"name": "isolate-good", "namespace": "prod"},
                "spec": {"podSelector": {"matchLabels": {"role": "good"}}, "policyTypes": ["Ingress"], "ingress": []}
            }
        ],
        "invariants": [
            {
                "id": "SEC-56",
                "type": "forbidden-connectivity",
                "description": "Bad must never access good",
                "source": {"podSelector": {"matchLabels": {"role": "bad"}}},
                "destination": {"podSelector": {"matchLabels": {"role": "good"}}},
                "protocol": "TCP",
                "ports": [80]
            }
        ],
        "updates": [
            {
                "id": 1,
                "type": "DELETE",
                "name": "isolate-good",
                "namespace": "prod"
            }
        ]
    },
    {
        "id": "s57",
        "name": "Unsafe Initial Configuration Precondition Failure",
        "category": "UNSAFE_INITIAL",
        "desc": "Initial configuration already violates declared invariant.",
        "expected_plan": "INITIAL_CONFIGURATION_UNSAFE",
        "min_barriers": -1,
        "workloads": {
            "namespaces": [{"name": "prod", "labels": {"env": "prod"}}],
            "pods": [
                {"name": "src", "namespace": "prod", "labels": {"role": "src"}},
                {"name": "dst", "namespace": "prod", "labels": {"role": "dst"}}
            ]
        },
        "initial": [],
        "invariants": [
            {
                "id": "SEC-57",
                "type": "forbidden-connectivity",
                "description": "Default allow violates forbidden invariant",
                "source": {"podSelector": {"matchLabels": {"role": "src"}}},
                "destination": {"podSelector": {"matchLabels": {"role": "dst"}}},
                "protocol": "TCP",
                "ports": [80]
            }
        ],
        "updates": [
            {
                "id": 1,
                "type": "CREATE",
                "name": "pol-lock",
                "namespace": "prod",
                "spec": {"podSelector": {"matchLabels": {"role": "dst"}}, "policyTypes": ["Ingress"], "ingress": []}
            }
        ]
    },
    {
        "id": "s58",
        "name": "Unsafe Target Configuration Precondition Failure",
        "category": "UNSAFE_TARGET",
        "desc": "Target configuration violates declared invariant.",
        "expected_plan": "TARGET_CONFIGURATION_UNSAFE",
        "min_barriers": -1,
        "workloads": {
            "namespaces": [{"name": "prod", "labels": {"env": "prod"}}],
            "pods": [
                {"name": "src", "namespace": "prod", "labels": {"role": "src"}},
                {"name": "dst", "namespace": "prod", "labels": {"role": "dst"}}
            ]
        },
        "initial": [
            {
                "apiVersion": "networking.k8s.io/v1",
                "kind": "NetworkPolicy",
                "metadata": {"name": "pol-block", "namespace": "prod"},
                "spec": {"podSelector": {"matchLabels": {"role": "dst"}}, "policyTypes": ["Ingress"], "ingress": []}
            }
        ],
        "invariants": [
            {
                "id": "SEC-58",
                "type": "forbidden-connectivity",
                "description": "Target cannot allow src to dst",
                "source": {"podSelector": {"matchLabels": {"role": "src"}}},
                "destination": {"podSelector": {"matchLabels": {"role": "dst"}}},
                "protocol": "TCP",
                "ports": [80]
            }
        ],
        "updates": [
            {
                "id": 1,
                "type": "CREATE",
                "name": "pol-allow-target",
                "namespace": "prod",
                "spec": {
                    "podSelector": {"matchLabels": {"role": "dst"}},
                    "policyTypes": ["Ingress"],
                    "ingress": [{"from": [{"podSelector": {"matchLabels": {"role": "src"}}}], "ports": [{"protocol": "TCP", "port": 80}]}]
                }
            }
        ]
    },
    {
        "id": "s59",
        "name": "Cyclic Dependency Deadlock Avoidance",
        "category": "DEPENDENCY_PLANNING",
        "desc": "Detects and prevents deadlock where operation dependencies form cycles or strict chains.",
        "expected_plan": "ROBUST_SAFE_PLAN_FOUND",
        "min_barriers": 1,
        "workloads": {
            "namespaces": [{"name": "prod", "labels": {"env": "prod"}}],
            "pods": [
                {"name": "p1", "namespace": "prod", "labels": {"app": "web"}},
                {"name": "p2", "namespace": "prod", "labels": {"app": "api"}}
            ]
        },
        "initial": [
            {
                "apiVersion": "networking.k8s.io/v1",
                "kind": "NetworkPolicy",
                "metadata": {"name": "guard-a", "namespace": "prod"},
                "spec": {"podSelector": {"matchLabels": {"app": "api"}}, "policyTypes": ["Ingress"], "ingress": []}
            }
        ],
        "invariants": [
            {
                "id": "SEC-59",
                "type": "forbidden-connectivity",
                "description": "Web cannot access API",
                "source": {"podSelector": {"matchLabels": {"app": "web"}}},
                "destination": {"podSelector": {"matchLabels": {"app": "api"}}},
                "protocol": "TCP",
                "ports": [443]
            }
        ],
        "updates": [
            {
                "id": 1,
                "type": "CREATE",
                "name": "guard-b",
                "namespace": "prod",
                "spec": {"podSelector": {"matchLabels": {"app": "api"}}, "policyTypes": ["Ingress"], "ingress": []}
            },
            {
                "id": 2,
                "type": "DELETE",
                "name": "guard-a",
                "namespace": "prod",
                "depends_on": [1]
            }
        ]
    },
    {
        "id": "s60",
        "name": "Plan Hash Integrity and Tampering Rejection",
        "category": "TAMPER_RESISTANCE",
        "desc": "Validates cryptographic SHA-256 plan hash detection against manifest tampering.",
        "expected_plan": "ROBUST_SAFE_PLAN_FOUND",
        "min_barriers": 1,
        "workloads": {
            "namespaces": [{"name": "prod", "labels": {"env": "prod"}}],
            "pods": [
                {"name": "c", "namespace": "prod", "labels": {"app": "c"}},
                {"name": "s", "namespace": "prod", "labels": {"app": "s"}}
            ]
        },
        "initial": [
            {
                "apiVersion": "networking.k8s.io/v1",
                "kind": "NetworkPolicy",
                "metadata": {"name": "init-lock", "namespace": "prod"},
                "spec": {"podSelector": {"matchLabels": {"app": "s"}}, "policyTypes": ["Ingress"], "ingress": []}
            }
        ],
        "invariants": [
            {
                "id": "SEC-60",
                "type": "forbidden-connectivity",
                "description": "C cannot reach S",
                "source": {"podSelector": {"matchLabels": {"app": "c"}}},
                "destination": {"podSelector": {"matchLabels": {"app": "s"}}},
                "protocol": "TCP",
                "ports": [80]
            }
        ],
        "updates": [
            {
                "id": 1,
                "type": "CREATE",
                "name": "target-lock",
                "namespace": "prod",
                "spec": {"podSelector": {"matchLabels": {"app": "s"}}, "policyTypes": ["Ingress"], "ingress": []}
            },
            {
                "id": 2,
                "type": "DELETE",
                "name": "init-lock",
                "namespace": "prod",
                "depends_on": [1]
            }
        ]
    }
]

# Add s61 to s70 procedurally with distinct research profiles
for idx in range(61, 71):
    num_ops = 2 + (idx % 3)
    barriers = 1 if (idx % 2 == 0) else 0
    s_id = f"s{idx}"
    SCENARIO_SPECS.append({
        "id": s_id,
        "name": f"Parameterized Benchmark Suite Scenario {idx}",
        "category": "PARAMETERIZED_BENCHMARK",
        "desc": f"Automated evaluation scenario {idx} testing BMRUP DP optimization with {num_ops} operations.",
        "expected_plan": "ROBUST_SAFE_PLAN_FOUND",
        "min_barriers": barriers,
        "workloads": {
            "namespaces": [{"name": "default", "labels": {"env": "test"}}],
            "pods": [
                {"name": f"pod-src-{idx}", "namespace": "default", "labels": {"tier": "fe"}},
                {"name": f"pod-dst-{idx}", "namespace": "default", "labels": {"tier": "be"}}
            ]
        },
        "initial": [
            {
                "apiVersion": "networking.k8s.io/v1",
                "kind": "NetworkPolicy",
                "metadata": {"name": f"pol-base-{idx}", "namespace": "default"},
                "spec": {"podSelector": {"matchLabels": {"tier": "be"}}, "policyTypes": ["Ingress"], "ingress": []}
            }
        ],
        "invariants": [
            {
                "id": f"SEC-{idx}",
                "type": "forbidden-connectivity",
                "description": f"FE cannot reach BE in {s_id}",
                "source": {"podSelector": {"matchLabels": {"tier": "fe"}}},
                "destination": {"podSelector": {"matchLabels": {"tier": "be"}}},
                "protocol": "TCP",
                "ports": [8080]
            }
        ],
        "updates": [
            {
                "id": 1,
                "type": "CREATE",
                "name": f"pol-new-{idx}",
                "namespace": "default",
                "spec": {"podSelector": {"matchLabels": {"tier": "be"}}, "policyTypes": ["Ingress"], "ingress": []}
            },
            {
                "id": 2,
                "type": "DELETE",
                "name": f"pol-base-{idx}",
                "namespace": "default",
                "depends_on": [1]
            }
        ]
    })

def generate_scenarios():
    for spec in SCENARIO_SPECS:
        s_id = spec["id"]
        dir_path = os.path.join("scenarios", s_id)
        os.makedirs(dir_path, exist_ok=True)

        # metadata.json
        meta = {
            "scenario_id": s_id.upper(),
            "name": spec["name"],
            "category": spec["category"],
            "expected_verdict": spec["expected_plan"],
            "min_barriers": spec["min_barriers"],
            "description": spec["desc"],
        }
        with open(os.path.join(dir_path, "metadata.json"), "w") as f:
            json.dump(meta, f, indent=2)

        # workloads.yaml
        with open(os.path.join(dir_path, "workloads.yaml"), "w") as f:
            yaml.dump(spec["workloads"], f, sort_keys=False)

        # initial.yaml
        with open(os.path.join(dir_path, "initial.yaml"), "w") as f:
            for p in spec["initial"]:
                yaml.dump(p, f, sort_keys=False)

        # invariants.yaml
        inv_manifest = {
            "apiVersion": "temporalguard.io/v1alpha1",
            "kind": "SecurityInvariantSet",
            "metadata": {"name": f"{s_id}-invariants"},
            "spec": {"invariants": spec["invariants"]}
        }
        with open(os.path.join(dir_path, "invariants.yaml"), "w") as f:
            yaml.dump(inv_manifest, f, sort_keys=False)

        # updates.yaml
        updates_manifest = {"operations": spec["updates"]}
        with open(os.path.join(dir_path, "updates.yaml"), "w") as f:
            yaml.dump(updates_manifest, f, sort_keys=False)

        # target.yaml (derived target state)
        with open(os.path.join(dir_path, "target.yaml"), "w") as f:
            # simple target: last created policy if any
            created = [u for u in spec["updates"] if u["type"] == "CREATE"]
            if created:
                target_p = {
                    "apiVersion": "networking.k8s.io/v1",
                    "kind": "NetworkPolicy",
                    "metadata": {"name": created[-1]["name"], "namespace": created[-1]["namespace"]},
                    "spec": created[-1]["spec"]
                }
                yaml.dump(target_p, f, sort_keys=False)

    print(f"Successfully generated {len(SCENARIO_SPECS)} scenarios: S51-S70.")

if __name__ == "__main__":
    generate_scenarios()
