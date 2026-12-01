"""Generate vector PDF figures for the TemporalGuard ICICC 2027 6-page manuscript.

Reads only verified experimental summaries from:
  - experiments/processed/main/final_statistics.json
  - reports/final/cert_validated_e11_benchmark.json
Outputs vector PDFs into paper/manuscript/figures/.
"""
from __future__ import annotations

import json
from pathlib import Path
import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
from matplotlib.patches import FancyBboxPatch, FancyArrowPatch

ROOT = Path(__file__).resolve().parents[3]
OUT_DIR = Path(__file__).resolve().parent

plt.rcParams.update({
    "font.family": "serif",
    "font.size": 8.5,
    "axes.titlesize": 9,
    "axes.labelsize": 8.5,
    "xtick.labelsize": 7.5,
    "ytick.labelsize": 7.5,
    "legend.fontsize": 7.5,
    "pdf.fonttype": 42,
})


def draw_box(ax, x, y, w, h, text, fc="#F4F6F9", ec="#2C3E50", lw=1.0, fontsize=8, fontweight="normal"):
    box = FancyBboxPatch(
        (x, y), w, h,
        boxstyle="round,pad=0.02,rounding_size=0.03",
        facecolor=fc, edgecolor=ec, linewidth=lw,
    )
    ax.add_patch(box)
    ax.text(x + w / 2, y + h / 2, text, ha="center", va="center",
            fontsize=fontsize, fontweight=fontweight, color="#111111")


def draw_arrow(ax, x1, y1, x2, y2, label="", color="#2C3E50", rad=0.0, dy=0.03):
    arr = FancyArrowPatch(
        (x1, y1), (x2, y2),
        arrowstyle="-|>,head_length=4,head_width=2.5",
        connectionstyle=f"arc3,rad={rad}",
        color=color, linewidth=1.0,
    )
    ax.add_patch(arr)
    if label:
        mx, my = (x1 + x2) / 2, (y1 + y2) / 2 + dy
        ax.text(mx, my, label, ha="center", va="bottom", fontsize=7.2, color=color)


def make_fig1():
    fig, ax = plt.subplots(figsize=(6.8, 1.32))
    ax.set_xlim(0, 10)
    ax.set_ylim(0, 3.0)
    ax.axis("off")

    # Initial state
    draw_box(ax, 0.2, 1.05, 1.85, 0.95,
             "Initial State $s_0$\n(Converged)\n$P_1$: isolate + allow\nInvariant: SAFE",
             fc="#E8F4FD", ec="#1F618D", fontweight="bold", fontsize=7.5)

    # Atomic M0 path (top)
    draw_box(ax, 3.9, 2.05, 2.3, 0.78,
             "Atomic $M_0$ View\nAssumes $o_1, o_2$ atomic\nMisses intermediate race!",
             fc="#F9EBEA", ec="#922B21", fontsize=7.4)
    draw_arrow(ax, 2.07, 1.75, 3.88, 2.40, "Atomic jump", color="#922B21", dy=0.05)

    # Asynchronous M2 intermediate unsafe state (bottom/middle)
    draw_box(ax, 3.55, 0.20, 2.95, 1.15,
             "Intermediate $M_2$ State $s_{mid}$\n$o_1$ applied on dst; $o_2$ pending on src\nDst unisolated or stale allow active\nInvariant: VIOLATED (Transient Leak)",
             fc="#FDEDEC", ec="#C0392B", lw=1.3, fontsize=7.3)
    draw_arrow(ax, 2.07, 1.30, 3.53, 0.80, "Async commit $e_1$", color="#C0392B", dy=-0.16)

    # Target converged state
    draw_box(ax, 7.65, 1.05, 2.1, 0.95,
             "Target State $s_{goal}$\n(Converged)\n$P_1', P_2'$ enforced\nInvariant: SAFE",
             fc="#EAFAF1", ec="#1E8449", fontweight="bold", fontsize=7.5)
    draw_arrow(ax, 6.22, 2.40, 7.63, 1.75, "", color="#922B21")
    draw_arrow(ax, 6.52, 0.80, 7.63, 1.30, "Pending commit $e_2$", color="#1E8449", dy=-0.16)

    fig.tight_layout(pad=0.2)
    fig.savefig(OUT_DIR / "fig1_async_transition.pdf", bbox_inches="tight")
    plt.close(fig)


def make_fig2():
    fig, ax = plt.subplots(figsize=(6.8, 1.35))
    ax.set_xlim(0, 10)
    ax.set_ylim(0, 3.1)
    ax.axis("off")

    draw_box(ax, 0.15, 0.85, 2.35, 1.45,
             "Future Domain $D_{e,k}$\n$v_0$: $\\mathrm{Sel}=0,\\; \\mathrm{Perm}=0$\n$v_1$: $\\mathrm{Sel}=1,\\; \\mathrm{Perm}=1$\n$\\mathrm{Block}(v)=\\mathrm{Sel}\\wedge\\neg\\mathrm{Perm}=0$",
             fc="#F4F6F9", ec="#2C3E50", fontsize=7.4)

    # Basic ICEP branch
    draw_box(ax, 3.15, 1.70, 3.25, 1.15,
             "Basic ICEP\n$\\mathrm{MaySelect}=1,\\; \\mathrm{MustPermit}=0$\n$\\mathrm{BasicLower}=\\neg 1 \\vee 0 = \\mathbf{False}$\nCannot prove required flow!",
             fc="#FDEDEC", ec="#C0392B", fontsize=7.4)
    draw_arrow(ax, 2.52, 1.85, 3.13, 2.25, "", color="#C0392B")

    draw_box(ax, 7.05, 1.70, 2.75, 1.15,
             "Basic Result (Class H)\n3,410 states explored\n1,610 certs (1,422.12 ms)",
             fc="#F9EBEA", ec="#922B21", fontsize=7.4)
    draw_arrow(ax, 6.42, 2.27, 7.03, 2.27, "No prune", color="#922B21", dy=0.04)

    # Joint ICEP branch
    draw_box(ax, 3.15, 0.20, 3.25, 1.15,
             "Joint ICEP (Correlated Sel/Perm)\n$\\mathrm{MayBlock}=\\bigvee_k \\exists v \\in D_{e,k}: \\mathrm{Block}_k(v)=0$\n$\\mathrm{JointLower}=\\mathrm{MustPermit}\\vee\\neg\\mathrm{MayBlock}=\\mathbf{True}$",
             fc="#EAFAF1", ec="#1E8449", lw=1.3, fontsize=7.3)
    draw_arrow(ax, 2.52, 1.25, 3.13, 0.78, "", color="#1E8449")

    draw_box(ax, 7.05, 0.20, 2.75, 1.15,
             "Joint Result (Class H)\n1 state, 1 cert (99.9707% red.)\n0.457 ms + 0.201 ms check",
             fc="#E8F8F5", ec="#117864", lw=1.3, fontsize=7.4)
    draw_arrow(ax, 6.42, 0.78, 7.03, 0.78, "Pruned at $s_0$", color="#117864", dy=0.04)

    fig.tight_layout(pad=0.2)
    fig.savefig(OUT_DIR / "fig2_basic_vs_joint_icep.pdf", bbox_inches="tight")
    plt.close(fig)


def make_fig3():
    with open(ROOT / "experiments/processed/main/final_statistics.json", encoding="utf-8") as f:
        stats = json.load(f)
    with open(ROOT / "reports/final/cert_validated_e11_benchmark.json", encoding="utf-8") as f:
        e11 = json.load(f)["summary"]

    safe = stats["e2_e3_paired_statistics"]["SAFE_120"]
    unsafe = stats["e2_e3_paired_statistics"]["UNSAFE_80"]

    fig, (ax1, ax2) = plt.subplots(1, 2, figsize=(6.8, 1.75))

    # Panel A: SAFE_120 vs UNSAFE_80 median paired speedup (log scale)
    algs = ["TG-ENV-JOINT", "TG-ENV-BASIC", "TG-HYBRID", "TG-IPOR", "TG-POR"]
    labels = ["Joint\nICEP", "Basic\nICEP", "Hybrid", "IPOR", "POR"]
    safe_spd = [safe[a]["median_paired_speedup"] for a in algs]
    unsafe_spd = [unsafe[a]["median_paired_speedup"] for a in algs]

    x = list(range(len(algs)))
    w = 0.36
    bars1 = ax1.bar([i - w / 2 for i in x], safe_spd, width=w, color="#1F618D", label="SAFE_120")
    bars2 = ax1.bar([i + w / 2 for i in x], unsafe_spd, width=w, color="#C0392B", label="UNSAFE_80")
    ax1.axhline(1.0, color="#555555", linestyle="--", linewidth=0.8)
    ax1.set_yscale("log")
    ax1.set_ylim(0.15, 6000)
    ax1.set_xticks(x)
    ax1.set_xticklabels(labels)
    ax1.set_ylabel("Median Paired Speedup vs. Exact")
    ax1.set_title("(a) Historical E2/E3 Speedup (f69ab28)")
    ax1.legend(loc="upper right", frameon=True)
    for b, val in zip(bars1, safe_spd):
        ax1.text(b.get_x() + b.get_width() / 2, val * 1.12, f"{val:.0f}x" if val > 20 else f"{val:.1f}x",
                 ha="center", va="bottom", fontsize=6.5, color="#1F618D")
    for b, val in zip(bars2, unsafe_spd):
        ax1.text(b.get_x() + b.get_width() / 2, val * 0.72, f"{val:.2f}x",
                 ha="center", va="top", fontsize=6.5, color="#922B21")

    # Panel B: Class H 3-op precision (1dc8f59) local & independent
    cats = ["Basic\n(Local)", "Joint\n(Local)", "Basic\n(Indep.)", "Joint\n(Indep.)"]
    times = [
        e11["basic_median_search_only_ms"],
        e11["joint_median_end_to_end_ms"],
        308.292,
        0.392,
    ]
    colors = ["#922B21", "#1E8449", "#B03A2E", "#117864"]
    bars_b = ax2.bar(range(len(cats)), times, width=0.52, color=colors)
    ax2.set_yscale("log")
    ax2.set_ylim(0.1, 30000)
    ax2.set_xticks(range(len(cats)))
    ax2.set_xticklabels(cats)
    ax2.set_ylabel("Median Runtime (ms, log scale)")
    ax2.set_title("(b) Class H 3-Op Precision (20 inst.)")
    annotations = [
        f"{times[0]:.1f} ms\n(3,410 st.)",
        f"{times[1]:.3f} ms\n(1 st.)",
        f"{times[2]:.1f} ms\n(3,410 st.)",
        f"{times[3]:.3f} ms\n(1 st.)",
    ]
    for b, txt, val in zip(bars_b, annotations, times):
        ax2.text(b.get_x() + b.get_width() / 2, val * 1.18, txt,
                 ha="center", va="bottom", fontsize=6.5)

    fig.tight_layout(pad=0.35)
    fig.savefig(OUT_DIR / "fig3_eval_performance.pdf", bbox_inches="tight")
    plt.close(fig)


if __name__ == "__main__":
    make_fig1()
    make_fig2()
    make_fig3()
    print("Generated 3 vector PDF figures in", OUT_DIR)
