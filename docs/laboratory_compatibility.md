# Laboratory Compatibility Matrix and Pinning Justification

**Project:** TemporalGuard  
**Laboratory Testbed:** `temporalguard-lab`  
**Date:** 2026-11-30  

---

## 1. Component Justifications & Kernel Requirements

### 1.1 Linux Kernel `6.18.58.1-microsoft-standard-WSL2`
- **Cilium Requirement**: Cilium 1.17+ requires Linux kernel 5.4 or higher with BPF and cgroup2 support.
- **Audit Findings**: The system kernel 6.18 provides full BTF at `/sys/kernel/btf/vmlinux` and unified cgroup2 at `/sys/fs/cgroup`. This ensures zero kernel recompilation or external BTF extraction is required.

### 1.2 Kind `v0.27.0` with Kubernetes `v1.32.2`
- **Justification**: Kind v0.27.0 officially supports Kubernetes v1.32.2 node images on cgroup v2 hosts with containerd 2.0.
- **Node Image Pinning**: `kindest/node:v1.32.2@sha256:f226345927d7e348497136874b6d207e0b32cc52154ad8323129352923a3142f`. Pinning the sha256 digest guarantees byte-identical node images across runs.

### 1.3 Cilium `v1.17.1` & Cilium CLI `v0.18.2`
- **Justification**: Cilium 1.17.1 provides production support for standard Kubernetes NetworkPolicy enforcement alongside Hubble L4 visibility.
- **Kube-Proxy Mode**: Retains standard `kube-proxy` per Section 7 of the directive, eliminating kube-proxy replacement as an experimental confounding variable.
- **CNI Integration**: Kind cluster created with `networking.disableDefaultCNI: true`, allowing Cilium to take full ownership of pod veth interfaces and routing.

---

## 2. Resource Budget Analysis

- **Kind Nodes**:
  - 1 Control Plane: Allocated 1.5 GiB RAM limit.
  - 2 Workers: Allocated 1.5 GiB RAM limit each.
  - Total Cluster Base Footprint: ~4.5 GiB RAM.
- **Host Availability**:
  - Total RAM: 7.5 GiB.
  - Currently Free: 6.8 GiB.
  - Post-Cluster Free Buffer: ~2.3 GiB (adequate headroom preventing WSL2 memory thrashing or OOM-kills).
