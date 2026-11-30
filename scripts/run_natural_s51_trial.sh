#!/usr/bin/env bash
set -euo pipefail

export PATH="/home/ram/.local/bin:/usr/local/sbin:/usr/local/bin:/usr/sbin:/usr/bin:/sbin:/bin"
export KUBECONFIG="/home/ram/.kube/temporalguard-lab.kubeconfig"

TRIAL_ID=$1
OUT_DIR="/mnt/c/Users/Ram/Desktop/TemporalGuard/reports/laboratory/trials/${TRIAL_ID}"
mkdir -p "${OUT_DIR}"

DB_IP=$(kubectl get pod -n temporalguard-lab database -o jsonpath='{.status.podIP}')

echo "=== Setting up Initial S51 State ==="
# Initial: frontend egress restricts FE -> backend only (implicitly blocking FE -> DB). DB ingress is wide open.
cat <<EOF | kubectl apply -f -
apiVersion: networking.k8s.io/v1
kind: NetworkPolicy
metadata:
  name: pol-fe-egress
  namespace: temporalguard-lab
spec:
  podSelector:
    matchLabels:
      role: frontend
  policyTypes:
    - Egress
  egress:
    - to:
        - podSelector:
            matchLabels:
              role: backend
      ports:
        - protocol: TCP
          port: 8080
EOF

sleep 2

echo "=== Starting Background Probes (FE and BE) ==="
kubectl exec -n temporalguard-lab frontend -- python3 /tmp/inpod_probe.py \
    --dest-ip "${DB_IP}" --dest-port 5432 --interval-ms 20 --duration-sec 12 \
    --source frontend --trial-id "${TRIAL_ID}" --out /tmp/fe_probes.jsonl &
FE_PID=$!

kubectl exec -n temporalguard-lab backend -- python3 /tmp/inpod_probe.py \
    --dest-ip "${DB_IP}" --dest-port 5432 --interval-ms 20 --duration-sec 12 \
    --source backend --trial-id "${TRIAL_ID}" --out /tmp/be_probes.jsonl &
BE_PID=$!

sleep 2

echo "=== Submitting S51 Operations: CREATE(pol-db-ingress) then DELETE(pol-fe-egress) ==="
T_OP1_START=$(date +%s%N)
cat <<EOF | kubectl apply -f -
apiVersion: networking.k8s.io/v1
kind: NetworkPolicy
metadata:
  name: pol-db-ingress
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
T_OP1_END=$(date +%s%N)

T_OP2_START=$(date +%s%N)
kubectl delete networkpolicy -n temporalguard-lab pol-fe-egress
T_OP2_END=$(date +%s%N)

wait $FE_PID || true
wait $BE_PID || true

echo "=== Collecting Probes and Receipts ==="
kubectl cp temporalguard-lab/frontend:/tmp/fe_probes.jsonl "${OUT_DIR}/fe_probes.jsonl"
kubectl cp temporalguard-lab/backend:/tmp/be_probes.jsonl "${OUT_DIR}/be_probes.jsonl"
kubectl cp temporalguard-lab/database:/tmp/receipts.jsonl "${OUT_DIR}/server_receipts.jsonl" || true

cat <<EOF > "${OUT_DIR}/trial_metadata.json"
{
  "trial_id": "${TRIAL_ID}",
  "scenario_id": "S51",
  "mode": "NATURAL_CROSS_ENDPOINT",
  "op1_create_db_ingress_start_ns": ${T_OP1_START},
  "op1_create_db_ingress_end_ns": ${T_OP1_END},
  "op2_delete_fe_egress_start_ns": ${T_OP2_START},
  "op2_delete_fe_egress_end_ns": ${T_OP2_END}
}
EOF

# Reset state
kubectl delete networkpolicy -n temporalguard-lab pol-db-ingress --ignore-not-found
sleep 2

echo "Trial ${TRIAL_ID} completed successfully!"
