# -*- coding: utf-8 -*-
"""Generate publication-grade, B&W-distinct Figures 18 and 19 for the multi-seed
MRT-LBM D2 validation campaign (Phase 2A + Phase 2B, 19 independent PINN commands).

- Figure 18 (fig18_multiseed_dispersion.pdf):
    (a) Cycle-mean dissipation D_bar across B1 (8), B2 (7 pure + 1 borderline),
        B3a (2), B3b (1), with group means, 95% bootstrap CIs, and non-overlapping gap.
    (b) Fluctuating dissipation share Phi_f vs Jensen ratio J = D_bar / D(u_bar),
        showing pre-registered classification regions and continuous B3->B2 transition.

- Figure 19 (fig19_multiseed_stokes.pdf):
    (a) Measured fluctuating dissipation D_f vs parameter-free second-Stokes estimate D_St
        across all 19 commands (log-log / linear parity line), highlighting lid-confined
        oscillating modes (f_t >= 0.45) vs core-exporting k=2-dominated modes.
    (b) Stokes ratio R_St = D_f / D_St vs lid-layer fluctuating confinement fraction (%),
        demonstrating why R_St -> 1 when D_f is confined to the lid layer and R_St > 1
        when fluctuations penetrate the cavity core.
"""
import json
import os
import shutil
import numpy as np
import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt

plt.rcParams.update({
    "font.family": "serif",
    "font.size": 9.0,
    "axes.labelsize": 9.5,
    "axes.titlesize": 9.5,
    "legend.fontsize": 7.8,
    "xtick.labelsize": 8.5,
    "ytick.labelsize": 8.5,
    "text.usetex": False,
    "axes.linewidth": 0.8,
})

ROOT = r"C:\Users\user\Documents\data_suivi\pof\resubmission_2026-12-17"
BASE = os.path.join(ROOT, "results", "13_multiseed_d2")
FIG_DIR = os.path.join(ROOT, "figures")
MS_FIG_DIR = os.path.join(ROOT, "manuscript", "figures")


def save_both(fig, fname):
    p1 = os.path.join(FIG_DIR, fname)
    p2 = os.path.join(MS_FIG_DIR, fname)
    fig.savefig(p1, dpi=300, bbox_inches="tight")
    shutil.copy2(p1, p2)
    print(f"Saved -> {p1} and {p2}")


def main():
    rows = json.load(open(os.path.join(BASE, "multiseed_d2_summary.json"), encoding="utf-8"))
    stats = json.load(open(os.path.join(BASE, "phase2b_branch_stats.json"), encoding="utf-8"))

    b1 = [r for r in rows if r["pinn_branch"] == "B1"]
    b2_pure = [r for r in rows if r["pinn_branch"] == "B2" and r["hydro_class"] == "B2"]
    b2_trans = [r for r in rows if r["pinn_branch"] == "B2" and r["hydro_class"] != "B2"]
    b3a = [r for r in rows if r["pinn_branch"] == "B3" and r["subfamily"] == "B3_mixed_t_k2"]
    b3b = [r for r in rows if r["pinn_branch"] == "B3" and r["subfamily"] == "B3b_k2_dominant_mod"]

    # Style dictionary: distinct colors + distinct markers + distinct edge/fill for B&W print
    STYLES = {
        "B1":       dict(color="#1f77b4", marker="o", ms=6.0, mfc="#1f77b4", mec="black", mew=0.7, label=r"$B_1$ ($n=8$, quasi-steady)"),
        "B2_pure":  dict(color="#d62728", marker="s", ms=6.0, mfc="#d62728", mec="black", mew=0.7, label=r"$B_2$ pure ($n=7$, $f_t\geq 0.97$)"),
        "B2_trans": dict(color="#ff7f0e", marker="D", ms=6.5, mfc="white",   mec="#d62728", mew=1.3, label=r"$B_2$ trans. ($n=1$, $f_t=0.64$)"),
        "B3a":      dict(color="#2ca02c", marker="^", ms=6.8, mfc="#2ca02c", mec="black", mew=0.7, label=r"$B_{3a}$ ($n=2$, mixed $t/k=2$)"),
        "B3b":      dict(color="#9467bd", marker="v", ms=6.8, mfc="white",   mec="#4b0082", mew=1.3, label=r"$B_{3b}$ ($n=1$, $k=2$ dom.)"),
    }

    # =========================================================================
    # FIGURE 18: Multi-seed dispersion of D_bar and (Phi_f, J) separation
    # =========================================================================
    fig, (ax1, ax2) = plt.subplots(1, 2, figsize=(11.2, 4.3), constrained_layout=True)

    # Panel (a): Strip + Mean/CI95 plot of D_bar * 1e2
    groups_plot = [
        (0, b1, "B1", r"$B_1$" + "\n($n=8$)"),
        (1, b3a, "B3a", r"$B_{3a}$" + "\n($n=2$)"),
        (2, b3b, "B3b", r"$B_{3b}$" + "\n($n=1$)"),
        (3, b2_pure + b2_trans, "B2", r"$B_2$" + "\n($n=7+1$)"),
    ]
    rng = np.random.default_rng(42)
    for xpos, grp, key, _ in groups_plot:
        if key == "B2":
            for sub, sk in [(b2_pure, "B2_pure"), (b2_trans, "B2_trans")]:
                ys = [1e2 * r["D_bar"] for r in sub]
                xs = xpos + rng.uniform(-0.14, 0.14, size=len(ys))
                st = STYLES[sk]
                ax1.plot(xs, ys, linestyle="none", marker=st["marker"], markersize=st["ms"],
                         mfc=st["mfc"], mec=st["mec"], mew=st["mew"], zorder=4)
        else:
            ys = [1e2 * r["D_bar"] for r in grp]
            xs = xpos + rng.uniform(-0.14, 0.14, size=len(ys))
            st = STYLES[key]
            ax1.plot(xs, ys, linestyle="none", marker=st["marker"], markersize=st["ms"],
                     mfc=st["mfc"], mec=st["mec"], mew=st["mew"], zorder=4)

    # Plot group means and 95% bootstrap CIs from phase2b_branch_stats.json
    gmap = {g["group"]: g for g in stats["groups"]}
    for xpos, gname, ls_bar in [
        (0, "B1 (all 8 pre-registered)", "-"),
        (1, "B3a (mixed t/k2)", "-."),
        (3, "B2 (hydro-pure B2 only)", "--"),
    ]:
        g = gmap[gname]
        m = 1e2 * g["D_mean"]
        lo, hi = 1e2 * g["D_ci95"][0], 1e2 * g["D_ci95"][1]
        ax1.hlines(m, xpos - 0.25, xpos + 0.25, colors="black", linestyles=ls_bar, lw=1.8, zorder=5)
        if hi > lo:
            ax1.vlines(xpos + 0.28, lo, hi, colors="black", lw=1.2, zorder=5)
            ax1.hlines([lo, hi], xpos + 0.24, xpos + 0.32, colors="black", lw=1.2, zorder=5)

    # Shaded non-overlapping separation band between max(B1) and min(B2)
    b1_max = 1e2 * max(r["D_bar"] for r in b1)
    b2_min = 1e2 * min(r["D_bar"] for r in (b2_pure + b2_trans))
    ax1.axhspan(b1_max, b2_min, color="#dddddd", alpha=0.55, zorder=1)
    ax1.axhline(b1_max, color="#555555", ls=":", lw=0.9, zorder=2)
    ax1.axhline(b2_min, color="#555555", ls="--", lw=0.9, zorder=2)
    ax1.text(1.5, 0.5 * (b1_max + b2_min), "Non-overlapping gap\n($P(\\overline{D}_{B_2}>\\overline{D}_{B_1})=100\\%$)",
             ha="center", va="center", fontsize=7.5, style="italic", color="#222222")

    ax1.set_xticks([0, 1, 2, 3])
    ax1.set_xticklabels([g[3] for g in groups_plot])
    ax1.set_ylabel(r"Cycle-mean dissipation $10^2\,\overline{D}$")
    ax1.set_title(r"(a) Multi-seed dispersion of $\overline{D}$ ($Re=500, E^\ast=0.25, N=256$)")
    ax1.set_ylim(1.08, 1.52)
    ax1.grid(True, axis="y", ls=":", alpha=0.5)

    # Panel (b): Phi_f (%) vs J = D_bar / D(u_bar) (log y)
    for sub, sk in [(b1, "B1"), (b2_pure, "B2_pure"), (b2_trans, "B2_trans"), (b3a, "B3a"), (b3b, "B3b")]:
        st = STYLES[sk]
        ax2.plot([100.0 * r["Phi_f"] for r in sub], [r["J"] for r in sub],
                 linestyle="none", marker=st["marker"], markersize=st["ms"],
                 mfc=st["mfc"], mec=st["mec"], mew=st["mew"], label=st["label"], zorder=4)

    # Exact identity curve J = 1 / (1 - Phi_f)
    pf_grid = np.linspace(0.0, 94.5, 400)
    ax2.plot(pf_grid, 1.0 / (1.0 - pf_grid / 100.0), color="black", ls="-", lw=1.0, alpha=0.7,
             label=r"Exact identity $J=(1-\Phi_f)^{-1}$", zorder=2)
    # Pre-registered thresholds
    ax2.axvline(10.0, color="#444444", ls=":", lw=1.0)
    ax2.axvline(80.0, color="#444444", ls="--", lw=1.0)
    ax2.text(5.0, 11.5, "$B_1$\nzone", ha="center", va="top", fontsize=7.5, color="#333333")
    ax2.text(45.0, 11.5, "$B_3$ zone", ha="center", va="top", fontsize=7.5, color="#333333")
    ax2.text(89.0, 2.2, "$B_2$\nzone", ha="center", va="center", fontsize=7.5, color="#333333")

    ax2.set_yscale("log")
    ax2.set_xlim(-2.0, 98.0)
    ax2.set_ylim(0.95, 18.0)
    ax2.set_xlabel(r"Fluctuating dissipation share $\Phi_f = D_{\mathrm{fluct}}/\overline{D}$ (\%)")
    ax2.set_ylabel(r"Jensen ratio $J = \overline{D}/D(\overline{\mathbf{u}})$")
    ax2.set_title(r"(b) Hydrodynamic regime map ($\Phi_f$ vs $J$)")
    ax2.grid(True, which="both", ls=":", alpha=0.45)
    ax2.legend(loc="lower right", frameon=True, framealpha=0.92, ncol=1)

    save_both(fig, "fig18_multiseed_dispersion.pdf")
    plt.close(fig)

    # =========================================================================
    # FIGURE 19: Multi-seed Stokes-layer closure & confinement mechanism
    # =========================================================================
    fig, (ax1, ax2) = plt.subplots(1, 2, figsize=(11.2, 4.3), constrained_layout=True)

    # Panel (a): D_f vs D_St (log-log)
    for sub, sk in [(b1, "B1"), (b2_pure, "B2_pure"), (b2_trans, "B2_trans"), (b3a, "B3a"), (b3b, "B3b")]:
        st = STYLES[sk]
        ax1.plot([r["D_St"] for r in sub], [r["D_f"] for r in sub],
                 linestyle="none", marker=st["marker"], markersize=st["ms"],
                 mfc=st["mfc"], mec=st["mec"], mew=st["mew"], label=st["label"], zorder=4)

    xline = np.logspace(-4.1, -1.75, 200)
    ax1.plot(xline, xline, color="black", ls="-", lw=1.2, label=r"$D_{\mathrm{fluct}} = D_{\mathrm{St}}$ (1:1)")
    ax1.plot(xline, 0.95 * xline, color="#555555", ls="--", lw=0.9, label=r"$\pm 5\%$ band")
    ax1.plot(xline, 1.05 * xline, color="#555555", ls="--", lw=0.9)
    ax1.plot(xline, 1.50 * xline, color="#777777", ls=":", lw=0.9, label=r"$+50\%$ core-export excess")

    ax1.set_xscale("log")
    ax1.set_yscale("log")
    ax1.set_xlim(9e-5, 2e-2)
    ax1.set_ylim(9e-5, 2e-2)
    ax1.set_xlabel(r"Parameter-free second-Stokes estimate $D_{\mathrm{St}}$")
    ax1.set_ylabel(r"Measured fluctuating dissipation $D_{\mathrm{fluct}}$")
    ax1.set_title(r"(a) Multi-seed Stokes validation across 19 commands")
    ax1.grid(True, which="both", ls=":", alpha=0.45)
    ax1.legend(loc="upper left", frameon=True, framealpha=0.92, fontsize=7.2)

    # Panel (b): R_St vs Lid-layer fluctuating share (%)
    for sub, sk in [(b1, "B1"), (b2_pure, "B2_pure"), (b2_trans, "B2_trans"), (b3a, "B3a"), (b3b, "B3b")]:
        st = STYLES[sk]
        ax2.plot([r["lid_fluct_share_pct"] for r in sub], [r["R_St"] for r in sub],
                 linestyle="none", marker=st["marker"], markersize=st["ms"],
                 mfc=st["mfc"], mec=st["mec"], mew=st["mew"], label=st["label"], zorder=4)

    ax2.axhline(1.0, color="black", ls="-", lw=1.1, zorder=2)
    ax2.axhspan(0.94, 1.02, color="#e6e6e6", alpha=0.6, zorder=1)
    ax2.axvline(90.0, color="#555555", ls="-.", lw=0.95)
    ax2.text(94.0, 1.72, "Stokes-confined\n($>90\\%$ in lid)\n$R_{\\mathrm{St}}\\in[0.95,0.98]$",
             ha="center", va="center", fontsize=7.4, bbox=dict(boxstyle="round,pad=0.25", fc="white", ec="#666666", lw=0.7))
    ax2.text(63.0, 1.82, "Core-export regime\n($k=2$ mean flow advects\nfluctuations into core)",
             ha="center", va="center", fontsize=7.4, style="italic", color="#333333")

    ax2.set_xlim(44.0, 100.0)
    ax2.set_ylim(0.85, 2.10)
    ax2.set_xlabel(r"Lid-layer share of fluctuating dissipation $D_{f,\mathrm{lid}}/D_f$ (\%)")
    ax2.set_ylabel(r"Stokes ratio $R_{\mathrm{St}} = D_{\mathrm{fluct}}/D_{\mathrm{St}}$")
    ax2.set_title(r"(b) Confinement control of the Stokes-layer closure")
    ax2.grid(True, ls=":", alpha=0.45)

    save_both(fig, "fig19_multiseed_stokes.pdf")
    plt.close(fig)


if __name__ == "__main__":
    main()
