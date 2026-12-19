# -*- coding: utf-8 -*-
"""Generate publication-grade, B&W-distinct Figures 20, 21, and 22 for the
Phase 4 multi-Re harmonic hierarchy (k=1..6, Re in {100, 500, 1000}, E*=0.25).

- Figure 20 (fig20_harmonic_multi_re.pdf):
    (a) Normalized dissipation Pi_k(Re) = eps_k(Re) / eps_ref,reg(Re) vs k=1..6
        for Re=100 (dotted, circles), Re=500 (dashed, squares), Re=1000 (dash-dot, triangles),
        with power-law fits Pi_k ~ C(Re) k^{alpha(Re)} (alpha = 0.746 -> 0.549 -> 0.491).
    (b) Log-log scaling plot of Pi_k vs k comparing the measured exponents against
        the Stokes limit (slope 1) and laminar boundary-layer limit (slope 1/2).

- Figure 21 (fig21_harmonic_convergence.pdf):
    (a) 3-grid convergence (N=128, 256, 512) of Pi_k for representative modes
        k=1, 2, 4, 6 at Re=500 (with GCI annotations).
    (b) Dissipation-layer resolution N_{delta,k} = delta_{90,k}/dy vs k=1..6
        across Re=100, 500, 1000 at N=256 (showing all >= 24.8 cells, well above 15-cell threshold).

- Figure 22 (fig22_harmonic_spatial_decomp.pdf):
    (a) 5-region spatial decomposition of dissipation (lid, top corners, core, side+bottom)
        vs k=1..6 at Re=100 and Re=500 (N=256), quantifying confinement near the lid.
    (b) Kinetic energy K_k (decreasing) and enstrophy Z_k (increasing) vs k=1..6
        across Re=100, 500, 1000 (dual-panel / twin-style with B&W-distinct lines).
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
INDIR = os.path.join(ROOT, "results", "14_harmonic_multi_re")
FIG_DIR = os.path.join(ROOT, "figures")
MS_FIG_DIR = os.path.join(ROOT, "manuscript", "figures")

RE_STYLE = {
    "100":  dict(color="#1f77b4", ls=":",  marker="o", ms=5.8, lw=1.6, label=r"$Re=100$"),
    "500":  dict(color="#d62728", ls="--", marker="s", ms=5.6, lw=1.6, label=r"$Re=500$"),
    "1000": dict(color="#2ca02c", ls="-.", marker="^", ms=6.2, lw=1.6, label=r"$Re=1000$"),
}


def save_both(fig, fname):
    p1 = os.path.join(FIG_DIR, fname)
    p2 = os.path.join(MS_FIG_DIR, fname)
    fig.savefig(p2, dpi=300, bbox_inches="tight")
    try:
        shutil.copy2(p2, p1)
        print(f"Saved -> {p2} and {p1}")
    except PermissionError:
        print(f"Saved -> {p2} (skipped locked {p1})")


def main():
    s = json.load(open(os.path.join(INDIR, "phase4_summary.json"), encoding="utf-8"))
    h256 = s["hierarchy_N256"]
    sc256 = s["scaling_N256"]
    gci = s["gci_3grid"]

    # =========================================================================
    # FIGURE 20: Multi-Re harmonic hierarchy Pi_k(Re) and power-law scaling
    # =========================================================================
    fig, (ax1, ax2) = plt.subplots(1, 2, figsize=(11.2, 4.2), constrained_layout=True)

    for re_s in ("100", "500", "1000"):
        modes = h256[re_s]["modes"]
        ks = [m["k"] for m in modes]
        pis = [m["Pi_k"] for m in modes]
        fit = sc256[re_s]["k1_to_k6"]
        st = RE_STYLE[re_s]
        lbl = f"$Re={re_s}$ ($\\alpha={fit['alpha']:.2f}$, $R^2={fit['R2']:.3f}$)"
        ax1.plot(ks, pis, color=st["color"], ls=st["ls"], marker=st["marker"],
                 markersize=st["ms"], lw=st["lw"], mec="black", mew=0.6, label=lbl)
        ax2.loglog(ks, pis, color=st["color"], ls=st["ls"], marker=st["marker"],
                   markersize=st["ms"], lw=st["lw"], mec="black", mew=0.6, label=lbl)

    ax1.axhline(1.0, color="black", ls="-", lw=0.9, alpha=0.65, label=r"Regularized uniform lid ($\Pi=1$)")
    ax1.set_xticks([1, 2, 3, 4, 5, 6])
    ax1.set_xlim(0.75, 6.25)
    ax1.set_ylim(0.55, 2.85)
    ax1.set_xlabel(r"Spatial harmonic wavenumber $k$ in $U_k(x) = A_k \sin(k\pi x)$")
    ax1.set_ylabel(r"Normalized dissipation $\Pi_k(Re) = \varepsilon_k / \varepsilon_{\mathrm{ref,reg}}$")
    ax1.set_title(r"(a) Multi-$Re$ harmonic hierarchy ($E^\ast=0.25, N=256$)")
    ax1.grid(True, ls=":", alpha=0.5)
    ax1.legend(loc="upper left", frameon=True, framealpha=0.92, fontsize=7.4)

    # Reference slopes in log-log panel (b)
    k_ref = np.linspace(1.0, 6.0, 100)
    ax2.loglog(k_ref, 0.56 * k_ref**1.0, color="#444444", ls="-", lw=1.0, alpha=0.75, label=r"Stokes limit $\propto k^{1}$")
    ax2.loglog(k_ref, 0.96 * k_ref**0.5, color="#777777", ls="--", lw=1.0, alpha=0.85, label=r"Boundary-layer limit $\propto k^{1/2}$")
    ax2.set_xticks([1, 2, 3, 4, 5, 6])
    ax2.get_xaxis().set_major_formatter(matplotlib.ticker.ScalarFormatter())
    ax2.set_yticks([0.7, 1.0, 1.5, 2.0, 2.5])
    ax2.get_yaxis().set_major_formatter(matplotlib.ticker.ScalarFormatter())
    ax2.set_xlabel(r"Spatial harmonic wavenumber $k$")
    ax2.set_ylabel(r"Normalized dissipation $\Pi_k(Re)$ (log scale)")
    ax2.set_title(r"(b) Viscous-to-inertial scaling transition $\Pi_k \sim C(Re)\,k^{\alpha(Re)}$")
    ax2.grid(True, which="both", ls=":", alpha=0.45)
    ax2.legend(loc="lower right", frameon=True, framealpha=0.92, fontsize=7.2)

    save_both(fig, "fig20_harmonic_multi_re.pdf")
    plt.close(fig)

    # =========================================================================
    # FIGURE 21: 3-Grid Spatial Convergence & Dissipation-Layer Resolution
    # =========================================================================
    fig, (ax1, ax2) = plt.subplots(1, 2, figsize=(11.2, 4.2), constrained_layout=True)

    # Panel (a): Pi_k across N=128, 256, 512 at Re=500 (from gci_3grid + raw files)
    case_styles = {
        "k1": dict(color="#1f77b4", ls="-",  marker="o", label=r"$k=1$"),
        "k2": dict(color="#d62728", ls="--", marker="s", label=r"$k=2$"),
        "k4": dict(color="#2ca02c", ls="-.", marker="^", label=r"$k=4$"),
        "k6": dict(color="#9467bd", ls=":",  marker="D", label=r"$k=6$"),
    }
    gci_500 = {g["case"]: g for g in gci if g["Re"] == 500}
    for c, st in case_styles.items():
        if c in gci_500 and "Pi512" in gci_500[c]:
            g = gci_500[c]
            ns = [128, 256, 512]
            pis = [g["Pi128"], g["Pi256"], g["Pi512"]]
            gci_txt = f" (GCI={g['Pi_gci_pct']:.1f}%)" if np.isfinite(g["Pi_gci_pct"]) else ""
            ax1.plot(ns, pis, color=st["color"], ls=st["ls"], marker=st["marker"],
                     ms=5.8, lw=1.6, mec="black", mew=0.6, label=st["label"] + gci_txt)
        else:
            # Fallback to N=128, 256 if N=512 still running
            r128_p = os.path.join(INDIR, f"scalars_{c}_Re500_N128.json")
            r256_p = os.path.join(INDIR, f"scalars_{c}_Re500_N256.json")
            u128_p = os.path.join(INDIR, "scalars_uniform_smooth_Re500_N128.json")
            u256_p = os.path.join(INDIR, "scalars_uniform_smooth_Re500_N256.json")
            if all(os.path.exists(p) for p in (r128_p, r256_p, u128_p, u256_p)):
                pi128 = json.load(open(r128_p))["eps"] / json.load(open(u128_p))["eps"]
                pi256 = json.load(open(r256_p))["eps"] / json.load(open(u256_p))["eps"]
                ax1.plot([128, 256], [pi128, pi256], color=st["color"], ls=st["ls"], marker=st["marker"],
                         ms=5.8, lw=1.6, mec="black", mew=0.6, label=st["label"])

    ax1.axhline(1.0, color="black", ls="-", lw=0.8, alpha=0.5)
    ax1.set_xticks([128, 256, 512])
    ax1.set_xlim(100, 540)
    ax1.set_xlabel(r"Grid resolution $N$ ($N\times N$ lattice)")
    ax1.set_ylabel(r"Normalized dissipation $\Pi_k = \varepsilon_k / \varepsilon_{\mathrm{ref,reg}}$")
    ax1.set_title(r"(a) Grid convergence of $\Pi_k$ at $Re=500, E^\ast=0.25$")
    ax1.grid(True, ls=":", alpha=0.5)
    ax1.legend(loc="center right", frameon=True, framealpha=0.92, fontsize=7.6)

    # Panel (b): Dissipation-layer resolution N_{delta,k} = delta_{90,k}/dy at N=256
    for re_s in ("100", "500", "1000"):
        modes = h256[re_s]["modes"]
        ks = [m["k"] for m in modes]
        nd = [m["N_delta_90"] for m in modes]
        st = RE_STYLE[re_s]
        ax2.plot(ks, nd, color=st["color"], ls=st["ls"], marker=st["marker"],
                 ms=5.8, lw=1.6, mec="black", mew=0.6, label=st["label"])

    ax2.axhline(20.0, color="black", ls="-", lw=1.0, alpha=0.7, label=r"20-cell resolution target")
    ax2.axhline(15.0, color="#666666", ls=":", lw=1.0, label=r"15-cell minimum")
    ax2.set_xticks([1, 2, 3, 4, 5, 6])
    ax2.set_xlim(0.75, 6.25)
    ax2.set_ylim(0.0, 86.0)
    ax2.set_xlabel(r"Spatial harmonic wavenumber $k$")
    ax2.set_ylabel(r"Cells in 90\% dissipation layer $N_{\delta,k} = \delta_{90,k}/\Delta y$")
    ax2.set_title(r"(b) Upper-wall dissipation-layer resolution ($N=256$)")
    ax2.grid(True, ls=":", alpha=0.5)
    ax2.legend(loc="upper right", frameon=True, framealpha=0.92, fontsize=7.6)

    save_both(fig, "fig21_harmonic_convergence.pdf")
    plt.close(fig)

    # =========================================================================
    # FIGURE 22: 5-Region Dissipation Migration & (K_k, Z_k) Mechanism
    # =========================================================================
    fig, (ax1, ax2) = plt.subplots(1, 2, figsize=(11.2, 4.2), constrained_layout=True)

    # Panel (a): Lid+Corners vs Core share (%) vs k for Re=100, 500, 1000
    for re_s in ("100", "500", "1000"):
        modes = h256[re_s]["modes"]
        ks = [m["k"] for m in modes]
        top_share = [m["lid_pct"] + m["corners_pct"] for m in modes]
        core_share = [m["core_pct"] for m in modes]
        st = RE_STYLE[re_s]
        ax1.plot(ks, top_share, color=st["color"], ls=st["ls"], marker=st["marker"],
                 ms=5.6, lw=1.6, mec="black", mew=0.6, label=f"$Re={re_s}$ (lid + corners)")
        ax1.plot(ks, core_share, color=st["color"], ls=st["ls"], marker=st["marker"],
                 ms=5.2, lw=1.2, mfc="white", mec=st["color"], mew=1.2, alpha=0.9,
                 label=f"$Re={re_s}$ (interior core)")

    ax1.set_xticks([1, 2, 3, 4, 5, 6])
    ax1.set_xlim(0.75, 6.25)
    ax1.set_ylim(0.0, 96.0)
    ax1.set_xlabel(r"Spatial harmonic wavenumber $k$")
    ax1.set_ylabel(r"Regional share of total dissipation (\%)")
    ax1.set_title(r"(a) Confinement of dissipation near the lid ($N=256$)")
    ax1.grid(True, ls=":", alpha=0.5)
    ax1.legend(loc="center right", frameon=True, framealpha=0.92, fontsize=6.9, ncol=2)

    # Panel (b): Kinetic energy K_k (filled markers, left y) & Enstrophy Z_k (open markers, right y)
    ax2_r = ax2.twinx()
    lines_l, lines_r = [], []
    for re_s in ("100", "500", "1000"):
        modes = h256[re_s]["modes"]
        ks = [m["k"] for m in modes]
        Ks = [1e2 * m["K"] for m in modes]
        Zs = [m["Z"] for m in modes]
        st = RE_STYLE[re_s]
        l1, = ax2.plot(ks, Ks, color=st["color"], ls=st["ls"], marker=st["marker"],
                       ms=5.6, lw=1.6, mec="black", mew=0.6, label=f"$K_k$, $Re={re_s}$")
        l2, = ax2_r.plot(ks, Zs, color=st["color"], ls=st["ls"], marker=st["marker"],
                         ms=5.6, lw=1.2, mfc="white", mec=st["color"], mew=1.2, label=f"$Z_k$, $Re={re_s}$")
        lines_l.append(l1)
        lines_r.append(l2)

    ax2.set_xticks([1, 2, 3, 4, 5, 6])
    ax2.set_xlim(0.75, 6.25)
    ax2.set_ylim(0.0, 1.45)
    ax2_r.set_ylim(0.0, 13.5)
    ax2.set_xlabel(r"Spatial harmonic wavenumber $k$")
    ax2.set_ylabel(r"Kinetic energy $10^2\,K_k$ (filled markers)")
    ax2_r.set_ylabel(r"Enstrophy $Z_k$ (open markers)")
    ax2.set_title(r"(b) Inverse $K_k$–$Z_k$ trade-off across $Re=100, 500, 1000$")
    ax2.grid(True, ls=":", alpha=0.5)
    all_lines = lines_l + lines_r
    ax2.legend(all_lines, [l.get_label() for l in all_lines],
               loc="upper center", frameon=True, framealpha=0.92, fontsize=6.9, ncol=2)

    save_both(fig, "fig22_harmonic_spatial_decomp.pdf")
    plt.close(fig)


if __name__ == "__main__":
    main()
