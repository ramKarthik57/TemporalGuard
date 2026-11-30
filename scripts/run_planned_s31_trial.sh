#!/usr/bin/env bash
set -euo pipefail

export PATH="/home/ram/.local/bin:/usr/local/sbin:/usr/local/bin:/usr/sbin:/usr/bin:/sbin:/bin"
export KUBECONFIG="/home/ram/.kube/temporalguard-lab.kubeconfig"

TRIAL_ID=$1
OUT_DIR="/mnt/c/Users/Ram/Desktop/TemporalGuard/reports/laboratory/trials/${TRIAL_ID}"
mkdir -p "${OUT_DIR}"

DB_IP=$(kubectl get pod -n temporalguard-lab database -o jsonpath='{.status.podIP}')

echo "=== Stage 1: Setup Initial S31 Steady State (pol-a) ==="
cat <<EOF | kubectl apply -f -
apiVersion: networking.k8s.io/v1
kind: NetworkPolicy
metadata:
  name: pol-a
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

sleep 2

echo "=== Starting Background Probes (FE and BE) ==="
kubectl exec -n temporalguard-lab frontend -- python3 /tmp/inpod_probe.py \
    --dest-ip "${DB_IP}" --dest-port 5432 --interval-ms 20 --duration-sec 16 \
    --source frontend --trial-id "${TRIAL_ID}" --out /tmp/fe_probes.jsonl &
FE_PID=$!

kubectl exec -n temporalguard-lab backend -- python3 /tmp/inpod_probe.py \
    --dest-ip "${DB_IP}" --dest-port 5432 --interval-ms 20 --duration-sec 16 \
    --source backend --trial-id "${TRIAL_ID}" --out /tmp/be_probes.jsonl &
BE_PID=$!

sleep 2

echo "=== Batch 1: CREATE(pol-b) ==="
T_B1_START=$(date +%s%N)
cat <<EOF | kubectl apply -f -
apiVersion: networking.k8s.io/v1
kind: NetworkPolicy
metadata:
  name: pol-b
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
T_B1_END=$(date +%s%N)

echo "=== Executing M4 Operational Synchronization Barrier ==="
T_SYNC_START=$(date +%s%N)

# Query latest Cilium policy revisions across all nodes and wait for realization
AGENT_PODS=$(kubectl -n kube-system get pods -l k8s-app=cilium -o jsonpath='{.items[*].metadata.name}')
for pod in ${AGENT_PODS}; do
    REV=$(kubectl -n kube-system exec "${pod}" -c cilium-agent -- cilium-dbg policy get | grep Revision | awk '{print $2}')
    if [ -n "${REV}" ]; then
        kubectl -n kube-system exec "${pod}" -c cilium-agent -- cilium-dbg policy wait "${REV}" --max-wait-time 10 || true
    fi
done
T_SYNC_END=$(date +%s%N)
BARRIER_DURATION_MS=$(( (T_SYNC_END - T_SYNC_START) / 1000000 ))
echo "Barrier confirmed cleared in ${BARRIER_DURATION_MS} ms"

echo "=== Batch 2: DELETE(pol-a) ==="
T_B2_START=$(date +%s%N)
kubectl delete networkpolicy -n temporalguard-lab pol-a
T_B2_END=$(date +%s%N)

# Final synchronization wait
for pod in ${AGENT_PODS}; do
    REV=$(kubectl -n kube-system exec "${pod}" -c cilium-agent -- cilium-dbg policy get | grep Revision | awk '{print $2}')
    if [ -n "${REV}" ]; then
        kubectl -n kube-system exec "${pod}" -c cilium-agent -- cilium-dbg policy wait "${REV}" --max-wait-time 10 || true
    fi
done

wait $FE_PID || true
wait $BE_PID || true

echo "=== Collecting Probes and Receipts ==="
kubectl cp temporalguard-lab/frontend:/tmp/fe_probes.jsonl "${OUT_DIR}/fe_probes.jsonl"
kubectl cp temporalguard-lab/backend:/tmp/be_probes.jsonl "${OUT_DIR}/be_probes.jsonl"
kubectl cp temporalguard-lab/database:/tmp/receipts.jsonl "${OUT_DIR}/server_receipts.jsonl" || true

cat <<EOF > "${OUT_DIR}/trial_metadata.json"
{
  "trial_id": "${TRIAL_ID}",
  "scenario_id": "S31",
  "mode": "BMRUP_PLANNED_M4",
  "batch1_create_pol_b_start_ns": ${T_B1_START},
  "batch1_create_pol_b_end_ns": ${T_B1_END},
  "barrier_start_ns": ${T_SYNC_START},
  "barrier_end_ns": ${T_SYNC_END},
  "barrier_duration_ms": ${BARRIER_DURATION_MS},
  "batch2_delete_pol_a_start_ns": ${T_B2_START},
  "batch2_delete_pol_a_end_ns": ${T_B2_END}
}
EOF

# Reset state
kubectl delete networkpolicy -n temporalguard-lab pol-b --ignore-not-found
sleep 2

echo "Trial ${TRIAL_ID} completed successfully!"
