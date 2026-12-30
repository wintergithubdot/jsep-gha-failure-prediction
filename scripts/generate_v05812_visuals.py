"""
Generate Updated 600 DPI Visuals (PNG, TIFF LZW, PDF) for JSEP v0.5.8.1:
  - Figure 1: Clarified wording ("Split-isolated causal heaps; no cross-split outcome ingestion")
              and explicit raw (28,658) vs active binary-cohort (28,644) repositories.
  - Figure 2: Copied unchanged from v0.5.8 (verified clean).
  - Figure 3: Updated Panel (a) with MATCHED-POPULATION "Track B Pooled (7,635 dual)" bar
              right beside "Pooled (18,465)" and "Project Macro (7,635)" to visually separate
              population eligibility effects from the aggregation-estimand contrast!
  - Figure 4: Histogram y-axis changed from density=True to actual Frequency (Resample Count)!
  - GTOC_Graphical_Abstract: Dedicated standalone horizontal graphical abstract (DISTINCT from Figure 1),
              featuring paper title, author placeholder (* = corresponding), 4-stage visual flow, and key findings.
"""
import csv
import gzip
import json
import os
import shutil
import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
from matplotlib.patches import FancyBboxPatch, FancyArrowPatch
import numpy as np
from PIL import Image

SRC_V058 = "manuscript/JSEP_V0.5.8_PROF_STYLE"
OUT_DIR = "manuscript/JSEP_V0.5.8.1.2"
FIG_DIR = os.path.join(OUT_DIR, "figures")
os.makedirs(FIG_DIR, exist_ok=True)

C_B1 = "#004D80"
C_B3 = "#D55E00"
C_B2 = "#009E73"
C_E1 = "#8C969E"

plt.rcParams.update({
    "font.family": "serif",
    "font.serif": ["Times New Roman", "DejaVu Serif"],
    "font.size": 9.5,
    "axes.titlesize": 10.3,
    "axes.labelsize": 9.3,
    "xtick.labelsize": 8.2,
    "ytick.labelsize": 8.2,
    "legend.fontsize": 8.0,
    "axes.spines.top": False,
    "axes.spines.right": False,
    "figure.dpi": 300,
})


def save_all_formats(fig, base_name: str, dpi: int = 600):
    png_path = os.path.join(FIG_DIR, f"{base_name}.png")
    pdf_path = os.path.join(FIG_DIR, f"{base_name}.pdf")
    tiff_path = os.path.join(FIG_DIR, f"{base_name}.tiff")
    fig.savefig(png_path, dpi=dpi, bbox_inches="tight", facecolor="white")
    fig.savefig(pdf_path, bbox_inches="tight", facecolor="white")
    with Image.open(png_path) as im:
        im.convert("RGB").save(tiff_path, format="TIFF", dpi=(dpi, dpi), compression="tiff_lzw")
    plt.close(fig)
    print(f"Saved {base_name} (.png, .tiff, .pdf) at {dpi} DPI", flush=True)


def draw_box(ax, x, y, w, h, title, lines, fc="#F7F9FB", ec="#2C3E50", title_fc="#1B365D", lw=1.2, title_fs=8.9, body_fs=7.7):
    box = FancyBboxPatch((x, y), w, h, boxstyle="round,pad=0.008,rounding_size=0.014",
                         facecolor=fc, edgecolor=ec, linewidth=lw, zorder=2)
    ax.add_patch(box)
    hdr_h = min(0.052, h * 0.27)
    hdr = FancyBboxPatch((x, y + h - hdr_h), w, hdr_h, boxstyle="round,pad=0.008,rounding_size=0.012",
                         facecolor=title_fc, edgecolor=ec, linewidth=lw, zorder=3)
    ax.add_patch(hdr)
    ax.text(x + w / 2, y + h - hdr_h / 2, title, ha="center", va="center",
            color="white", fontweight="bold", fontsize=title_fs, zorder=4)
    ax.text(x + w / 2, y + (h - hdr_h) / 2, "\n".join(lines), ha="center", va="center",
            color="#1A1A1A", fontsize=body_fs, linespacing=1.28, zorder=4)


def draw_arrow(ax, x1, y1, x2, y2, color="#2C3E50", lw=1.45):
    arr = FancyArrowPatch((x1, y1), (x2, y2), arrowstyle="-|>,head_length=6,head_width=3.6",
                          color=color, linewidth=lw, shrinkA=0, shrinkB=0, zorder=5)
    ax.add_patch(arr)


def make_figure1():
    fig, ax = plt.subplots(figsize=(11.2, 6.5))
    ax.set_xlim(0, 1)
    ax.set_ylim(0, 1)
    ax.axis("off")

    ax.text(0.50, 0.975, "Confirmatory Pre-Execution Evaluation Architecture (Protocol E1.1)",
            ha="center", va="center", fontsize=11.8, fontweight="bold", color="#102A43")

    draw_box(ax, 0.02, 0.725, 0.205, 0.20,
             "1. Raw GHALogs Corpus",
             ["Zenodo 10.5281/zenodo.14796970",
              "580,641 total workflow runs",
              "28,658 raw repositories",
              "Window: 2023-06-30 to 2023-11-14"],
             fc="#F4F6F8", title_fc="#334E68")

    draw_box(ax, 0.27, 0.725, 0.215, 0.20,
             "2. Initial Attempt & Binary Filter",
             ["Retain run_attempt == 1 (565,256)",
              "Exclude 15,385 retry & 6,552 other",
              "Binary Cohort: N = 558,704 runs",
              "28,644 active repositories",
              "(86,803 fail [15.54%]; 471,901 pass)"],
             fc="#F4F6F8", title_fc="#334E68")

    draw_box(ax, 0.53, 0.725, 0.21, 0.20,
             "3. Timestamp & Feature Hygiene",
             ["0 missing UTC 'Z' timestamps",
              "Quarantine 14 anomalous rows",
              "(updated_at < created_at) from",
              "historical sources; retain as targets",
              "Exclude snapshot-ambiguous pr_cnt"],
             fc="#FFF8F0", ec="#B85D00", title_fc="#9C4221")

    draw_box(ax, 0.785, 0.725, 0.195, 0.20,
             "4. Strict Feature Configurations",
             ["B2_Context_StrictPI (7 features):",
              "event, is_main, msg_*, wf_*",
              "B3_History (3 causal features):",
              "hist_cnt, hist_fail_rate, prev_fail",
              "B1_StrictPI: Combined (10 features)"],
             fc="#EDF6F9", ec="#004D80", title_fc="#004D80")

    draw_arrow(ax, 0.235, 0.825, 0.260, 0.825)
    draw_arrow(ax, 0.495, 0.825, 0.520, 0.825)
    draw_arrow(ax, 0.750, 0.825, 0.775, 0.825)

    draw_box(ax, 0.06, 0.455, 0.88, 0.185,
             "5. Split-Aware Sequential Historical-Feature Replay Engine (Algorithm 1)",
             ["Separate causal min-heaps per (repository_name, workflow_path, target_split) ordered by completion time u_j",
              "Strict Point-in-Time Rule: u_j < c_i (equality excluded)   |   Same-Commit Exclusion: head_sha_j != head_sha_i",
              "Split-Isolated History Heaps: S(train)={train} | S(val)={train,val} | S(test)={train,val,test} (no disallowed split ingestion)"],
             fc="#EEF4FA", ec="#004D80", title_fc="#102A43", title_fs=9.1, body_fs=7.95)

    draw_arrow(ax, 0.635, 0.715, 0.56, 0.652)
    draw_arrow(ax, 0.882, 0.715, 0.76, 0.652)

    draw_box(ax, 0.02, 0.04, 0.46, 0.325,
             "Track A: Commit-Group-Disjoint Evaluation",
             ["Deterministic sort by (min(created_at), head_sha) — 0 shared SHAs",
              "Train: n = 198,615 (17.50% fail) | Val: n = 141,258 (14.95% fail)",
              "Final Test: n = 218,831 (14.13% fail) [overlapping calendar windows]",
              "RandomForest (100 trees, max_depth=12, seed=42) fit on Train only",
              "Per-configuration F1-optimal threshold locked on Val before Test",
              "Metrics: PR-AUC (AP), ROC-AUC, F1, Precision, Recall"],
             fc="#F0F7F4", ec="#007A5A", title_fc="#00664B", title_fs=9.2, body_fs=8.0)

    draw_box(ax, 0.52, 0.04, 0.46, 0.325,
             "Track B: Repository-Disjoint Evaluation & Inference",
             ["Train cohort: n = 198,615 runs across 18,465 unique repositories",
              "5-Fold deterministic hash: fold(r) = MD5(repository_name) mod 5",
              "True SHA-Filtered Refit (n = 173,936): removes 6,815 cross-fold",
              "SHAs from targets & history, rebuilds history, & refits all folds",
              "Matched-Pop. Audit: 18,465 pooled vs. 7,635 dual pooled & macro",
              "Inference: 5,000-resample Paired Repository Cluster Bootstrap (95% CI)"],
             fc="#F3F5FA", ec="#004D80", title_fc="#004D80", title_fs=9.2, body_fs=8.0)

    draw_arrow(ax, 0.32, 0.445, 0.25, 0.377)
    draw_arrow(ax, 0.68, 0.445, 0.75, 0.377)

    save_all_formats(fig, "Figure1_Methodology_Architecture")


def make_gtoc():
    """Dedicated standalone Graphical Table of Contents (distinct from Figure 1)."""
    fig, ax = plt.subplots(figsize=(10.5, 4.2))
    ax.set_xlim(0, 1)
    ax.set_ylim(0, 1)
    ax.axis("off")

    # Header banner
    hdr = FancyBboxPatch((0.02, 0.80), 0.96, 0.16, boxstyle="round,pad=0.008,rounding_size=0.015",
                         facecolor="#102A43", edgecolor="#102A43")
    ax.add_patch(hdr)
    ax.text(0.50, 0.905,
            "Large-Scale Pre-Execution GitHub Actions Failure Prediction: A Commit-Group-Disjoint and Repository-Disjoint Evaluation",
            ha="center", va="center", color="white", fontsize=9.8, fontweight="bold")
    ax.text(0.50, 0.835,
            "[Author Names* — Corresponding author marked with asterisk; to be completed prior to submission]",
            ha="center", va="center", color="#DCE8F2", fontsize=8.0, style="italic")

    # 4 clean horizontal panels
    draw_box(ax, 0.02, 0.19, 0.215, 0.54,
             "1. Dataset",
             ["GHALogs (Zenodo)",
              "580,641 raw runs",
              "28,658 raw repos",
              "",
              "Filtered (attempt=1):",
              "558,704 binary runs",
              "28,644 active repos",
              "15.54% failures"],
             fc="#F4F6F8", title_fc="#334E68", title_fs=9.0, body_fs=7.9)

    draw_box(ax, 0.265, 0.19, 0.22, 0.54,
             "2. Strict Features",
             ["7 Immutable Context",
              "(event, branch, msg, path)",
              "+ 3 Point-in-Time History",
              "(u_j < c_i, h_j != h_i)",
              "",
              "• pr_cnt excluded",
              "• 14 rows quarantined",
              "• Isolated split heaps"],
             fc="#FFF8F0", ec="#B85D00", title_fc="#9C4221", title_fs=9.0, body_fs=7.8)

    draw_box(ax, 0.515, 0.19, 0.215, 0.54,
             "3. Two-Track Eval",
             ["Track A (n=218,831):",
              "Commit-group disjoint",
              "Sequential replay",
              "",
              "Track B (n=198,615):",
              "5-fold repo-disjoint",
              "SHA-filtered refit",
              "5,000 cluster bootstrap"],
             fc="#F0F7F4", ec="#007A5A", title_fc="#00664B", title_fs=9.0, body_fs=7.8)

    draw_box(ax, 0.76, 0.19, 0.22, 0.54,
             "4. Key Findings",
             ["Track A (B1_StrictPI):",
              "AP 0.5329 | ROC 0.8167",
              "",
              "Track B (B1_StrictPI):",
              "Pooled AP: 0.5696",
              "Refit AP: 0.5572",
              "Macro AP: 0.5457",
              "Δ(B1−B3): +0.0570 CI>0"],
             fc="#EEF4FA", ec="#004D80", title_fc="#004D80", title_fs=9.0, body_fs=7.9)

    draw_arrow(ax, 0.243, 0.46, 0.258, 0.46)
    draw_arrow(ax, 0.493, 0.46, 0.508, 0.46)
    draw_arrow(ax, 0.738, 0.46, 0.753, 0.46)

    # Bottom takeaway ribbon
    bot = FancyBboxPatch((0.02, 0.04), 0.96, 0.10, boxstyle="round,pad=0.005,rounding_size=0.01",
                         facecolor="#E8EFF6", edgecolor="#8DA2B5", linewidth=0.9)
    ax.add_patch(bot)
    ax.text(0.50, 0.09,
            "Takeaway: Combined strict pre-execution features lead AP & ROC-AUC across both tracks, while matched-population evaluation isolates eligibility vs. aggregation-estimand contrast.",
            ha="center", va="center", color="#102A43", fontsize=7.0, fontweight="bold")

    save_all_formats(fig, "GTOC_Graphical_Abstract")


def make_figure3(diag, mp):
    fig, (ax1, ax2) = plt.subplots(1, 2, figsize=(11.8, 4.8))

    d_pool = mp["pooled_dual_7635_repos"]
    views = [
        "Track A\nFinal Test\n(218.8k)",
        "Track B\nPooled OOF\n(18,465 repos)",
        "Track B\nSHA-Refit\n(173.9k)",
        "Track B\nPooled OOF\n(7,635 dual)",
        "Track B\nProject Macro\n(7,635 dual)",
    ]
    b1_vals = [0.5329, 0.5696, 0.5572, d_pool["ap_B1"], 0.5457]
    b3_vals = [0.4768, 0.5126, 0.5104, d_pool["ap_B3"], 0.4700]
    b2_vals = [0.1882, 0.2348, 0.2263, d_pool["ap_B2"], 0.4928]

    x = np.arange(len(views))
    width = 0.255
    r1 = ax1.bar(x - width, b1_vals, width, label="B1_StrictPI (Combined)", color=C_B1, edgecolor="black", linewidth=0.5)
    r3 = ax1.bar(x, b3_vals, width, label="B3_History (History-Only)", color=C_B3, edgecolor="black", linewidth=0.5)
    r2 = ax1.bar(x + width, b2_vals, width, label="B2_Context_StrictPI (Context-Only)", color=C_B2, edgecolor="black", linewidth=0.5)

    for bars in (r1, r3, r2):
        for bar in bars:
            h = bar.get_height()
            ax1.text(bar.get_x() + bar.get_width() / 2, h + 0.010, f"{h:.3f}",
                     ha="center", va="bottom", fontsize=6.9, rotation=90)

    # Dashed box around the matched 7,635 dual-class comparison
    ax1.axvline(2.5, color="#888888", linestyle=":", linewidth=1.1)
    ax1.text(3.5, 0.725, "Matched population\n(7,635 dual-class repos)", ha="center", va="top",
             fontsize=7.3, fontweight="bold", color="#334E68",
             bbox=dict(boxstyle="round,pad=0.22", facecolor="#EEF4FA", edgecolor="#8DA2B5", lw=0.7))

    ax1.set_title("(a) AP: Population Eligibility vs. Aggregation-Estimand Contrast", fontweight="bold", pad=8)
    ax1.set_ylabel("Average Precision (PR-AUC)")
    ax1.set_xticks(x)
    ax1.set_xticklabels(views, fontsize=7.6)
    ax1.set_ylim(0.0, 0.79)
    ax1.grid(axis="y", linestyle="--", alpha=0.32)
    ax1.legend(loc="upper left", frameon=True, facecolor="white", edgecolor="#CCCCCC", fontsize=7.6)

    # Panel (b): Within-stratum macro AP
    strata = diag["dual_class_strata"]
    s_labels, s_b1, s_b3, s_b2 = [], [], [], []
    for s in strata:
        short_lbl = s["stratum"].replace(" (", "\n(")
        s_labels.append(f"{short_lbl}\n[n={s['n_dual_repos']:,} repos]")
        s_b1.append(s["macro_ap_B1"])
        s_b3.append(s["macro_ap_B3"])
        s_b2.append(s["macro_ap_B2"])

    xs = np.arange(len(strata))
    ax2.plot(xs, s_b1, marker="o", linewidth=2.1, markersize=6.5, color=C_B1, label="B1_StrictPI (Macro AP)")
    ax2.plot(xs, s_b3, marker="s", linewidth=1.9, markersize=6.0, linestyle="--", color=C_B3, label="B3_History (Macro AP)")
    ax2.plot(xs, s_b2, marker="^", linewidth=1.9, markersize=6.5, linestyle="-.", color=C_B2, label="B2_Context_StrictPI (Macro AP)")

    b1_offsets = [0.018, 0.024, 0.018, 0.018]
    b2_offsets = [0.018, -0.036, -0.034, -0.034]
    b3_offsets = [-0.034, -0.034, 0.018, 0.018]
    for i, s in enumerate(strata):
        ax2.text(i, s_b1[i] + b1_offsets[i], f"{s_b1[i]:.3f}", ha="center", va="bottom", fontsize=7.6, color=C_B1, fontweight="bold")
        ax2.text(i, s_b2[i] + b2_offsets[i], f"{s_b2[i]:.3f}", ha="center", va="bottom", fontsize=7.5, color=C_B2, fontweight="bold")
        ax2.text(i, s_b3[i] + b3_offsets[i], f"{s_b3[i]:.3f}", ha="center", va="bottom", fontsize=7.5, color=C_B3, fontweight="bold")
        ax2.text(i, 0.145, f"hist=0:\n{s['pct_hist_zero']*100:.1f}%", ha="center", va="bottom",
                 fontsize=7.2, color="#444444",
                 bbox=dict(boxstyle="round,pad=0.22", facecolor="#F4F6F8", edgecolor="#CCCCCC", lw=0.65))

    ax2.set_title("(b) Per-Project Macro AP by Volume Stratum (7,635 Dual-Class Repos)", fontweight="bold", pad=8)
    ax2.set_ylabel("Within-Stratum Per-Project Macro AP")
    ax2.set_xticks(xs)
    ax2.set_xticklabels(s_labels, fontsize=7.7)
    ax2.set_ylim(0.12, 0.77)
    ax2.grid(True, linestyle="--", alpha=0.32)
    ax2.legend(loc="upper right", frameon=True, facecolor="white", edgecolor="#CCCCCC", fontsize=7.7)

    fig.tight_layout(pad=1.5)
    save_all_formats(fig, "Figure3_Aggregation_Divergence_and_Heterogeneity")


def precompute_ap_groups(p):
    uniq_p, inv = np.unique(-p, return_inverse=True)
    return len(uniq_p), inv


def fast_weighted_ap(y, inv, n_uniq, weights):
    pos_w = np.bincount(inv, weights=weights * y, minlength=n_uniq)
    tot_w = np.bincount(inv, weights=weights, minlength=n_uniq)
    nz = tot_w > 0
    tp = np.cumsum(pos_w[nz])
    denom = np.cumsum(tot_w[nz])
    if tp[-1] <= 0:
        return 0.0
    rec = tp / tp[-1]
    prec = tp / denom
    rec_prev = np.empty_like(rec)
    rec_prev[0] = 0.0
    rec_prev[1:] = rec[:-1]
    return float(np.sum((rec - rec_prev) * prec))


def make_figure4():
    y_list, p1_list, p2_list, p3_list, repos = [], [], [], [], []
    with gzip.open("data/processed/E1_1_OOF_PREDICTIONS.csv.gz", "rt", encoding="utf-8") as f:
        for r in csv.DictReader(f):
            y_list.append(int(r["y"]))
            p1_list.append(float(r["p_B1_StrictPI"]))
            p2_list.append(float(r["p_B2_Context_StrictPI"]))
            p3_list.append(float(r["p_B3_History"]))
            repos.append(r["repo"])

    y = np.array(y_list, dtype=np.float64)
    p1 = np.array(p1_list, dtype=np.float32)
    p2 = np.array(p2_list, dtype=np.float32)
    p3 = np.array(p3_list, dtype=np.float32)
    n1, inv1 = precompute_ap_groups(p1)
    n2, inv2 = precompute_ap_groups(p2)
    n3, inv3 = precompute_ap_groups(p3)

    repo_to_id = {}
    row_repo_id = np.empty(len(repos), dtype=np.int32)
    for i, rp in enumerate(repos):
        if rp not in repo_to_id:
            repo_to_id[rp] = len(repo_to_id)
        row_repo_id[i] = repo_to_id[rp]
    n_repos = len(repo_to_id)

    rng = np.random.default_rng(42)
    d13_b = np.empty(5000, dtype=np.float64)
    d12_b = np.empty(5000, dtype=np.float64)
    for b in range(5000):
        sampled = rng.integers(0, n_repos, size=n_repos)
        repo_mult = np.bincount(sampled, minlength=n_repos)
        w = repo_mult[row_repo_id].astype(np.float64)
        ap1 = fast_weighted_ap(y, inv1, n1, w)
        ap2 = fast_weighted_ap(y, inv2, n2, w)
        ap3 = fast_weighted_ap(y, inv3, n3, w)
        d13_b[b] = ap1 - ap3
        d12_b[b] = ap1 - ap2

    ci13_lo, ci13_hi = np.percentile(d13_b, [2.5, 97.5])
    ci12_lo, ci12_hi = np.percentile(d12_b, [2.5, 97.5])

    fig, (ax1, ax2, ax3) = plt.subplots(1, 3, figsize=(12.2, 4.3))

    # Actual Frequency (Resample Count) — density=False per Ketua's Figure 4 directive!
    counts13, _, _ = ax1.hist(d13_b, bins=38, color="#DCE8F2", edgecolor=C_B1, linewidth=0.6, density=False)
    ax1.axvline(0.0570, color=C_B1, linewidth=2.0, label="Point Est. (+0.0570)")
    ax1.axvline(ci13_lo, color=C_B3, linestyle="--", linewidth=1.5, label=f"95% CI [{ci13_lo:.4f}, {ci13_hi:.4f}]")
    ax1.axvline(ci13_hi, color=C_B3, linestyle="--", linewidth=1.5)
    ax1.axvspan(ci13_lo, ci13_hi, color=C_B1, alpha=0.10)
    ax1.set_title("(a) Bootstrap ΔAP: B1_StrictPI − B3_History", fontweight="bold", fontsize=9.5, pad=8)
    ax1.set_xlabel("Pooled OOF AP Difference (ΔAP)")
    ax1.set_ylabel("Frequency (Resample Count, B = 5,000)")
    ax1.set_ylim(0, max(counts13) * 1.24)
    ax1.grid(True, linestyle="--", alpha=0.3)
    ax1.legend(loc="upper right", frameon=True, facecolor="white", fontsize=7.5)

    counts12, _, _ = ax2.hist(d12_b, bins=38, color="#DFF2EC", edgecolor=C_B2, linewidth=0.6, density=False)
    ax2.axvline(0.3348, color=C_B1, linewidth=2.0, label="Point Est. (+0.3348)")
    ax2.axvline(ci12_lo, color=C_B2, linestyle="--", linewidth=1.5, label=f"95% CI [{ci12_lo:.4f}, {ci12_hi:.4f}]")
    ax2.axvline(ci12_hi, color=C_B2, linestyle="--", linewidth=1.5)
    ax2.axvspan(ci12_lo, ci12_hi, color=C_B2, alpha=0.10)
    ax2.set_title("(b) Bootstrap ΔAP: B1_StrictPI − B2_Context_StrictPI", fontweight="bold", fontsize=9.5, pad=8)
    ax2.set_xlabel("Pooled OOF AP Difference (ΔAP)")
    ax2.set_ylabel("Frequency (Resample Count, B = 5,000)")
    ax2.set_ylim(0, max(counts12) * 1.24)
    ax2.grid(True, linestyle="--", alpha=0.3)
    ax2.legend(loc="upper left", frameon=True, facecolor="white", fontsize=7.5)

    proto_views = ["Track A\nFinal Test", "Track B\nPooled OOF", "Track B\nSHA-Clean/Refit", "Track B\nProject Macro"]
    e1_b1 = [0.6179, 0.6654, 0.6598, 0.5682]
    e11_b1 = [0.5329, 0.5696, 0.5572, 0.5457]
    xp = np.arange(len(proto_views))
    w = 0.34
    bars_e1 = ax3.bar(xp - w / 2, e1_b1, w, label="Exploratory E1 (11 feat., global heap)", color=C_E1, edgecolor="black", linewidth=0.5)
    bars_e11 = ax3.bar(xp + w / 2, e11_b1, w, label="Confirmatory E1.1 (10 strict feat., split-aware)", color=C_B1, edgecolor="black", linewidth=0.5)
    for b in bars_e1:
        ax3.text(b.get_x() + b.get_width() / 2, b.get_height() + 0.012, f"{b.get_height():.3f}",
                 ha="center", va="bottom", fontsize=7.3, color="#333333")
    for b in bars_e11:
        ax3.text(b.get_x() + b.get_width() / 2, b.get_height() + 0.012, f"{b.get_height():.3f}",
                 ha="center", va="bottom", fontsize=7.3, color=C_B1, fontweight="bold")
    ax3.set_title("(c) Overall Protocol-Sensitivity Contrast (E1 vs. E1.1)", fontweight="bold", fontsize=9.4, pad=8)
    ax3.set_ylabel("Combined Model Average Precision")
    ax3.set_xticks(xp)
    ax3.set_xticklabels(proto_views, fontsize=7.8)
    ax3.set_ylim(0.0, 0.88)
    ax3.grid(axis="y", linestyle="--", alpha=0.3)
    ax3.legend(loc="upper right", frameon=True, facecolor="white", edgecolor="#CCCCCC", fontsize=7.3)

    fig.tight_layout(pad=1.5)
    save_all_formats(fig, "Figure4_Bootstrap_and_Protocol_Sensitivity")


def main():
    diag_path = "diagnostics/v058_readonly_diagnostics.json"
    if not os.path.exists(diag_path):
        diag_path = os.path.join(SRC_V058, "v058_readonly_diagnostics.json")
    mp_path = "diagnostics/v0581_matched_population_audit.json"
    if not os.path.exists(mp_path):
        mp_path = os.path.join(OUT_DIR, "v0581_matched_population_audit.json")
    with open(diag_path, "r", encoding="utf-8") as f:
        diag = json.load(f)
    with open(mp_path, "r", encoding="utf-8") as f:
        mp = json.load(f)
    # Copy Figure 2 (unchanged) if source exists (otherwise assume already placed in FIG_DIR)
    for ext in ("png", "pdf", "tiff"):
        src_f2 = os.path.join(SRC_V058, "figures", f"Figure2_TrackB_PR_ROC_Curves.{ext}")
        dst_f2 = os.path.join(FIG_DIR, f"Figure2_TrackB_PR_ROC_Curves.{ext}")
        if os.path.exists(src_f2):
            shutil.copy2(src_f2, dst_f2)
    make_figure1()
    make_gtoc()
    make_figure3(diag, mp)
    make_figure4()
    print("All v0.5.8.1 figures + dedicated GTOC ready.", flush=True)


if __name__ == "__main__":
    main()
