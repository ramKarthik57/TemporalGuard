# Maintained Laboratory Version Proposal & Infrastructure Evaluation

**Project:** TemporalGuard  
**Document ID:** TG-MAINTAINED-LAB-PROP-02 (Revision 2)  
**Target Submission:** ICICC 2027 (Innovative Communication Networks and Security)  
**Date:** 2026-11-30  
**Current Lab Classification:** `LEGACY_VERSION_DEVELOPMENT_PILOT`  

---

## 1. Executive Summary & Lifecycle Context

TemporalGuard operates an isolated, single-host, 3-node Kind laboratory (`temporalguard-lab`):
- **Current Cluster**: Kind v0.27.0, Kubernetes v1.32.2, Cilium v1.17.0.
- **Classification**: `LEGACY_VERSION_DEVELOPMENT_PILOT`.

### 1.1 Upstream Lifecycle Reality in November 2026
The previous proposal targeting Kubernetes v1.33.0 and Cilium v1.17.2 has been identified as scientifically and operationally unsuitable:
1. **Kubernetes v1.33 Lifecycle**: Kubernetes 1.33 reached upstream End of Life (EOL) on **June 28, 2026**. Using an EOL release for late-2026 / 2027 conference evaluation undermines upstream security and reproducibility standards.
2. **Cilium v1.17 Lifecycle**: Cilium v1.17 has transitioned out of the maintained stable minor release branches (which currently maintain v1.19.x and v1.20.x).

---

## 2. Documented Maintained Target Architecture

To align with maintained upstream software as of late 2026, TemporalGuard investigates the following candidate combination:

| Component | Target Version | Release / Maintenance Status | Technical Justification |
| :--- | :--- | :--- | :--- |
| **Kind** | `v0.33.0` | Active release | Adds native cgroup v2 and multi-node support for K8s v1.36 |
| **Kubernetes Node** | `v1.36.4` | Actively supported stable release | Upstream actively maintained with regular patch releases |
| **Node Image** | `kindest/node:v1.36.4@sha256:099e049362a1526b2db71494e1947aae99bd16290d7c895f2b7ea312e3cbfaed` | Official Kind node image | Bit-for-bit reproducible SHA256 digest |
| **kubectl** | `v1.36.x` compatible | Active CLI client | Satisfies standard $\pm 1$ version skew |
| **Cilium Agent** | `v1.20.5` | Maintained stable branch | Actively patched branch; native BPF datapath compatible with Linux kernel 6.18+ |
| **Cilium Operator**| `v1.20.5` | Maintained stable branch | Full CRD support for Kubernetes 1.36 |
| **Linux Kernel** | `6.18.58.1-microsoft-standard-WSL2` | Active WSL2 Kernel | Exceeds all eBPF/BTF datapath requirements |

---

## 3. Physical Host Hardware & Storage Audit

A live hardware resource audit executed on the development environment reports:
- **Windows Physical Storage (C:)**:
  - Total: 475.5 GB
  - Used: 444.4 GB
  - **Free: 31.1 GB**
- **Host RAM**:
  - Total: 15.4 GB
  - Used: 82.3%
  - **Available: 2.7 GB**
- **WSL2 Virtual Memory**:
  - Total: 7.6 GB
  - Used: 2.1 GB
  - **Available (Free + Buff/Cache): 5.5 GB**
  - Swap: 2.0 GB free
- **Docker Storage & Containers**:
  - Images: 3 images (1.5 GB total)
  - Containers: 6 containers (3 `temporalguard-lab` nodes, 3 unrelated `cg-*` ContainerGuard containers)
  - Local Volumes: 5.7 GB

### 3.1 Protection of Unrelated Workloads
The Docker daemon hosts active containers belonging to ContainerGuard:
- `cg-demo-victim`
- `cg-test-b-event-test`
- `cg-test-a`

**Strict Policy**: Broad Docker cleanup commands (`docker system prune -a`, `docker container prune`) are **strictly prohibited**. All laboratory lifecycle scripts must filter strictly by `label=io.x-k8s.kind.cluster=temporalguard-lab` or container name prefix `temporalguard-lab-`.

---

## 4. Evaluation of Replacement Alternatives

### Option A: Preserve Legacy Cluster & Run CPU-Only Main Experiments
- **Mechanism**: Keep `temporalguard-lab` (K8s v1.32.2 / Cilium v1.17.0) intact as a historical reference and execute main evaluation campaigns (E0–E4, E6–E12) strictly as CPU-only verifier/planner benchmarks.
- **Pros**: Zero storage or memory churn; zero risk to existing laboratory state or ContainerGuard workloads.
- **Cons**: Does not provide operational validation against a currently maintained Kubernetes release.

### Option B: Export Reproduction Package & Sequential Replacement (Recommended for C6)
- **Mechanism**: Export full reproduction bundle of `temporalguard-lab` (configs, manifests, conformance results, trial summaries), safely tear down only the 3 `temporalguard-lab` containers, and provision `temporalguard-lab-v2` with Kind v0.33.0 / K8s v1.36.4 / Cilium v1.20.5.
- **Resource Footprint**: Downloading the new Kind node image and Cilium images requires ~1.8 GB disk (well within 31.1 GB free) and runs within the existing 2.1 GB WSL2 memory envelope.
- **Pros**: Achieves 100% currency with 2026/2027 conference standards without increasing concurrent memory consumption.
- **Cons**: Requires explicit user authorization and execution time (~15 minutes).

### Option C: Simultaneous Dual-Cluster Operation
- **Mechanism**: Run both `temporalguard-lab` (v1.32) and `temporalguard-lab-v2` (v1.36) concurrently.
- **Verdict**: **REJECTED**. Running two 3-node clusters simultaneously would require 6 Kind node containers, doubling memory allocation to >4.5 GB in WSL2 and consuming >11 GB of volume storage, posing severe risk of host memory paging and OOM crashes given the 2.7 GB available host RAM.

---

## 5. Decision & Checkpoint Boundary

Under **Stage 10**, **no cluster replacement, upgrade, or second-cluster creation will be executed**.  
The laboratory remains in `LEGACY_VERSION_DEVELOPMENT_PILOT`. Option B will be presented for user authorization as part of Checkpoint C6 before any main experimental rollout.
