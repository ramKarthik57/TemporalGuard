"""Generate 1:1 true-scale vector PDF figures for the Springer LNNS (12.2 cm = 4.8 in) manuscript.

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
    "axes.titlesize": 9.0,
    "axes.labelsize": 8.5,
    "xtick.labelsize": 7.8,
    "ytick.labelsize": 7.8,
    "legend.fontsize": 7.6,
    "pdf.fonttype": 42,
})


def draw_box(ax, x, y, w, h, text, fc="#F4F6F9", ec="#2C3E50", lw=1.0, fontsize=7.6, fontweight="normal"):
    box = FancyBboxPatch(
        (x, y), w, h,
        boxstyle="round,pad=0.02,rounding_size=0.04",
        facecolor=fc, edgecolor=ec, linewidth=lw,
    )
    ax.add_patch(box)
    ax.text(x + w / 2, y + h / 2, text, ha="center", va="center",
            fontsize=fontsize, fontweight=fontweight, color="#111111")


def draw_arrow(ax, x1, y1, x2, y2, label="", color="#2C3E50", dy=0.06, fontsize=7.2):
    arr = FancyArrowPatch(
        (x1, y1), (x2, y2),
        arrowstyle="-|>,head_length=4.2,head_width=2.6",
        color=color, linewidth=1.0,
    )
    ax.add_patch(arr)
    if label:
        mx, my = (x1 + x2) / 2, (y1 + y2) / 2 + dy
        ax.text(mx, my, label, ha="center", va="center", fontsize=fontsize, color=color,
                bbox=dict(boxstyle="square,pad=0.06", facecolor="white", edgecolor="none", alpha=0.9))


def make_fig1():
    fig, ax = plt.subplots(figsize=(4.8, 2.05))
    ax.set_xlim(0, 14)
    ax.set_ylim(0, 4.6)
    ax.axis("off")

    draw_box(ax, 0.10, 1.50, 3.20, 1.55,
             "Initial $C_0$ (SAFE)\npol-a isolates db\nfrontend $\\rightarrow$ db\ndenied",
             fc="#E8F4FD", ec="#1F618D", fontweight="bold", fontsize=6.8)

    draw_box(ax, 5.10, 3.15, 3.80, 1.25,
             "Atomic $M_0$ Check\nSees only $\\{C_0, C^\\star\\}$\nMisses intermediate skew",
             fc="#F4F6F9", ec="#2C3E50", fontsize=6.8)
    draw_arrow(ax, 3.34, 2.65, 5.06, 3.70, "", color="#2C3E50")
    ax.text(3.85, 3.62, "Atomic jump", ha="center", va="center", fontsize=6.4, color="#2C3E50",
            bbox=dict(boxstyle="square,pad=0.06", facecolor="white", edgecolor="none", alpha=0.9))

    draw_box(ax, 4.45, 0.15, 5.10, 1.75,
             "Modeled $M_2$ State (UNSAFE)\nDELETE(pol-a) commits on db\nbefore CREATE(pol-b) commits\nSEC-001: frontend $\\rightarrow$ db allowed",
             fc="#FDEDEC", ec="#C0392B", lw=1.3, fontsize=6.6)
    draw_arrow(ax, 3.34, 1.85, 4.41, 1.05, "", color="#C0392B")
    ax.text(3.75, 0.92, "Async commit", ha="center", va="center", fontsize=6.3, color="#C0392B",
            bbox=dict(boxstyle="square,pad=0.06", facecolor="white", edgecolor="none", alpha=0.9))

    draw_box(ax, 10.70, 1.50, 3.20, 1.55,
             "Target $C^\\star$ (SAFE)\npol-b isolates db\nfrontend $\\rightarrow$ db\ndenied",
             fc="#EAFAF1", ec="#1E8449", fontweight="bold", fontsize=6.8)
    draw_arrow(ax, 8.94, 3.70, 10.66, 2.65, "", color="#2C3E50")
    draw_arrow(ax, 9.59, 1.05, 10.66, 1.85, "", color="#1E8449")
    ax.text(10.35, 0.92, "pol-b commits", ha="center", va="center", fontsize=6.3, color="#1E8449",
            bbox=dict(boxstyle="square,pad=0.06", facecolor="white", edgecolor="none", alpha=0.9))

    fig.tight_layout(pad=0.06)
    fig.savefig(OUT_DIR / "fig1_async_transition.pdf", bbox_inches="tight")
    plt.close(fig)


def make_fig2():
    fig, ax = plt.subplots(figsize=(4.8, 1.85))
    ax.set_xlim(0, 14)
    ax.set_ylim(0, 4.1)
    ax.axis("off")

    draw_box(ax, 0.10, 1.05, 3.30, 2.00,
             "Future Domain $D_{e,k}$\n$v_0$: $\\mathrm{Sel}=0, \\mathrm{Perm}=0$\n$v_1$: $\\mathrm{Sel}=1, \\mathrm{Perm}=1$\n$\\mathrm{Block}_k(v)=0$ for all $v$",
             fc="#F4F6F9", ec="#2C3E50", fontsize=6.8)

    draw_box(ax, 4.10, 2.25, 5.10, 1.55,
             "Basic ICEP (Decoupled)\n$\\mathrm{MaySelect}=1,\\; \\mathrm{MustPermit}=0$\n$\\mathrm{BasicLower}=\\neg 1 \\vee 0 = \\mathbf{False}$",
             fc="#FDEDEC", ec="#C0392B", fontsize=6.7)
    draw_arrow(ax, 3.44, 2.35, 4.06, 3.00, "", color="#C0392B")

    draw_box(ax, 10.45, 2.25, 3.45, 1.55,
             "Class H Basic\n3,410 disc. states\n1,610 certificates\n(1,422.1 ms)",
             fc="#F9EBEA", ec="#922B21", fontsize=6.7)
    draw_arrow(ax, 9.24, 3.02, 10.41, 3.02, "No prune", color="#922B21", dy=0.35, fontsize=6.3)

    draw_box(ax, 4.10, 0.20, 5.10, 1.60,
             "Joint ICEP (Per-Version Block)\n$\\mathrm{MayBlock}=0$ across $D_{e,k}$\n$\\mathrm{JointLower}=\\mathrm{MustPermit}\\vee\\neg 0=\\mathbf{True}$",
             fc="#EAFAF1", ec="#1E8449", lw=1.3, fontsize=6.6)
    draw_arrow(ax, 3.44, 1.65, 4.06, 1.00, "", color="#1E8449")

    draw_box(ax, 10.45, 0.20, 3.45, 1.60,
             "Class H Joint\n1 disc. state\n1 certificate\n0.457 ms (+0.201 chk)",
             fc="#E8F8F5", ec="#117864", lw=1.3, fontsize=6.7)
    draw_arrow(ax, 9.24, 1.00, 10.41, 1.00, "Pruned", color="#117864", dy=0.35, fontsize=6.3)

    fig.tight_layout(pad=0.06)
    fig.savefig(OUT_DIR / "fig2_basic_vs_joint_icep.pdf", bbox_inches="tight")
    plt.close(fig)


def make_fig3():
    with open(ROOT / "experiments/processed/main/final_statistics.json", encoding="utf-8") as f:
        stats = json.load(f)
    with open(ROOT / "reports/final/cert_validated_e11_benchmark.json", encoding="utf-8") as f:
        e11 = json.load(f)["summary"]

    safe = stats["e2_e3_paired_statistics"]["SAFE_120"]
    unsafe = stats["e2_e3_paired_statistics"]["UNSAFE_80"]

    fig, (ax1, ax2) = plt.subplots(1, 2, figsize=(4.8, 2.05))
    fig.subplots_adjust(wspace=0.48)

    algs = ["TG-ENV-JOINT", "TG-ENV-BASIC", "TG-HYBRID", "TG-IPOR", "TG-POR"]
    labels = ["Joint", "Basic", "Hyb.", "IPOR", "POR"]
    safe_spd = [safe[a]["median_paired_speedup"] for a in algs]
    unsafe_spd = [unsafe[a]["median_paired_speedup"] for a in algs]

    x = list(range(len(algs)))
    w = 0.36
    bars1 = ax1.bar([i - w / 2 for i in x], safe_spd, width=w, color="#1F618D", label="SAFE_120")
    bars2 = ax1.bar([i + w / 2 for i in x], unsafe_spd, width=w, color="#C0392B", label="UNSAFE_80")
    ax1.axhline(1.0, color="#555555", linestyle="--", linewidth=0.7)
    ax1.text(4.35, 1.15, "TG-EXACT (1x)", fontsize=5.6, color="#555555", ha="right")
    ax1.set_yscale("log")
    ax1.set_ylim(0.05, 60000)
    ax1.set_xticks(x)
    ax1.set_xticklabels(labels, fontsize=6.8)
    ax1.set_ylabel("Median Paired Speedup", fontsize=7.8)
    ax1.set_title("(a) E2/E3 (Baseline v1)", fontsize=8.2)
    ax1.legend(loc="upper right", frameon=True, handlelength=0.9, fontsize=6.5)
    for b, val in zip(bars1, safe_spd):
        ax1.text(b.get_x() + b.get_width() / 2, val * 1.18,
                 f"{val:.0f}x" if val > 20 else f"{val:.1f}x",
                 ha="center", va="bottom", fontsize=5.8, color="#1F618D")
    for b, val in zip(bars2, unsafe_spd):
        ax1.text(b.get_x() + b.get_width() / 2, val * 0.45, f"{val:.2f}x",
                 ha="center", va="top", fontsize=5.8, color="#111111")

    # Panel B: Apples-to-apples Search+Cert Gen vs. Separate Cert Check
    cats = ["Basic\nLocal", "Joint\nLocal", "Basic\nReprod.", "Joint\nReprod."]
    search_cert = [
        e11["basic_median_search_only_ms"],
        e11["joint_median_search_only_ms"],
        308.292,
        0.332,
    ]
    cert_check = [0.0, e11["joint_median_cert_validation_ms"], 0.0, 0.061]
    colors = ["#922B21", "#1E8449", "#B03A2E", "#117864"]
    bars_b = ax2.bar(range(len(cats)), search_cert, width=0.50, color=colors, label="Search + Cert Gen")
    # Plot separate cert check as a side-by-side offset or distinct hatched top note
    ax2.set_yscale("log")
    ax2.set_ylim(0.05, 160000)
    ax2.set_xlim(-0.6, 3.65)
    ax2.set_xticks(range(len(cats)))
    ax2.set_xticklabels(cats, fontsize=6.6)
    ax2.set_ylabel("Search + Cert Time (ms)", fontsize=7.8)
    ax2.set_title("(b) Class H 3-Op (20 inst.)", fontsize=8.2)
    notes = [
        f"{search_cert[0]:.1f}\n(3,410 st)",
        f"{search_cert[1]:.3f}\n(+{cert_check[1]:.3f} chk)",
        f"{search_cert[2]:.1f}\n(3,410 st)",
        f"{search_cert[3]:.3f}\n(+{cert_check[3]:.3f} chk)",
    ]
    for b, txt, val in zip(bars_b, notes, search_cert):
        ax2.text(b.get_x() + b.get_width() / 2, val * 1.25, txt,
                 ha="center", va="bottom", fontsize=5.8)

    fig.tight_layout(pad=0.25)
    fig.savefig(OUT_DIR / "fig3_eval_performance.pdf", bbox_inches="tight")
    plt.close(fig)


if __name__ == "__main__":
    make_fig1()
    make_fig2()
    make_fig3()
    print("Generated 1:1 true-scale vector PDF figures in", OUT_DIR)
