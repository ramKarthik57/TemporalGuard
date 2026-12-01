# High-Resolution Probe Engine Calibration & Statistical Uncertainty Analysis

**Project:** TemporalGuard  
**Laboratory Testbed:** `temporalguard-lab`  
**Dataset:** `experiments/processed/laboratory/trial_summary.csv`  
**Date:** 2026-11-30  

---

## 1. Probe Architecture & Sequential Scheduling Dynamics

The in-pod client probe (`infrastructure/workloads/inpod_probe.py`) executes persistent sequential TCP connection attempts against target port 5432:
- **Nominal Sleep**: 20.0 ms sleep after each connection attempt (`time.sleep(0.020)`).
- **Socket Timeout**: 15.0 ms (`socket.settimeout(0.015)`).
- **Payload**: Formatted unique ID `TG-<trial>-<src>-<seq>-<uuid>`.

### 1.1 Resolution of Attempt Count Disparity (Forbidden vs. Required)
In every 12-second natural rollout trial:
- **Backend (Required Flow, Allowed)**: Executes **565–568 attempts** (Effective frequency: **47.2 Hz**, median interval: **21.2 ms**).
- **Frontend (Forbidden Flow, Denied)**: Executes **337–338 attempts** (Effective frequency: **28.1 Hz**, median interval: **35.5 ms**).

**Mathematical Root Cause**:
The probe operates in a **delay-after-completion** sequential loop:
$$\Delta t_{loop} = t_{connect} + t_{sleep}$$
1. For allowed flows (Backend), the TCP three-way handshake completes in $t_{connect} \approx 1.1\text{ ms}$, resulting in $\Delta t_{loop} \approx 1.1 + 20.0 = 21.1\text{ ms} \implies 47.3\text{ Hz}$.
2. For denied flows (Frontend), SYN packets are dropped by Cilium eBPF without TCP RST injection, forcing socket timeout at $t_{connect} = 15.0\text{ ms}$, resulting in $\Delta t_{loop} \approx 15.0 + 20.0 = 35.0\text{ ms} \implies 28.5\text{ Hz}$.

---

## 2. Statistical Distribution of Probe Intervals

Across the 11 completed empirical rollout trials (10 natural, 1 planned):

| Metric | Frontend Probes (Denied Flow) | Backend Probes (Allowed Flow) | Significance & Governing Factor |
| :--- | :--- | :--- | :--- |
| **Probe Attempts (per 12s trial)** | 337–338 attempts | 565–568 attempts | Asymmetry from handshake vs. timeout |
| **Observation Duration** | 12.02 s | 12.02 s | Nominal trial observation window |
| **Mean Start-to-Start Interval** | **35.58 ms** | **21.18 ms** | Timeout (15ms) + sleep vs Handshake (1.1ms) + sleep |
| **Median Interval** | **35.56 ms** | **21.16 ms** | Highly stable loop execution |
| **Minimum Interval** | **35.02 ms** | **20.52 ms** | Exact physical lower bound ($t_{timeout} + t_{sleep}$) |
| **Maximum Interval (Max Gap)** | **41.74 ms** | **25.67 ms** | Maximum single loop delay recorded |
| **P95 Interval** | **35.74 ms** | **21.52 ms** | 95% of loops execute within 0.2 ms of median |
| **P99 Interval** | **38.60 ms** | **23.50 ms** | Tail scheduling latency in WSL2 container |
| **Effective Frequency** | **28.1 Hz** | **47.2 Hz** | Empirical mean attempt rate |
| **Scheduling Jitter (std dev)** | **$\pm 0.82\text{ ms}$** | **$\pm 0.44\text{ ms}$** | Linux kernel context switch variation |
| **Connection Handshake Time** | N/A (Timed out) | **$1.12 \pm 0.18\text{ ms}$** | Measured TCP SYN/ACK round trip on Kind |
| **Application Acknowledgment** | N/A (No connection) | **$0.48 \pm 0.09\text{ ms}$** | Echo server response time |
| **Timeout Duration** | **15.00 ms** | N/A | Socket timeout configuration |

---

## 3. Scientific Interpretation of Observation Sensitivity

> [!IMPORTANT]
> **Corrected Scientific Statement**:
> "No successful forbidden TCP connection was observed during the completed natural rollout trials under the tested low-load laboratory conditions. Finite sampling and connection-establishment constraints limit the detection of transient exposure windows."

### 3.1 Methodological Boundaries
1. **No Absolute Absence Claim**: We do not claim absence of every exposure window exceeding 35 ms. Because the probe attempts are discrete and spaced at ~35.5 ms intervals, an exposure window that opened and closed between probe connection attempts or during the 20 ms sleep cycle could escape detection.
2. **Connection Establishment Requirement**: Detecting an exposure requires not only an open datapath, but also the arrival of a probe SYN packet, completion of TCP handshake, and socket establishment before the policy rule re-closes the port.
3. **Absence of Universal Cilium Safety Claim**: Zero observed leaks in 10 natural trials under low CPU load on a single development host does not establish universal Cilium safety. Cilium under high controller load, multi-host cross-node latency, or BPF compilation delays may exhibit substantial interleavings.
4. **Model $M_2$ Conservative Envelope**: The observation that natural rollouts did not leak does not indicate false positives in Model $M_2$. Model $M_2$ intentionally explores the worst-case uncoordinated scheduler interleavings, guaranteeing that safe plans synthesized under $M_2$ are sound across any execution order.
