# Laboratory Preflight Environment Report

**Audit Date:** 2026-11-30  
**Host Architecture:** Windows 11 AMD64 + WSL2 Ubuntu 26.04.1 LTS  
**Audit Status:** NON-DESTRUCTIVE AUDIT COMPLETE  

---

## 1. Operating System and Compute Resources

- **OS / Distribution**: Ubuntu 26.04.1 LTS running on WSL2.
- **Linux Kernel**: `6.18.58.1-microsoft-standard-WSL2` (x86_64).
- **CPU Cores**: 16 logical cores available.
- **Memory**: 7.5 GiB total, **6.8 GiB available** (well above the 4.0 GiB minimum budget for a 3-node Kind cluster).
- **Disk Space**: 1007 GB total, **947 GB available** (1% utilization).
- **Cgroup Version**: `cgroup2fs` (Unified cgroups v2 supported).

---

## 2. Linux Kernel eBPF & Networking Readiness

- **BPF Filesystem**: Mounted and operational at `/sys/fs/bpf`.
- **BTF (BPF Type Format)**: Present at `/sys/kernel/btf/vmlinux` (size 6,037,569 bytes).
- **Network Namespaces**: Supported and verified via `ip netns`.
- **Cilium Compatibility**: Kernel 6.18 exceeds Cilium's 5.4+ requirement; BTF support enables direct BPF CO-RE (Compile Once – Run Everywhere) without external kernel headers.

---

## 3. Docker Environment & Access Blocker

- **Docker Version**: 29.9.3 (Server active, systemd unit running since 07:36 UTC).
- **Storage Driver**: `overlayfs` with containerd snapshotter enabled.
- **Socket**: `/var/run/docker.sock`, owned by `root:docker` with mode `0660` (`srw-rw----`).
- **User Identity**: `uid=1000(ram) gid=1000(ram) groups=1000(ram),4(adm),24(cdrom),27(sudo),30(dip),46(plugdev),100(users)`.
- **Specific Blocker Identified**:
  The user `ram` is not currently in the `docker` group. Running unprivileged `docker` commands produces:
  `permission denied while trying to connect to the docker API at unix:///var/run/docker.sock`.

---

## 4. Existing Kubernetes Tooling

- `kind`: Not detected.
- `kubectl`: Not detected.
- `helm`: Not detected.
- `cilium` / `hubble`: Not detected.
- **Remedy**: Pinned, checksum-verified binary downloads into user-local directory `~/.local/bin` inside WSL2 Ubuntu without elevated permissions.

---

## 5. Security Disclosure & Permission Request for Docker Socket Access

In strict adherence to Section 3.2 of the directive:

1. **Exact Blocker**:
   Kind communicates with the local Docker daemon via `/var/run/docker.sock` to provision containerized nodes. Because `/var/run/docker.sock` is group-owned by `docker` (gid 999/docker) with permissions `0660`, user `ram` cannot open the socket without group membership.
2. **Minimum Necessary Change**:
   Add user `ram` to the existing `docker` group in WSL2 Ubuntu.
3. **Proposed Command**:
   ```bash
   sudo usermod -aG docker ram
   ```
4. **Security Implications**:
   Granting a user access to the Docker socket allows that user to launch Docker containers on the host, which is root-equivalent inside the WSL2 Ubuntu environment. It does **not** grant administrator access to the Windows host or compromise Windows Defender/Firewall boundaries.
5. **Persistence**:
   This change modifies `/etc/group` inside WSL2 Ubuntu and persists across WSL sessions.
6. **Reversal Procedure**:
   ```bash
   sudo gpasswd -d ram docker
   ```
7. **Action**:
   Awaiting explicit user confirmation before executing `usermod -aG docker ram`.
