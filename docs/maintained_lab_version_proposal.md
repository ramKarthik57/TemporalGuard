# Maintained Laboratory Version Proposal & Migration Analysis

**Project:** TemporalGuard  
**Document ID:** TG-MAINTAINED-LAB-PROP-01  
**Target Submission:** ICICC 2027  
**Date:** 2026-11-30  
**Current Lab Classification:** `LEGACY_VERSION_DEVELOPMENT_PILOT`  

---

## 1. Executive Summary and Lifecycle Classification

TemporalGuard currently operates an isolated, single-host, 3-node Kind laboratory (`temporalguard-lab`) deployed with:
- **Kubernetes**: v1.32.2 (Standard end-of-life: February 28, 2026).
- **Cilium**: v1.17.0 (Current maintenance branch: v1.17.x; LTS active: v1.18+).
- **Toolchain**: Kind v0.27.0, Helm v3.17.1, Cilium CLI v0.18.2.

Per Section 4.1 of the Stage 9 Directive, **the existing laboratory is preserved intact** under classification `LEGACY_VERSION_DEVELOPMENT_PILOT` to protect existing raw trial evidence, avoid resource thrashing, and maintain experimental continuity.

This document proposes a fully maintained, mutually compatible version matrix for future Stage 10 / Checkpoint C6 live experimentation.

---

## 2. Proposed Maintained Version Matrix

| Component | Legacy Pilot Version | Proposed Maintained Version | Upstream Status & Support Horizon | Compatibility Justification |
| :--- | :--- | :--- | :--- | :--- |
| **Linux Kernel** | `6.18.58.1-microsoft-standard-WSL2` | `6.18.58.1-microsoft-standard-WSL2` | Active WSL2 Kernel | Exceeds eBPF/BTF requirements for all Cilium versions |
| **Kind** | `v0.27.0` | `v0.27.0` | Active release | Fully supports K8s 1.31–1.33 node images on cgroup v2 |
| **Kubernetes Node** | `v1.32.2` | `v1.33.0` (or `v1.31.5` LTS) | Actively supported Kubernetes | Current stable release with active CVE patching |
| **kubectl** | `v1.32.2` | `v1.33.0` | Active client | Within $\pm 1$ skew of server |
| **Helm** | `v3.17.1` | `v3.17.1` | Current stable | Official package manager |
| **Cilium Agent** | `v1.17.0` | `v1.17.2` (or `v1.18.0`) | Active patch branch | Retains NetworkPolicy semantics; fixes agent queue bugs |
| **Cilium Operator** | `v1.17.0` | `v1.17.2` | Active patch branch | Compatible with K8s 1.31–1.33 CRDs |
| **Cilium CLI** | `v0.18.2` | `v0.18.2` | Current stable | Native support for Cilium 1.17–1.18 |
| **Hubble Relay** | `v1.17.0` | `v1.17.2` | Active patch branch | Stable L4 flow export |

---

## 3. Resource & Storage Impact Assessment

- **Physical Host Storage**:
  - Current physical free storage on C: **40.45 GB**.
  - Current Docker image storage consumption: **6.86 MB** (base images only; Kind nodes use Docker volume mounts).
  - Staging a new `kindest/node:v1.33.0` image requires ~1.1 GB.
  - Pulling Cilium v1.17.2 images requires ~450 MB.
  - Total incremental disk consumption: **~1.6 GB** (well within the 40.45 GB headroom).
- **WSL2 Memory Footprint**:
  - Current WSL2 memory usage: 700 MB used of 7.6 GB total (6.9 GB free).
  - Operating both clusters simultaneously is **strictly rejected** as it would exceed the 4.5 GB target budget.
  - The migration strategy will be an atomic teardown of `temporalguard-lab` followed by provisioning of the maintained cluster, only upon explicit user authorization at Checkpoint C6.

---

## 4. Migration & Replacement Strategy

1. **Phase 1 (Stage 9)**: Retain `temporalguard-lab` (`LEGACY_VERSION_DEVELOPMENT_PILOT`) for completing static conformance fixtures C01–C18 and qualification studies.
2. **Phase 2 (Checkpoint C6 Decision)**: Present the proposal for user authorization before launching the main research campaign.
3. **Phase 3 (Non-destructive Switch)**: Export all raw artifacts from legacy trials, delete `temporalguard-lab`, and provision `temporalguard-lab-v2` with pinned maintained versions.
