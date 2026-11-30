#!/usr/bin/env bash
set -euo pipefail

export PATH="/home/ram/.local/bin:/usr/local/sbin:/usr/local/bin:/usr/sbin:/usr/bin:/sbin:/bin"
export KUBECONFIG="/home/ram/.kube/temporalguard-lab.kubeconfig"

mkdir -p /home/ram/.kube
chmod 700 /home/ram/.kube

echo "=== Pre-flight: Check existing clusters ==="
existing_clusters=$(kind get clusters 2>/dev/null || true)
echo "Existing clusters: ${existing_clusters}"
if echo "${existing_clusters}" | grep -q "^temporalguard-lab$"; then
    echo "Cluster temporalguard-lab already exists! Verifying ownership..."
else
    echo "=== Creating Kind Cluster temporalguard-lab ==="
    kind create cluster \
        --name temporalguard-lab \
        --config /mnt/c/Users/Ram/Desktop/TemporalGuard/infrastructure/kind/cluster-config.yaml \
        --kubeconfig "${KUBECONFIG}"
    chmod 600 "${KUBECONFIG}"
fi

echo "=== Verifying Cluster Identity & Nodes ==="
kubectl cluster-info
kubectl get nodes -o wide
