#!/usr/bin/env bash
set -euo pipefail

export PATH="/home/ram/.local/bin:/usr/local/sbin:/usr/local/bin:/usr/sbin:/usr/bin:/sbin:/bin"
export KUBECONFIG="/home/ram/.kube/temporalguard-lab.kubeconfig"

DB_IP=$(kubectl get pod -n temporalguard-lab database -o jsonpath='{.status.podIP}')
echo "Database IP: ${DB_IP}"

echo "=== Test 1: Default Allow (No NetworkPolicies installed) ==="
FE_TEST_1=$(kubectl exec -n temporalguard-lab frontend -- python3 -c "
import socket
s = socket.socket()
s.settimeout(2.0)
try:
    s.connect(('${DB_IP}', 5432))
    s.sendall(b'PROBE-FE-1\n')
    print('ALLOWED')
except Exception as e:
    print('DENIED:', e)
finally:
    s.close()
")
echo "Frontend -> DB (No Policy): ${FE_TEST_1}"

BE_TEST_1=$(kubectl exec -n temporalguard-lab backend -- python3 -c "
import socket
s = socket.socket()
s.settimeout(2.0)
try:
    s.connect(('${DB_IP}', 5432))
    s.sendall(b'PROBE-BE-1\n')
    print('ALLOWED')
except Exception as e:
    print('DENIED:', e)
finally:
    s.close()
")
echo "Backend -> DB (No Policy): ${BE_TEST_1}"

echo "=== Test 2: Ingress Default Deny on Database ==="
cat <<EOF | kubectl apply -f -
apiVersion: networking.k8s.io/v1
kind: NetworkPolicy
metadata:
  name: default-deny-db
  namespace: temporalguard-lab
spec:
  podSelector:
    matchLabels:
      role: database
  policyTypes:
    - Ingress
EOF

# Give Cilium eBPF a moment to program BPF maps
sleep 2

FE_TEST_2=$(kubectl exec -n temporalguard-lab frontend -- python3 -c "
import socket
s = socket.socket()
s.settimeout(2.0)
try:
    s.connect(('${DB_IP}', 5432))
    print('ALLOWED')
except Exception as e:
    print('DENIED')
finally:
    s.close()
")
echo "Frontend -> DB (Default Deny): ${FE_TEST_2}"

BE_TEST_2=$(kubectl exec -n temporalguard-lab backend -- python3 -c "
import socket
s = socket.socket()
s.settimeout(2.0)
try:
    s.connect(('${DB_IP}', 5432))
    print('ALLOWED')
except Exception as e:
    print('DENIED')
finally:
    s.close()
")
echo "Backend -> DB (Default Deny): ${BE_TEST_2}"

echo "=== Test 3: Allow Backend Only ==="
cat <<EOF | kubectl apply -f -
apiVersion: networking.k8s.io/v1
kind: NetworkPolicy
metadata:
  name: allow-backend
  namespace: temporalguard-lab
spec:
  podSelector:
    matchLabels:
      role: database
  policyTypes:
    - Ingress
  ingress:
    - from:
        - podSelector:
            matchLabels:
              role: backend
      ports:
        - protocol: TCP
          port: 5432
EOF

kubectl delete networkpolicy -n temporalguard-lab default-deny-db
sleep 2

FE_TEST_3=$(kubectl exec -n temporalguard-lab frontend -- python3 -c "
import socket
s = socket.socket()
s.settimeout(2.0)
try:
    s.connect(('${DB_IP}', 5432))
    print('ALLOWED')
except Exception as e:
    print('DENIED')
finally:
    s.close()
")
echo "Frontend -> DB (Allow Backend): ${FE_TEST_3}"

BE_TEST_3=$(kubectl exec -n temporalguard-lab backend -- python3 -c "
import socket
s = socket.socket()
s.settimeout(2.0)
try:
    s.connect(('${DB_IP}', 5432))
    print('ALLOWED')
except Exception as e:
    print('DENIED')
finally:
    s.close()
")
echo "Backend -> DB (Allow Backend): ${BE_TEST_3}"

# Cleanup policy
kubectl delete networkpolicy -n temporalguard-lab allow-backend
sleep 2

echo "Static Conformance Test Completed!"
