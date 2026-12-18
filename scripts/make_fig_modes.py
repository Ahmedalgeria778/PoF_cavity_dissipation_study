# -*- coding: utf-8 -*-
"""Figures 1 & 2 of the manuscript (physics-first version).

Fig. 1  (a) controlled-cavity geometry with distributed wall actuation;
        (b) the five stationary lid profiles compared at a common actuation norm.
Fig. 2  spatio-temporal signature of the three identified branches:
        U_lid(x,t) over one forcing period (a-c), the instantaneous actuation
        norm (d) and the time-mean profile with its temporal standard
        deviation (e). The panel titles carry the modal fractions (f2, ft)
        of Supp. Sec. S2.2, computed by scripts/lid_modal_fractions.py.

Reads raw data from:
  results/09_d2_capture/capture_B{1,2,3}_D2_N256.npz   (key U_lid_native)

Outputs to:
  figures/fig01_modes.pdf/.png
  figures/fig02_signatures.pdf/.png
"""
import os

import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
import numpy as np
from matplotlib.patches import FancyArrowPatch, Rectangle

HERE = os.path.dirname(os.path.abspath(__file__))
REPO = os.path.abspath(os.path.join(HERE, ".."))
CAP = os.path.join(REPO, "results", "09_d2_capture")
OUT = os.path.join(REPO, "figures")

import sys

if HERE not in sys.path:
    sys.path.insert(0, HERE)
import lid_modal_fractions as lidmodal  # noqa: E402


def lid_series(case):
    """Imposed lid series of the D2 campaign, (t, x), cavity units."""
    d = np.load(os.path.join(CAP, f"capture_{case}_D2_N256.npz"),
                allow_pickle=True)
    return np.asarray(d["U_lid_native"], dtype=np.float64)

plt.rcParams.update({
    "font.size": 9,
    "font.family": "serif",
    "mathtext.fontset": "cm",
    "axes.linewidth": 0.8,
    "pdf.fonttype": 42,
    "ps.fonttype": 42,
})

E_STAR = 0.25
DELTA = 0.05


def taper(N=400):
    x = np.linspace(0.0, 1.0, N)
    raw = np.ones(N)
    left = x < DELTA
    right = x > 1.0 - DELTA
    raw[left] = 0.5 * (1.0 - np.cos(np.pi * x[left] / DELTA))
    raw[right] = 0.5 * (1.0 - np.cos(np.pi * (1.0 - x[right]) / DELTA))
    return x, raw


def scaled(raw, x, e=E_STAR):
    e_raw = np.trapezoid(raw ** 2, x)
    return raw * np.sqrt(e / e_raw)


def b1_mean_profile():
    U = lid_series("B1")
    x = np.linspace(0.0, 1.0, U.shape[1])
    u = U.mean(axis=0)
    return x, u * np.sqrt(E_STAR / np.trapezoid(u ** 2, x))


def modal_fractions(U):
    """Modal fractions on the rule of Supp. Sec. S2.2, computed by the same
    routine that writes results/d2_derived/lid_modal_fractions.json."""
    x = np.linspace(0.0, 1.0, U.shape[1])
    emn = lidmodal.modal_energies(U, x)
    r = lidmodal.fractions(emn)
    return dict(f1=r["f1"], f2=r["f2"], fhi=r["f_hi"], ft=r["f_t"],
                tot=r["E_total"], emn=emn)


# ----------------------------------------------------------------------
# Fig. 1: geometry + stationary profiles
# ----------------------------------------------------------------------
def make_fig01():
    fig = plt.figure(figsize=(7.1, 3.15))
    gs = fig.add_gridspec(1, 2, width_ratios=[1.0, 1.18], wspace=0.30)

    ax = fig.add_subplot(gs[0, 0])
    ax.set_aspect("equal")
    ax.add_patch(Rectangle((0, 0), 1, 1, fill=True, facecolor="0.97",
                           edgecolor="0.25", lw=1.1, zorder=1))
    th = np.linspace(0, 2 * np.pi, 200)
    ax.plot(0.50 + 0.30 * np.cos(th), 0.54 + 0.30 * np.sin(th),
            color="0.78", lw=0.8, ls="-", zorder=2)
    xg = np.linspace(0.04, 0.96, 15)
    prof = np.sin(2 * np.pi * xg)
    for xx, pp in zip(xg, prof):
        ax.add_patch(FancyArrowPatch(
            (xx, 1.02),
            (xx, 1.02 + 0.20 * np.sign(pp) * abs(pp)),
            arrowstyle="-|>", mutation_scale=7,
            color="tab:red" if pp >= 0 else "tab:blue",
            lw=1.0, zorder=3))
    ax.axhline(1.0, color="0.25", lw=1.4, zorder=4)
    ax.text(0.5, 1.42, r"$U_{\mathrm{lid}}(x,t)$", ha="center", fontsize=10)
    ax.text(0.5, 1.30, r"distributed tangential actuation", ha="center",
            fontsize=7.5, color="0.35")
    ax.text(-0.13, 0.5, r"$y$", va="center", fontsize=9)
    ax.text(0.5, -0.13, r"$x$", ha="center", fontsize=9)
    ax.text(0.5, 0.5, r"$\nabla\cdot\mathbf{u}=0$", ha="center", va="center",
            fontsize=9, color="0.45")
    ax.text(0.5, 0.42,
            r"$\partial_t\mathbf{u}+(\mathbf{u}\cdot\nabla)\mathbf{u}"
            r"=-\nabla p+Re^{-1}\nabla^2\mathbf{u}$",
            ha="center", va="center", fontsize=6.4, color="0.45")
    ax.text(-0.04, 0.5, "no-slip", rotation=90, ha="right", va="center",
            fontsize=7, color="0.3")
    ax.text(1.04, 0.5, "no-slip", rotation=-90, ha="left", va="center",
            fontsize=7, color="0.3")
    ax.text(0.5, -0.04, "no-slip", ha="center", va="top", fontsize=7,
            color="0.3")
    ax.set_xlim(-0.22, 1.22)
    ax.set_ylim(-0.30, 1.52)
    ax.axis("off")
    ax.text(-0.20, 1.46, "(a)", fontsize=10, fontweight="bold")

    ax = fig.add_subplot(gs[0, 1])
    x, raw = taper()
    xs = np.linspace(0.0, 1.0, 256)
    cases = [
        (xs, "uniform lid (sharp)", np.full_like(xs, 0.5),
         dict(color="0.15", ls="--", lw=1.3)),
        (x, "uniform lid, $\\delta=0.05$", scaled(raw, x),
         dict(color="0.45", ls="-.", lw=1.3)),
        (xs, "$k=1$: $\\sin\\pi x$",
         np.sqrt(2 * E_STAR) * np.sin(np.pi * xs),
         dict(color="tab:blue", ls="-", lw=1.6)),
        (xs, "$k=2$: $\\sin 2\\pi x$",
         np.sqrt(2 * E_STAR) * np.sin(2 * np.pi * xs),
         dict(color="tab:red", ls="-", lw=1.6)),
    ]
    xb, ub = b1_mean_profile()
    cases.append((xb, "$B_1$ mean profile", ub,
                  dict(color="tab:green", ls="-", lw=1.8)))
    for xa, lab, u, st in cases:
        ax.plot(xa, u, label=lab, **st)
    ax.axhline(0, color="0.6", lw=0.6, zorder=1)
    ax.set_xlim(0, 1)
    ax.set_ylim(-0.95, 0.95)
    ax.set_xlabel(r"$x/L$")
    ax.set_ylabel(r"$U_{\mathrm{lid}}/U_0$")
    ax.set_title(r"stationary modes at $E_{\mathrm{act}}=0.25$", fontsize=9)
    ax.legend(fontsize=7, loc="lower left", frameon=False, handlelength=2.4)
    ax.text(-0.14, 0.98, "(b)", transform=ax.transAxes, fontsize=10,
            fontweight="bold", va="top")
    umax_vals = []
    for _, _, u, _ in cases:
        umax_vals.append(f"{np.max(np.abs(u)):.2f}")
    ax.text(0.03, 0.95,
            r"$U_{\max}=" + r",\ ".join(umax_vals) + r"$",
            transform=ax.transAxes, fontsize=7, va="top", color="0.3")

    fig.savefig(os.path.join(OUT, "fig01_modes.pdf"), bbox_inches="tight")
    fig.savefig(os.path.join(OUT, "fig01_modes.png"), dpi=320,
                bbox_inches="tight")
    plt.close(fig)
    print("wrote fig01_modes.pdf/png to", OUT)


# ----------------------------------------------------------------------
# Fig. 2: spatio-temporal branch signatures
# ----------------------------------------------------------------------
def make_fig02():
    data = {}
    for b in ["B1", "B2", "B3"]:
        U = lid_series(b)
        d = np.load(os.path.join(CAP, f"capture_{b}_D2_N256.npz"),
                    allow_pickle=True)
        data[b] = dict(U=U, E=np.asarray(d["E_act_native"], dtype=np.float64))
        data[b].update(modal_fractions(U))
        print(b, {k: round(v, 4) for k, v in data[b].items()
                  if k in ("f1", "f2", "fhi", "ft")})

    titles = {
        "B1": r"$B_1$ (Fourier series, $f_2=0.92$, $f_t=0.013$)",
        "B2": r"$B_2$ seed 5 ($f_2=0.00$, $f_t=0.998$)",
        "B3": r"$B_3$ seed 0 ($f_2=0.52$, $f_t=0.448$)",
    }

    fig = plt.figure(figsize=(7.1, 4.6))
    gs = fig.add_gridspec(2, 3, height_ratios=[1.0, 0.85],
                          hspace=0.42, wspace=0.28)

    for j, b in enumerate(["B1", "B2", "B3"]):
        ax = fig.add_subplot(gs[0, j])
        U = data[b]["U"]
        tt = np.arange(U.shape[0]) / U.shape[0]
        im = ax.pcolormesh(tt, np.linspace(0, 1, U.shape[1]), U.T,
                           cmap="RdBu_r", vmin=-1.25, vmax=1.25,
                           shading="auto")
        im.set_rasterized(True)
        ax.set_title(titles[b], fontsize=8)
        ax.set_xlabel(r"$t/T$")
        if j == 0:
            ax.set_ylabel(r"$x/L$")
        else:
            ax.set_yticklabels([])
        ax.text(-0.25, 1.05, "(" + "abc"[j] + ")",
                transform=ax.transAxes, fontsize=9, fontweight="bold")

    cb = fig.colorbar(im, ax=fig.axes[:3], orientation="horizontal",
                      fraction=0.05, pad=0.20, aspect=60)
    cb.set_label(r"$U_{\mathrm{lid}}(x,t)/U_0$ (common scale)", fontsize=8)

    ax = fig.add_subplot(gs[1, 0])
    for b, c, lstyle in zip(["B1", "B2", "B3"],
                            ["tab:green", "tab:purple", "tab:orange"],
                            ["-", "--", "-."]):
        E = data[b]["E"] / E_STAR
        ax.plot(np.arange(E.size) / E.size, E, color=c, ls=lstyle, lw=1.3,
                label=rf"${b}$")
    ax.axhline(1.0, color="0.5", lw=0.7, ls=":")
    ax.set_xlim(0, 1)
    ax.set_ylim(0, 2.45)
    ax.set_xlabel(r"$t/T$")
    ax.set_ylabel(r"$E_{\mathrm{act}}(t)/E^\ast$")
    ax.legend(fontsize=6.5, frameon=False, ncol=3, loc="upper center",
              columnspacing=0.8, handlelength=1.2)
    ax.text(-0.28, 1.02, "(d)", transform=ax.transAxes, fontsize=9,
            fontweight="bold")

    ax = fig.add_subplot(gs[1, 1:3])
    xx = np.linspace(0, 1, 256)
    for b, c, lstyle in zip(["B1", "B2", "B3"],
                            ["tab:green", "tab:purple", "tab:orange"],
                            ["-", "--", "-."]):
        U = data[b]["U"]
        Um = U.mean(axis=0)
        Us = U.std(axis=0)
        ax.plot(xx, Um, color=c, ls=lstyle, lw=1.5,
                label=rf"$\langle U_{{\rm lid}}\rangle$, ${b}$")
        ax.fill_between(xx, Um - Us, Um + Us, color=c, alpha=0.18, lw=0)
    ax.axhline(0, color="0.6", lw=0.6)
    ax.set_xlim(0, 1)
    ax.set_ylim(-0.95, 0.95)
    ax.set_xlabel(r"$x/L$")
    ax.set_ylabel(r"$\langle U_{\mathrm{lid}}\rangle\pm U'_{\mathrm{rms}}$")
    ax.legend(fontsize=6.5, frameon=False, loc="lower left", ncol=1,
              handlelength=1.4)
    ax.text(-0.10, 1.02, "(e)", transform=ax.transAxes, fontsize=9,
            fontweight="bold")
    b2_umax = float(np.abs(data["B2"]["U"].mean(axis=0)).max())
    ax.text(0.52, 0.06,
            rf"$B_2$: $\max|\langle U_{{\mathrm{{lid}}}}\rangle|"
            rf"={b2_umax:.3f}$",
            transform=ax.transAxes, fontsize=6.6, color="0.3")

    fig.savefig(os.path.join(OUT, "fig02_signatures.pdf"),
                bbox_inches="tight")
    fig.savefig(os.path.join(OUT, "fig02_signatures.png"), dpi=320,
                bbox_inches="tight")
    plt.close(fig)
    print("wrote fig02_signatures.pdf/png to", OUT)


if __name__ == "__main__":
    os.makedirs(OUT, exist_ok=True)
    make_fig01()
    make_fig02()
