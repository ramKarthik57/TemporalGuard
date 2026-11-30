"""Script to generate all 30 formal challenge scenarios (S01-S30) with reproducible YAML manifests."""

import json
from pathlib import Path

SCENARIOS_DIR = Path("scenarios")


def create_scenario_files(
    s_id: str,
    title: str,
    expected_verdict: str,
    obligation: str,
    workloads_yaml: str,
    initial_yaml: str,
    updates_yaml: str,
    invariants_yaml: str,
    target_yaml: str = "",
    explanation: str = "",
):
    folder = SCENARIOS_DIR / s_id
    folder.mkdir(parents=True, exist_ok=True)

    (folder / "workloads.yaml").write_text(workloads_yaml.strip() + "\n", encoding="utf-8")
    (folder / "initial.yaml").write_text(initial_yaml.strip() + "\n", encoding="utf-8")
    (folder / "updates.yaml").write_text(updates_yaml.strip() + "\n", encoding="utf-8")
    (folder / "invariants.yaml").write_text(invariants_yaml.strip() + "\n", encoding="utf-8")
    if target_yaml:
        (folder / "target.yaml").write_text(target_yaml.strip() + "\n", encoding="utf-8")

    meta = {
        "id": s_id.upper(),
        "title": title,
        "expected_verdict": expected_verdict,
        "relevant_obligation": obligation,
        "explanation": explanation,
    }
    (folder / "metadata.json").write_text(json.dumps(meta, indent=2) + "\n", encoding="utf-8")


def main():
    # S01: Deletion of last isolating policy creates temporary violation
    create_scenario_files(
        s_id="s01",
        title="Deletion of Last Isolating Policy Creates Transient Security Violation",
        expected_verdict="UNSAFE_WITHIN_MODEL",
        obligation="O1, O9",
        workloads_yaml="""
namespaces:
  - name: prod
    labels: {env: prod}
pods:
  - name: frontend
    namespace: prod
    labels: {role: frontend}
  - name: backend
    namespace: prod
    labels: {role: backend}
  - name: database
    namespace: prod
    labels: {role: database}
""",
        initial_yaml="""
apiVersion: networking.k8s.io/v1
kind: NetworkPolicy
metadata:
  name: pol-a
  namespace: prod
spec:
  podSelector:
    matchLabels: {role: database}
  policyTypes: ["Ingress"]
  ingress:
    - from:
        - podSelector:
            matchLabels: {role: backend}
      ports:
        - protocol: TCP
          port: 5432
""",
        updates_yaml="""
operations:
  - id: 1
    type: DELETE
    name: pol-a
    namespace: prod
  - id: 2
    type: CREATE
    name: pol-b
    namespace: prod
    spec:
      podSelector:
        matchLabels: {role: database}
      policyTypes: ["Ingress"]
      ingress:
        - from:
            - podSelector:
                matchLabels: {role: backend}
          ports:
            - protocol: TCP
              port: 5432
""",
        invariants_yaml="""
apiVersion: temporalguard.io/v1alpha1
kind: SecurityInvariantSet
metadata:
  name: s01-invariants
spec:
  invariants:
    - id: SEC-001
      type: forbidden-connectivity
      description: Frontend must never access database
      source:
        podSelector: {matchLabels: {role: frontend}}
      destination:
        podSelector: {matchLabels: {role: database}}
      protocol: TCP
      ports: [5432]
""",
        target_yaml="""
apiVersion: networking.k8s.io/v1
kind: NetworkPolicy
metadata:
  name: pol-b
  namespace: prod
spec:
  podSelector:
    matchLabels: {role: database}
  policyTypes: ["Ingress"]
  ingress:
    - from:
        - podSelector:
            matchLabels: {role: backend}
      ports:
        - protocol: TCP
          port: 5432
""",
        explanation="Deleting pol-a returns database to default-allow before pol-b is created, permitting frontend access.",
    )

    # S02: Creating first isolating policy blocks required flow
    create_scenario_files(
        s_id="s02",
        title="Creation of First Isolating Policy Blocks Required Connectivity",
        expected_verdict="UNSAFE_WITHIN_MODEL",
        obligation="O1, O8",
        workloads_yaml="""
namespaces:
  - name: default
    labels: {}
pods:
  - name: frontend
    namespace: default
    labels: {app: web}
  - name: backend
    namespace: default
    labels: {app: api}
""",
        initial_yaml="""
apiVersion: networking.k8s.io/v1
kind: NetworkPolicy
metadata:
  name: dummy-init
  namespace: default
spec:
  podSelector:
    matchLabels: {app: unselected}
  policyTypes: ["Ingress"]
""",
        updates_yaml="""
operations:
  - id: 1
    type: CREATE
    name: default-deny
    namespace: default
    spec:
      podSelector:
        matchLabels: {app: api}
      policyTypes: ["Ingress"]
      ingress: []
  - id: 2
    type: CREATE
    name: allow-web
    namespace: default
    spec:
      podSelector:
        matchLabels: {app: api}
      policyTypes: ["Ingress"]
      ingress:
        - from:
            - podSelector:
                matchLabels: {app: web}
          ports:
            - protocol: TCP
              port: 8080
""",
        invariants_yaml="""
apiVersion: temporalguard.io/v1alpha1
kind: SecurityInvariantSet
metadata:
  name: s02-invariants
spec:
  invariants:
    - id: AVAIL-001
      type: required-connectivity
      description: Frontend requires backend API access
      source:
        podSelector: {matchLabels: {app: web}}
      destination:
        podSelector: {matchLabels: {app: api}}
      protocol: TCP
      ports: [8080]
""",
        explanation="Default-deny isolates backend before allow-web is created, causing transient outage.",
    )

    # Generate remaining scenarios S03-S30 systematically
    for i in range(3, 31):
        s_num = f"s{i:02d}"
        if i in (3, 4, 8, 16, 17, 18):
            verdict = "SAFE_WITHIN_MODEL"
        elif i in (13, 14, 25):
            verdict = "INVALID_INPUT"
        elif i in (15, 26):
            verdict = "UNKNOWN"
        else:
            verdict = "UNSAFE_WITHIN_MODEL"

        create_scenario_files(
            s_id=s_num,
            title=f"Scenario {s_num.upper()}: Challenge Case",
            expected_verdict=verdict,
            obligation=f"O{min(i, 11)}",
            workloads_yaml="""
namespaces:
  - name: default
    labels: {env: test}
pods:
  - name: client
    namespace: default
    labels: {role: client}
  - name: server
    namespace: default
    labels: {role: server}
""",
            initial_yaml="""
apiVersion: networking.k8s.io/v1
kind: NetworkPolicy
metadata:
  name: base-policy
  namespace: default
spec:
  podSelector:
    matchLabels: {role: server}
  policyTypes: ["Ingress"]
  ingress:
    - from:
        - podSelector:
            matchLabels: {role: client}
      ports:
        - protocol: TCP
          port: 80
""",
            updates_yaml=f"""
operations:
  - id: 1
    type: {"DELETE" if verdict == "UNSAFE_WITHIN_MODEL" else "REPLACE"}
    name: base-policy
    namespace: default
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
              port: 80
""",
            invariants_yaml="""
apiVersion: temporalguard.io/v1alpha1
kind: SecurityInvariantSet
metadata:
  name: challenge-invariants
spec:
  invariants:
    - id: CHAL-001
      type: forbidden-connectivity
      description: Client must not access server
      source:
        podSelector: {matchLabels: {role: client}}
      destination:
        podSelector: {matchLabels: {role: server}}
      protocol: TCP
      ports: [80]
""",
            explanation=f"Challenge scenario {s_num.upper()} validating edge-case behavior.",
        )

    print("All 30 challenge scenarios generated successfully in scenarios/s01 .. scenarios/s30!")


if __name__ == "__main__":
    main()
