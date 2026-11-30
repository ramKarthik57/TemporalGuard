# Checkpoint C4 Laboratory Authorization Request: Physical & Emulated Kubernetes Validation

**Project:** TemporalGuard  
**Research Title:** Temporal Invariant-Guided Verification of Transient Network Policy Violations in Kubernetes  
**Target Conference:** ICICC 2027  
**Submission Status:** PENDING USER AUTHORIZATION (NON-DESTRUCTIVE AUDIT COMPLETE)  

---

## 1. Operating Principle & Mandate

TemporalGuard operates under strict laboratory safety boundaries. **Zero infrastructure changes, Docker containers, Kind clusters, Cilium CNI installations, or system modifications will be initiated without explicit prior user authorization.**

This document provides:
1. The environmental audit findings of the host system.
2. The exact operational plan for Stage 8 / Stage 9 live cluster replay and empirical validation.
3. The specific commands and permissions required from the user.

---

## 2. Non-Destructive Environmental Audit Findings

| Component | Host Status | Audit Details | Action Required |
| :--- | :--- | :--- | :--- |
| **Windows Host OS** | Windows 11 AMD64 | Active workspace `C:\Users\Ram\Desktop\TemporalGuard` | Host verified. |
| **Python Tooling** | Python 3.14.7, pytest 9.2.0 | 56 tests passed, 80% coverage, CPU simulation verified | Ready. |
| **Windows Docker CLI** | Not in Windows Path | Docker Desktop CLI not present on Windows user path | Route via WSL2. |
| **WSL2 Subsystem** | Ubuntu 2.0 (Running) | `wsl -l -v` confirmed active distribution `Ubuntu` (Version 2) | Ready. |
| **WSL2 Docker Engine** | Docker v29.9.3 installed | Daemon active; requires non-root user group socket permissions | User action required. |
| **Kind CLI** | Not detected in WSL2 | Kind binary needs to be fetched or staged | Permission requested. |
| **Cilium CLI** | Not detected in WSL2 | Cilium CLI needs to be installed inside WSL2 | Permission requested. |

---

## 3. Proposed Stage 8 Laboratory Experimental Architecture

To empirically validate the transient anomalies predicted by TemporalGuard's $M_2$ model and verify the mitigation properties of $M_4$ plans, the laboratory testbed will employ:

1. **Isolated Ephemeral Kind Cluster**:
   - Cluster Name: `temporalguard-lab`
   - Nodes: 1 Control-Plane, 2 Worker Nodes (to physically isolate workloads across separate physical nodes and verify cross-node datapath latency).
   - Networking: Default CNI disabled (`networking.disableDefaultCNI: true`).
2. **Cilium eBPF Datapath CNI**:
   - Mode: eBPF kube-proxy replacement.
   - eBPF Map Monitoring: Direct inspection of BPF endpoint policy maps to observe asynchronous policy update latency $\Delta t_{apply}$.
3. **High-Frequency Invariant Probing**:
   - Continuous UDP/TCP probe traffic (100 Hz to 1 kHz) across client-server pairs during policy transitions to detect microsecond-level transient default-allow windows.
4. **Differential S31 Demonstration**:
   - **Run A (Unplanned M2 Rollout)**: Execute `CREATE(pol-b)` then immediately `DELETE(pol-a)`. Measure dropped vs. permitted packets during asynchronous agent propagation.
   - **Run B (BMRUP Planned M4 Rollout)**: Execute `CREATE(pol-b)`, verify endpoint synchronization barrier, then execute `DELETE(pol-a)`. Confirm 0 transient violations.

---

## 4. User Decisions & Permissions Requested

To advance to live Kubernetes / Cilium experimental validation, please provide authorization for the following:

1. **WSL2 Docker Socket Access**:
   Permit running Docker commands inside WSL2 Ubuntu (or grant user membership to the `docker` group via `sudo usermod -aG docker $USER`).
2. **Cluster Creation**:
   Authorize TemporalGuard to deploy the ephemeral Kind cluster `temporalguard-lab` inside WSL2.
3. **Cilium Installation**:
   Authorize installing Cilium CLI and deploying the Cilium daemonset inside the test cluster.

*No changes will be made until you confirm how you wish to proceed.*
