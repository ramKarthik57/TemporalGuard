#!/usr/bin/env bash
set -euo pipefail

export PATH="/home/ram/.local/bin:/usr/local/sbin:/usr/local/bin:/usr/sbin:/usr/bin:/sbin:/bin"
export KUBECONFIG="/home/ram/.kube/temporalguard-lab.kubeconfig"

kubectl cp /mnt/c/Users/Ram/Desktop/TemporalGuard/infrastructure/workloads/inpod_probe.py temporalguard-lab/frontend:/tmp/inpod_probe.py
kubectl cp /mnt/c/Users/Ram/Desktop/TemporalGuard/infrastructure/workloads/inpod_probe.py temporalguard-lab/backend:/tmp/inpod_probe.py
kubectl exec -n temporalguard-lab frontend -- python3 -c "print('Probe script staged successfully on frontend')"
kubectl exec -n temporalguard-lab backend -- python3 -c "print('Probe script staged successfully on backend')"
