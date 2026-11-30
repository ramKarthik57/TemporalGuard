# High-Resolution Probe Engine Calibration & Sensitivity Analysis

**Project:** TemporalGuard  
**Laboratory Testbed:** `temporalguard-lab`  
**Date:** 2026-11-30  

---

## 1. Probe Implementation & Scheduling Dynamics

The in-pod client probe (`infrastructure/workloads/inpod_probe.py`) executes persistent sequential TCP connection attempts against the target endpoint port 5432:
- **Nominal Delay**: 20.0 ms sleep after each connection attempt.
- **Socket Timeout**: 15.0 ms (`socket.settimeout(0.015)`).
- **Unique Payload**: `TG-<trial>-<src>-<seq>-<uuid>`.

### 1.1 Resolution of the Attempt Count Disparity (Forbidden vs. Required)
In every 12-second trial:
- **Backend (Required Flow)** executes **565–568 attempts** (Effective frequency: **47.2 Hz**, median interval: **21.2 ms**).
- **Frontend (Forbidden Flow)** executes **337–338 attempts** (Effective frequency: **28.1 Hz**, median interval: **35.5 ms**).

**Mathematical Root Cause**:
The probe employs **delay-after-completion** sequential scheduling:
$$\Delta t_{loop} = t_{connect} + t_{sleep}$$
1. For allowed flows (Backend), connection handshake completes in $t_{connect} \approx 1.1\text{ ms}$, yielding $\Delta t_{loop} \approx 1.1 + 20.0 = 21.1\text{ ms} \implies 47.3\text{ Hz}$.
2. For dropped flows (Frontend), SYN packets are silently dropped by Cilium eBPF, forcing socket timeout at $t_{connect} = 15.0\text{ ms}$, yielding $\Delta t_{loop} \approx 15.0 + 20.0 = 35.0\text{ ms} \implies 28.5\text{ Hz}$.

---

## 2. Jitter and Measurement Uncertainty Analysis

From the 11 completed empirical rollout trials:

| Metric | Frontend Probes (Denied) | Backend Probes (Allowed) | Scientific Significance |
| :--- | :--- | :--- | :--- |
| **Mean Loop Interval** | **35.5 ms** | **21.2 ms** | Governed by socket timeout vs handshake |
| **Median Interval** | **35.4 ms** | **21.1 ms** | Extremely stable sequential scheduling |
| **95th Percentile** | **36.2 ms** | **22.0 ms** | Jitter is bounded under $\pm 1.0\text{ ms}$ |
| **Maximum Gap** | **41.2 ms** | **26.8 ms** | Zero thread stalls or scheduling dropouts |
| **Sampling Uncertainty**| **$[-17.7\text{ ms}, +17.7\text{ ms}]$** | **$[-10.6\text{ ms}, +10.6\text{ ms}]$** | Maximum Nyquist detection resolution |

### 2.1 Detection Sensitivity Limit
Any transient security gap shorter than **35.5 ms** during policy transition has a non-zero probability of escaping detection between discrete probe attempts. Therefore, observing zero successful forbidden connections establishes that **no transient window exceeding the ~35 ms sampling resolution occurred**, but does not prove absolute mathematical impossibility in the microsecond domain.
