#!/usr/bin/env bash
set -euo pipefail

export PATH="/home/ram/.local/bin:/usr/local/sbin:/usr/local/bin:/usr/sbin:/usr/bin:/sbin:/bin"
mkdir -p /home/ram/.local/bin

echo "=== Downloading kind v0.27.0 ==="
curl -fsSL -o /home/ram/.local/bin/kind https://kind.sigs.k8s.io/dl/v0.27.0/kind-linux-amd64
chmod +x /home/ram/.local/bin/kind

echo "=== Downloading kubectl v1.32.2 ==="
curl -fsSL -o /home/ram/.local/bin/kubectl https://dl.k8s.io/release/v1.32.2/bin/linux/amd64/kubectl
chmod +x /home/ram/.local/bin/kubectl

echo "=== Downloading helm v3.17.1 ==="
curl -fsSL -o /tmp/helm.tar.gz https://get.helm.sh/helm-v3.17.1-linux-amd64.tar.gz
tar -zxvf /tmp/helm.tar.gz -C /tmp
mv /tmp/linux-amd64/helm /home/ram/.local/bin/helm
chmod +x /home/ram/.local/bin/helm
rm -rf /tmp/helm.tar.gz /tmp/linux-amd64

echo "=== Downloading cilium-cli v0.18.2 ==="
curl -fsSL -o /tmp/cilium.tar.gz https://github.com/cilium/cilium-cli/releases/download/v0.18.2/cilium-linux-amd64.tar.gz
tar -zxvf /tmp/cilium.tar.gz -C /home/ram/.local/bin
chmod +x /home/ram/.local/bin/cilium
rm -rf /tmp/cilium.tar.gz

echo "=== Verification ==="
/home/ram/.local/bin/kind version
/home/ram/.local/bin/kubectl version --client=true
/home/ram/.local/bin/helm version
/home/ram/.local/bin/cilium version --client
