#!/usr/bin/env bash
set -euo pipefail

export PATH="/home/ram/.local/bin:/usr/local/sbin:/usr/local/bin:/usr/sbin:/usr/bin:/sbin:/bin"
export KUBECONFIG="/home/ram/.kube/temporalguard-lab.kubeconfig"

echo "=== Installing Cilium v1.17.0 with Hubble via Cilium CLI ==="
cilium install \
    --version 1.17.0 \
    --set k8sServiceHost=temporalguard-lab-control-plane \
    --set k8sServicePort=6443 \
    --wait

echo "=== Enabling Hubble Observability ==="
cilium hubble enable

echo "=== Waiting for Cilium Status ==="
cilium status --wait

echo "=== Checking Kubernetes Nodes Readiness ==="
kubectl get nodes -o wide
