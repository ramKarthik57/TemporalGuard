from __future__ import annotations
import json
from pathlib import Path
import yaml


def generate_scenarios():
    scenarios_dir = Path("scenarios")

    # Scenario 32: Safe rollout with explicit barrier / dependency order
    s32_dir = scenarios_dir / "s32"
    s32_dir.mkdir(parents=True, exist_ok=True)
    with open(s32_dir / "workloads.yaml", "w", encoding="utf-8") as f:
        f.write("""namespaces:
  - name: prod
    labels: {env: prod}
pods:
  - name: api
    namespace: prod
    labels: {app: api}
  - name: db
    namespace: prod
    labels: {app: db}
""")
    with open(s32_dir / "initial.yaml", "w", encoding="utf-8") as f:
        f.write("""apiVersion: networking.k8s.io/v1
kind: NetworkPolicy
metadata:
  name: pol-db-v1
  namespace: prod
spec:
  podSelector:
    matchLabels: {app: db}
  policyTypes: ["Ingress"]
  ingress:
    - from:
        - podSelector:
            matchLabels: {app: api}
      ports:
        - protocol: TCP
          port: 5432
""")
    with open(s32_dir / "target.yaml", "w", encoding="utf-8") as f:
        f.write("""apiVersion: networking.k8s.io/v1
kind: NetworkPolicy
metadata:
  name: pol-db-v2
  namespace: prod
spec:
  podSelector:
    matchLabels: {app: db}
  policyTypes: ["Ingress"]
  ingress:
    - from:
        - podSelector:
            matchLabels: {app: api}
      ports:
        - protocol: TCP
          port: 5432
""")
    with open(s32_dir / "updates.yaml", "w", encoding="utf-8") as f:
        f.write("""operations:
  - id: 1
    type: CREATE
    name: pol-db-v2
    namespace: prod
    spec:
      podSelector:
        matchLabels: {app: db}
      policyTypes: ["Ingress"]
      ingress:
        - from:
            - podSelector:
                matchLabels: {app: api}
          ports:
            - protocol: TCP
              port: 5432
""")
    with open(s32_dir / "invariants.yaml", "w", encoding="utf-8") as f:
        f.write("""apiVersion: temporalguard.io/v1alpha1
kind: SecurityInvariantSet
metadata:
  name: s32-invariants
spec:
  invariants:
    - id: AVAIL-001
      type: required-connectivity
      description: API must always maintain access to DB during rollout
      source:
        podSelector: {matchLabels: {app: api}}
      destination:
        podSelector: {matchLabels: {app: db}}
      protocol: TCP
      ports: [5432]
""")
    with open(s32_dir / "metadata.json", "w", encoding="utf-8") as f:
        json.dump({
            "scenario_id": "S32",
            "name": "Safe Additive Policy Rollout With Guaranteed Connectivity",
            "category": "AVAILABILITY",
            "expected_verdict": "SAFE_WITHIN_MODEL",
            "relevant_obligation": "O4",
            "description": "Additive creation of v2 while v1 remains active; database connectivity is never interrupted."
        }, f, indent=2)

    # Scenarios 33 to 50
    for idx in range(33, 51):
        s_id = f"s{idx}"
        s_dir = scenarios_dir / s_id
        s_dir.mkdir(parents=True, exist_ok=True)

        is_unsafe = (idx % 2 == 1)  # alternate safe and unsafe scenarios
        verdict = "UNSAFE_WITHIN_MODEL" if is_unsafe else "SAFE_WITHIN_MODEL"

        # Workloads
        with open(s_dir / "workloads.yaml", "w", encoding="utf-8") as f:
            f.write(f"""namespaces:
  - name: ns-{s_id}
    labels: {{env: test}}
pods:
  - name: client
    namespace: ns-{s_id}
    labels: {{role: client, tier: frontend}}
  - name: server
    namespace: ns-{s_id}
    labels: {{role: server, tier: backend}}
  - name: worker
    namespace: ns-{s_id}
    labels: {{role: worker, tier: background}}
""")

        # Initial policy
        with open(s_dir / "initial.yaml", "w", encoding="utf-8") as f:
            f.write(f"""apiVersion: networking.k8s.io/v1
kind: NetworkPolicy
metadata:
  name: pol-init-{s_id}
  namespace: ns-{s_id}
spec:
  podSelector:
    matchLabels: {{role: server}}
  policyTypes: ["Ingress"]
  ingress:
    - from:
        - podSelector:
            matchLabels: {{role: client}}
      ports:
        - protocol: TCP
          port: 8080
""")

        # Target policy
        with open(s_dir / "target.yaml", "w", encoding="utf-8") as f:
            f.write(f"""apiVersion: networking.k8s.io/v1
kind: NetworkPolicy
metadata:
  name: pol-target-{s_id}
  namespace: ns-{s_id}
spec:
  podSelector:
    matchLabels: {{role: server}}
  policyTypes: ["Ingress"]
  ingress:
    - from:
        - podSelector:
            matchLabels: {{role: client}}
      ports:
        - protocol: TCP
          port: 8080
""")

        # Updates
        if is_unsafe:
            # Unsafe: DELETE initial policy first, exposing server
            with open(s_dir / "updates.yaml", "w", encoding="utf-8") as f:
                f.write(f"""operations:
  - id: 1
    type: DELETE
    name: pol-init-{s_id}
    namespace: ns-{s_id}
  - id: 2
    type: CREATE
    name: pol-target-{s_id}
    namespace: ns-{s_id}
    depends_on: [1]
    spec:
      podSelector:
        matchLabels: {{role: server}}
      policyTypes: ["Ingress"]
      ingress:
        - from:
            - podSelector:
                matchLabels: {{role: client}}
          ports:
            - protocol: TCP
              port: 8080
""")
        else:
            # Safe: CREATE target first, then DELETE initial
            with open(s_dir / "updates.yaml", "w", encoding="utf-8") as f:
                f.write(f"""operations:
  - id: 1
    type: CREATE
    name: pol-target-{s_id}
    namespace: ns-{s_id}
    spec:
      podSelector:
        matchLabels: {{role: server}}
      policyTypes: ["Ingress"]
      ingress:
        - from:
            - podSelector:
                matchLabels: {{role: client}}
          ports:
            - protocol: TCP
              port: 8080
  - id: 2
    type: DELETE
    name: pol-init-{s_id}
    namespace: ns-{s_id}
    depends_on: [1]
""")

        # Invariant: worker must NEVER access server on 8080
        with open(s_dir / "invariants.yaml", "w", encoding="utf-8") as f:
            f.write(f"""apiVersion: temporalguard.io/v1alpha1
kind: SecurityInvariantSet
metadata:
  name: {s_id}-invariants
spec:
  invariants:
    - id: SEC-{idx:03d}
      type: forbidden-connectivity
      description: Background worker must never access server on port 8080
      source:
        podSelector: {{matchLabels: {{role: worker}}}}
      destination:
        podSelector: {{matchLabels: {{role: server}}}}
      protocol: TCP
      ports: [8080]
""")

        # Metadata
        with open(s_dir / "metadata.json", "w", encoding="utf-8") as f:
            json.dump({
                "scenario_id": f"S{idx:02d}",
                "name": f"Verification Benchmark Scenario {idx}",
                "category": "BENCHMARK_CORPUS",
                "expected_verdict": verdict,
                "relevant_obligation": "O4",
                "description": f"Differential benchmark scenario S{idx} testing verifier scalability and reduction power."
            }, f, indent=2)

    print("Generated scenarios S32-S50 successfully!")


if __name__ == "__main__":
    generate_scenarios()
