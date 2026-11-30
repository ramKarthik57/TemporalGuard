# TemporalGuard — Systematic Literature Search Log

## 1. Search Overview
- **Dates**: 2026-11-30
- **Databases & Engines**: IEEE Xplore, ACM Digital Library, Google Scholar, Semantic Scholar, SpringerLink, GitHub, Kubernetes/Cilium Official Repositories.
- **Inclusion Criteria**:
  1. Peer-reviewed literature on Kubernetes / container network policy verification.
  2. Peer-reviewed literature on consistent network updates and update synthesis.
  3. Formal methods literature on partial-order reduction and invariant-guided state-space exploration.
  4. Official documentation and source code of Kubernetes CNI (specifically Cilium and eBPF datapath).
- **Exclusion Criteria**:
  1. Generic vulnerability scanners or runtime intrusion detection tools with no formal verification foundation.
  2. General container security best-practice whitepapers lacking algorithmic models.

---

## 2. Search Queries & Results Summary

| Search Query | Target Domain | Key Publications Identified | Inclusion Decision |
|---|---|---|---|
| `"Kano" "Cloud Native Network Policy Verification"` | Cloud-native verification | Li et al., IEEE TNSM 2022 (Kano) | Included as Baseline B8 (Static snapshot baseline) |
| `"Verikube" "Container Network Policies"` | Cloud-native verification | Kang & Shin, IEICE 2022 (Verikube) | Included as Baseline B8 (Static SMT baseline) |
| `"NPV" "Fast Network Policy Verification" ICDCS` | Cloud-native verification | Dong et al., IEEE ICDCS 2024 (NPV) | Included as Baseline B8 (Fast static baseline) |
| `"Abstractions for Network Update" Reitblatt` | Consistent network updates | Reitblatt et al., ACM SIGCOMM 2012 | Included as seminal consistency foundation (R15) |
| `"Consistent Software-Defined Network Updates" Foerster` | Consistent updates | Foerster et al., IEEE COMST 2018 | Included as comprehensive survey (R16) |
| `"Efficient Synthesis of Network Updates" PLDI 2015` | Update synthesis | McClurg et al., ACM PLDI 2015 (Netsynth) | Included as synthesis foundation (R17) |
| `"Model Checking Data Flows in Concurrent Network Updates"` | Concurrent network updates | Finkbeiner et al., FORMATS 2019 | Included as concurrent temporal model checker (R20) |
| `"AllSynth" "Network Update Synthesis"` | Update synthesis | Schmid et al., Computer Networks 2023 | Included as symbolic BDD synthesis reference (R19) |
| `"Dynamic Partial-Order Reduction" Flanagan Godefroid` | State-space reduction | Flanagan & Godefroid, ACM POPL 2005 | Included as POR foundation for asynchronous models (R21) |
| `"Kubernetes" "transient" "network policy" verification` | K8s policy transience | Upstream K8s & Cilium documentation, Cyclonus | Included for operational models $M_1..M_4$ |

---

## 3. Critical Analytical Insights
1. **The Static-Dynamic Schism**: All major existing Kubernetes policy verification tools (Kano, Verikube, NPV) operate under the assumption of **static snapshots**. They verify whether configuration $C$ satisfies invariant $I$. If configuration $C$ is updated to $C'$, they verify $C'$ or compute the delta between $C$ and $C'$. **None of them verify the intermediate non-atomic states $C \rightsquigarrow C'$ that occur across distributed CNI agents.**
2. **The SDN vs. Kubernetes Gap**: Classical consistent network update research (Reitblatt, Foerster, Netsynth) assumes either two-phase packet tagging or discrete flow-table priority updates in OpenFlow switches. In Kubernetes:
   - There is no packet tagging mechanism across standard CNI datapaths.
   - Policies are additive unions rather than prioritized rules.
   - Isolation is directional and non-monotonic (introducing a policy can switch a pod from default-allow to isolated-deny, while adding a rule expands permissions).
   - Updates propagate via asynchronous Kubernetes API watches to distributed CNI daemons (e.g., Cilium on each node) which recompute eBPF map entries asynchronously.
3. **The Research Opportunity**: A mathematically sound transition model ($M_1..M_4$) coupled with invariant-specific state-space reduction (Invariant-Guided Connectivity Envelopes + Invariant POR) addresses an unsolved, high-impact problem in cloud-native cybersecurity.
