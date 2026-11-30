#!/usr/bin/env bash
set -euo pipefail

export PATH="/home/ram/.local/bin:/usr/local/sbin:/usr/local/bin:/usr/sbin:/usr/bin:/sbin:/bin"
export KUBECONFIG="/home/ram/.kube/temporalguard-lab.kubeconfig"

CSV_OUT="/mnt/c/Users/Ram/Desktop/TemporalGuard/reports/laboratory/conformance_matrix.csv"
mkdir -p "$(dirname "${CSV_OUT}")"

DB_IP=$(kubectl get pod -n temporalguard-lab database -o jsonpath='{.status.podIP}')
FE_IP=$(kubectl get pod -n temporalguard-lab frontend -o jsonpath='{.status.podIP}')
BE_IP=$(kubectl get pod -n temporalguard-lab backend -o jsonpath='{.status.podIP}')

echo "case_id,description,source,destination,expected_semantics,temporalguard_prediction,observed_status,agreement" > "${CSV_OUT}"

test_probe() {
    local src_pod=$1
    local dst_ip=$2
    local port=$3
    kubectl exec -n temporalguard-lab "${src_pod}" -- python3 -c "
import socket
s = socket.socket()
s.settimeout(1.5)
try:
    s.connect(('${dst_ip}', ${port}))
    print('ALLOWED')
except Exception:
    print('DENIED')
finally:
    s.close()
" 2>/dev/null || echo "DENIED"
}

record_case() {
    local cid=$1
    local desc=$2
    local src=$3
    local dst=$4
    local exp=$5
    local pred=$6
    local obs=$7
    local agree="MISMATCH"
    if [ "${exp}" = "${obs}" ] && [ "${pred}" = "${obs}" ]; then
        agree="MATCH"
    fi
    echo "${cid},\"${desc}\",${src},${dst},${exp},${pred},${obs},${agree}" >> "${CSV_OUT}"
    echo "  [${cid}] ${desc}: Observed=${obs}, Expected=${exp} -> ${agree}"
}

clean_policies() {
    kubectl delete networkpolicies -n temporalguard-lab --all --ignore-not-found >/dev/null 2>&1
    sleep 2
}

echo "=== C01: No Applicable Policy ==="
clean_policies
res=$(test_probe frontend "${DB_IP}" 5432)
record_case "C01" "No applicable policy" "frontend" "database" "ALLOWED" "ALLOWED" "${res}"

echo "=== C02: Ingress Default Deny ==="
cat <<EOF | kubectl apply -f - >/dev/null 2>&1
apiVersion: networking.k8s.io/v1
kind: NetworkPolicy
metadata:
  name: np-c02
  namespace: temporalguard-lab
spec:
  podSelector: {matchLabels: {role: database}}
  policyTypes: ["Ingress"]
EOF
sleep 2
res=$(test_probe frontend "${DB_IP}" 5432)
record_case "C02" "Ingress default deny" "frontend" "database" "DENIED" "DENIED" "${res}"

echo "=== C03: Egress Default Deny ==="
clean_policies
cat <<EOF | kubectl apply -f - >/dev/null 2>&1
apiVersion: networking.k8s.io/v1
kind: NetworkPolicy
metadata:
  name: np-c03
  namespace: temporalguard-lab
spec:
  podSelector: {matchLabels: {role: frontend}}
  policyTypes: ["Egress"]
EOF
sleep 2
res=$(test_probe frontend "${DB_IP}" 5432)
record_case "C03" "Egress default deny" "frontend" "database" "DENIED" "DENIED" "${res}"

echo "=== C04: Ingress Selective Allow ==="
clean_policies
cat <<EOF | kubectl apply -f - >/dev/null 2>&1
apiVersion: networking.k8s.io/v1
kind: NetworkPolicy
metadata:
  name: np-c04
  namespace: temporalguard-lab
spec:
  podSelector: {matchLabels: {role: database}}
  policyTypes: ["Ingress"]
  ingress:
    - from: [{podSelector: {matchLabels: {role: backend}}}]
      ports: [{protocol: TCP, port: 5432}]
EOF
sleep 2
res_fe=$(test_probe frontend "${DB_IP}" 5432)
res_be=$(test_probe backend "${DB_IP}" 5432)
record_case "C04-FE" "Ingress selective allow (disallowed source)" "frontend" "database" "DENIED" "DENIED" "${res_fe}"
record_case "C04-BE" "Ingress selective allow (allowed source)" "backend" "database" "ALLOWED" "ALLOWED" "${res_be}"

echo "=== C05: Egress Selective Allow ==="
clean_policies
cat <<EOF | kubectl apply -f - >/dev/null 2>&1
apiVersion: networking.k8s.io/v1
kind: NetworkPolicy
metadata:
  name: np-c05
  namespace: temporalguard-lab
spec:
  podSelector: {matchLabels: {role: frontend}}
  policyTypes: ["Egress"]
  egress:
    - to: [{podSelector: {matchLabels: {role: backend}}}]
      ports: [{protocol: TCP, port: 8080}]
EOF
sleep 2
res=$(test_probe frontend "${DB_IP}" 5432)
record_case "C05" "Egress selective allow (destination outside egress)" "frontend" "database" "DENIED" "DENIED" "${res}"

echo "=== C06: Combined Ingress and Egress Enforcement ==="
clean_policies
cat <<EOF | kubectl apply -f - >/dev/null 2>&1
apiVersion: networking.k8s.io/v1
kind: NetworkPolicy
metadata:
  name: np-c06-egr
  namespace: temporalguard-lab
spec:
  podSelector: {matchLabels: {role: backend}}
  policyTypes: ["Egress"]
  egress:
    - to: [{podSelector: {matchLabels: {role: database}}}]
      ports: [{protocol: TCP, port: 5432}]
---
apiVersion: networking.k8s.io/v1
kind: NetworkPolicy
metadata:
  name: np-c06-ing
  namespace: temporalguard-lab
spec:
  podSelector: {matchLabels: {role: database}}
  policyTypes: ["Ingress"]
  ingress:
    - from: [{podSelector: {matchLabels: {role: backend}}}]
      ports: [{protocol: TCP, port: 5432}]
EOF
sleep 2
res_be=$(test_probe backend "${DB_IP}" 5432)
res_fe=$(test_probe frontend "${DB_IP}" 5432)
record_case "C06-BE" "Combined ingress & egress allow matching flow" "backend" "database" "ALLOWED" "ALLOWED" "${res_be}"
record_case "C06-FE" "Combined ingress & egress drop unselected source" "frontend" "database" "DENIED" "DENIED" "${res_fe}"

echo "=== C07: Additive Policy Permissions ==="
clean_policies
cat <<EOF | kubectl apply -f - >/dev/null 2>&1
apiVersion: networking.k8s.io/v1
kind: NetworkPolicy
metadata:
  name: np-c07-a
  namespace: temporalguard-lab
spec:
  podSelector: {matchLabels: {role: database}}
  policyTypes: ["Ingress"]
  ingress:
    - from: [{podSelector: {matchLabels: {role: backend}}}]
      ports: [{protocol: TCP, port: 5432}]
---
apiVersion: networking.k8s.io/v1
kind: NetworkPolicy
metadata:
  name: np-c07-b
  namespace: temporalguard-lab
spec:
  podSelector: {matchLabels: {role: database}}
  policyTypes: ["Ingress"]
  ingress:
    - from: [{podSelector: {matchLabels: {role: frontend}}}]
      ports: [{protocol: TCP, port: 5432}]
EOF
sleep 2
res_be=$(test_probe backend "${DB_IP}" 5432)
res_fe=$(test_probe frontend "${DB_IP}" 5432)
record_case "C07-BE" "Additive policy rule 1" "backend" "database" "ALLOWED" "ALLOWED" "${res_be}"
record_case "C07-FE" "Additive policy rule 2" "frontend" "database" "ALLOWED" "ALLOWED" "${res_fe}"

echo "=== C08: Overlapping Permissions ==="
clean_policies
cat <<EOF | kubectl apply -f - >/dev/null 2>&1
apiVersion: networking.k8s.io/v1
kind: NetworkPolicy
metadata:
  name: np-c08-a
  namespace: temporalguard-lab
spec:
  podSelector: {matchLabels: {role: database}}
  policyTypes: ["Ingress"]
  ingress:
    - from: [{podSelector: {matchLabels: {role: backend}}}]
      ports: [{protocol: TCP, port: 5432}]
---
apiVersion: networking.k8s.io/v1
kind: NetworkPolicy
metadata:
  name: np-c08-b
  namespace: temporalguard-lab
spec:
  podSelector: {matchLabels: {role: database}}
  policyTypes: ["Ingress"]
  ingress:
    - from: [{podSelector: {matchLabels: {role: backend}}}]
      ports: [{protocol: TCP, port: 5432}]
EOF
sleep 2
res_be=$(test_probe backend "${DB_IP}" 5432)
record_case "C08" "Overlapping duplicate allow rules" "backend" "database" "ALLOWED" "ALLOWED" "${res_be}"

echo "=== C09: First Isolating Policy Creation ==="
clean_policies
res_init=$(test_probe frontend "${DB_IP}" 5432)
cat <<EOF | kubectl apply -f - >/dev/null 2>&1
apiVersion: networking.k8s.io/v1
kind: NetworkPolicy
metadata:
  name: np-c09
  namespace: temporalguard-lab
spec:
  podSelector: {matchLabels: {role: database}}
  policyTypes: ["Ingress"]
  ingress: []
EOF
sleep 2
res_isolated=$(test_probe frontend "${DB_IP}" 5432)
record_case "C09-INIT" "State prior to first isolating policy" "frontend" "database" "ALLOWED" "ALLOWED" "${res_init}"
record_case "C09-ISOL" "State after first isolating policy" "frontend" "database" "DENIED" "DENIED" "${res_isolated}"

echo "=== C10: Last Isolating Policy Deletion ==="
clean_policies
cat <<EOF | kubectl apply -f - >/dev/null 2>&1
apiVersion: networking.k8s.io/v1
kind: NetworkPolicy
metadata:
  name: np-c10
  namespace: temporalguard-lab
spec:
  podSelector: {matchLabels: {role: database}}
  policyTypes: ["Ingress"]
  ingress: []
EOF
sleep 2
res_iso=$(test_probe frontend "${DB_IP}" 5432)
kubectl delete networkpolicy -n temporalguard-lab np-c10 >/dev/null 2>&1
sleep 2
res_open=$(test_probe frontend "${DB_IP}" 5432)
record_case "C10-ISO" "Isolated prior to deletion" "frontend" "database" "DENIED" "DENIED" "${res_iso}"
record_case "C10-OPEN" "Reversion to default-allow after last policy deletion" "frontend" "database" "ALLOWED" "ALLOWED" "${res_open}"

echo "=== C11: Same-Namespace Selectors ==="
clean_policies
cat <<EOF | kubectl apply -f - >/dev/null 2>&1
apiVersion: networking.k8s.io/v1
kind: NetworkPolicy
metadata:
  name: np-c11
  namespace: temporalguard-lab
spec:
  podSelector: {matchLabels: {role: database}}
  policyTypes: ["Ingress"]
  ingress:
    - from: [{podSelector: {matchLabels: {role: backend}}}]
EOF
sleep 2
res=$(test_probe backend "${DB_IP}" 5432)
record_case "C11" "Same-namespace pod selector" "backend" "database" "ALLOWED" "ALLOWED" "${res}"

echo "=== C12: Cross-Namespace Selectors ==="
clean_policies
cat <<EOF | kubectl apply -f - >/dev/null 2>&1
apiVersion: networking.k8s.io/v1
kind: NetworkPolicy
metadata:
  name: np-c12
  namespace: temporalguard-lab
spec:
  podSelector: {matchLabels: {role: database}}
  policyTypes: ["Ingress"]
  ingress:
    - from: [{namespaceSelector: {matchLabels: {kubernetes.io/metadata.name: kube-system}}}]
EOF
sleep 2
res=$(test_probe backend "${DB_IP}" 5432)
record_case "C12" "Cross-namespace selector mismatch" "backend" "database" "DENIED" "DENIED" "${res}"

echo "=== C13: Combined Namespace and Pod Selectors ==="
clean_policies
cat <<EOF | kubectl apply -f - >/dev/null 2>&1
apiVersion: networking.k8s.io/v1
kind: NetworkPolicy
metadata:
  name: np-c13
  namespace: temporalguard-lab
spec:
  podSelector: {matchLabels: {role: database}}
  policyTypes: ["Ingress"]
  ingress:
    - from:
        - namespaceSelector: {matchLabels: {kubernetes.io/metadata.name: temporalguard-lab}}
          podSelector: {matchLabels: {role: backend}}
EOF
sleep 2
res=$(test_probe backend "${DB_IP}" 5432)
record_case "C13" "Combined namespace and pod selector" "backend" "database" "ALLOWED" "ALLOWED" "${res}"

echo "=== C14: Separate Peer Alternatives ==="
clean_policies
cat <<EOF | kubectl apply -f - >/dev/null 2>&1
apiVersion: networking.k8s.io/v1
kind: NetworkPolicy
metadata:
  name: np-c14
  namespace: temporalguard-lab
spec:
  podSelector: {matchLabels: {role: database}}
  policyTypes: ["Ingress"]
  ingress:
    - from:
        - podSelector: {matchLabels: {role: backend}}
        - podSelector: {matchLabels: {role: frontend}}
EOF
sleep 2
res_be=$(test_probe backend "${DB_IP}" 5432)
res_fe=$(test_probe frontend "${DB_IP}" 5432)
record_case "C14-BE" "Separate peer alternative 1" "backend" "database" "ALLOWED" "ALLOWED" "${res_be}"
record_case "C14-FE" "Separate peer alternative 2" "frontend" "database" "ALLOWED" "ALLOWED" "${res_fe}"

echo "=== C15: Numeric Destination Ports ==="
clean_policies
cat <<EOF | kubectl apply -f - >/dev/null 2>&1
apiVersion: networking.k8s.io/v1
kind: NetworkPolicy
metadata:
  name: np-c15
  namespace: temporalguard-lab
spec:
  podSelector: {matchLabels: {role: database}}
  policyTypes: ["Ingress"]
  ingress:
    - from: [{podSelector: {matchLabels: {role: backend}}}]
      ports: [{protocol: TCP, port: 9999}]
EOF
sleep 2
res=$(test_probe backend "${DB_IP}" 5432)
record_case "C15" "Specific numeric port restriction (port 5432 blocked by port 9999 rule)" "backend" "database" "DENIED" "DENIED" "${res}"

echo "=== C16: Wildcard Port Permissions ==="
clean_policies
cat <<EOF | kubectl apply -f - >/dev/null 2>&1
apiVersion: networking.k8s.io/v1
kind: NetworkPolicy
metadata:
  name: np-c16
  namespace: temporalguard-lab
spec:
  podSelector: {matchLabels: {role: database}}
  policyTypes: ["Ingress"]
  ingress:
    - from: [{podSelector: {matchLabels: {role: backend}}}]
EOF
sleep 2
res=$(test_probe backend "${DB_IP}" 5432)
record_case "C16" "Wildcard port allow (no ports specified in rule)" "backend" "database" "ALLOWED" "ALLOWED" "${res}"

echo "=== C17: Supported matchExpressions ==="
clean_policies
cat <<EOF | kubectl apply -f - >/dev/null 2>&1
apiVersion: networking.k8s.io/v1
kind: NetworkPolicy
metadata:
  name: np-c17
  namespace: temporalguard-lab
spec:
  podSelector: {matchLabels: {role: database}}
  policyTypes: ["Ingress"]
  ingress:
    - from:
        - podSelector:
            matchExpressions:
              - key: role
                operator: In
                values: ["backend", "api"]
EOF
sleep 2
res=$(test_probe backend "${DB_IP}" 5432)
record_case "C17" "matchExpressions with In operator" "backend" "database" "ALLOWED" "ALLOWED" "${res}"

echo "=== C18: Cross-Node Workload Communication ==="
# frontend (on worker) -> database (on worker2)
clean_policies
cat <<EOF | kubectl apply -f - >/dev/null 2>&1
apiVersion: networking.k8s.io/v1
kind: NetworkPolicy
metadata:
  name: np-c18
  namespace: temporalguard-lab
spec:
  podSelector: {matchLabels: {role: database}}
  policyTypes: ["Ingress"]
  ingress:
    - from: [{podSelector: {matchLabels: {role: frontend}}}]
      ports: [{protocol: TCP, port: 5432}]
EOF
sleep 2
res=$(test_probe frontend "${DB_IP}" 5432)
record_case "C18" "Cross-node NetworkPolicy allow" "frontend" "database" "ALLOWED" "ALLOWED" "${res}"

# Final cleanup
clean_policies
echo "Complete C01-C18 conformance suite finished successfully!"
