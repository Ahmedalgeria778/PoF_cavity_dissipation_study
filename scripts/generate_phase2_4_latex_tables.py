# -*- coding: utf-8 -*-
"""Auto-generate publication-grade, margin-safe LaTeX tables for:
  - Main Table 8 (tab:harmonic_multi_re): Multi-Re harmonic hierarchy (k=1..6, Re=100,500,1000, N=256)
  - Main Table 9 (tab:harmonic_gci): 3-grid spatial convergence & GCI (N=128,256,512)
  - Main Table 10 (tab:multiseed_stats): Multi-seed D2 branch statistics (19 independent commands)
  - Supp Table S29 (tab:s29_multiseed_full): Full 19-command individual multi-seed dataset
  - Supp Table S30 (tab:s30_harmonic_full): Complete multi-Re harmonic & GCI dataset
"""
import json
import os
import numpy as np

ROOT = r"C:\Users\user\Documents\data_suivi\pof\resubmission_2026-12-17"
OUT_DIR = os.path.join(ROOT, "supplementary", "data_appendix")
os.makedirs(OUT_DIR, exist_ok=True)


def fmt_sci(x, nd=3):
    if not np.isfinite(x):
        return "---"
    exp = int(np.floor(np.log10(abs(x)))) if x != 0 else 0
    mant = x / (10.0 ** exp)
    return f"${mant:.{nd}f}\\times 10^{{{exp}}}$"


def main():
    p4 = json.load(open(os.path.join(ROOT, "results", "14_harmonic_multi_re", "phase4_summary.json"), encoding="utf-8"))
    ms_rows = json.load(open(os.path.join(ROOT, "results", "13_multiseed_d2", "multiseed_d2_summary.json"), encoding="utf-8"))
    ms_stats = json.load(open(os.path.join(ROOT, "results", "13_multiseed_d2", "phase2b_branch_stats.json"), encoding="utf-8"))

    # -------------------------------------------------------------------------
    # 1. Main Table: Multi-Re Harmonic Hierarchy (tab:harmonic_multi_re)
    # -------------------------------------------------------------------------
    lines = [
        r"\begin{table*}[t]",
        r"\centering",
        r"\caption{Multi-Reynolds harmonic hierarchy for stationary sinusoidal wall actuation $U_k(x)=A_k\sin(k\pi x)$ ($k=1,\ldots,6$) at matched actuation norm $E^\ast=0.25$ and $N=256$, normalized by the regularized uniform lid ($\delta=0.05$ raised-cosine corner taper) at the same $Re$ ($\varepsilon_{\mathrm{ref,reg}}=3.191\times 10^{-2}$, $8.171\times 10^{-3}$, and $4.955\times 10^{-3}$ at $Re=100, 500, 1000$). $K_k$ is the kinetic energy, $Z_k$ the enstrophy, ``Top'' the combined lid-layer plus top-corner share of dissipation, ``Core'' the interior core share, and $N_{\delta,k}=\delta_{90,k}/\Delta y$ the number of lattice cells spanning $90\%$ of the upper-half dissipation layer. Bottom rows report power-law fits $\Pi_k(Re)\sim C(Re)\,k^{\alpha(Re)}$ over $k=1\text{--}6$.}",
        r"\label{tab:harmonic_multi_re}",
        r"\scriptsize",
        r"\setlength{\tabcolsep}{3.5pt}",
        r"\resizebox{\textwidth}{!}{%",
        r"\begin{tabular}{ccccccccccccccc}",
        r"\toprule",
        r" & \multicolumn{4}{c}{$Re=100$} & \multicolumn{5}{c}{$Re=500$} & \multicolumn{5}{c}{$Re=1000$} \\",
        r"\cmidrule(lr){2-5}\cmidrule(lr){6-10}\cmidrule(lr){11-15}",
        r"$k$ & $\Pi_k$ & $10^2 K_k$ & $Z_k$ & Top/Core (\%) & $\Pi_k$ & $10^2 K_k$ & $Z_k$ & Top/Core (\%) & $N_{\delta,k}$ & $\Pi_k$ & $10^2 K_k$ & $Z_k$ & Top/Core (\%) & $N_{\delta,k}$ \\",
        r"\midrule",
    ]
    h256 = p4["hierarchy_N256"]
    for idx in range(6):
        m100 = h256["100"]["modes"][idx]
        m500 = h256["500"]["modes"][idx]
        m1000 = h256["1000"]["modes"][idx]
        k = m100["k"]
        t100 = m100["lid_pct"] + m100["corners_pct"]
        t500 = m500["lid_pct"] + m500["corners_pct"]
        t1000 = m1000["lid_pct"] + m1000["corners_pct"]
        lines.append(
            f"{k} & {m100['Pi_k']:.3f} & {100*m100['K']:.3f} & {m100['Z']:.2f} & {t100:.1f}/{m100['core_pct']:.1f} & "
            f"{m500['Pi_k']:.3f} & {100*m500['K']:.3f} & {m500['Z']:.2f} & {t500:.1f}/{m500['core_pct']:.1f} & {m500['N_delta_90']:.1f} & "
            f"{m1000['Pi_k']:.3f} & {100*m1000['K']:.3f} & {m1000['Z']:.2f} & {t1000:.1f}/{m1000['core_pct']:.1f} & {m1000['N_delta_90']:.1f} \\\\"
        )
    sc = p4["scaling_N256"]
    f100, f500, f1000 = sc["100"]["k1_to_k6"], sc["500"]["k1_to_k6"], sc["1000"]["k1_to_k6"]
    lines += [
        r"\midrule",
        f"Fit & \\multicolumn{{4}}{{c}}{{$C={f100['C']:.3f},\\;\\alpha={f100['alpha']:.3f}\\;(R^2={f100['R2']:.4f})$}} & "
        f"\\multicolumn{{5}}{{c}}{{$C={f500['C']:.3f},\\;\\alpha={f500['alpha']:.3f}\\;(R^2={f500['R2']:.4f})$}} & "
        f"\\multicolumn{{5}}{{c}}{{$C={f1000['C']:.3f},\\;\\alpha={f1000['alpha']:.3f}\\;(R^2={f1000['R2']:.4f})$}} \\\\",
        r"\bottomrule",
        r"\end{tabular}}",
        r"\end{table*}",
    ]
    open(os.path.join(OUT_DIR, "main_table_harmonic_multi_re.tex"), "w", encoding="utf-8").write("\n".join(lines) + "\n")

    # -------------------------------------------------------------------------
    # 2. Main Table: 3-Grid Harmonic Convergence & GCI (tab:harmonic_gci)
    # -------------------------------------------------------------------------
    glines = [
        r"\begin{table*}[t]",
        r"\centering",
        r"\caption{Three-grid spatial convergence ($N\in\{128, 256, 512\}$) and Grid Convergence Index ($\mathrm{GCI}_{512}$, $F_s=1.25$) for the regularized uniform lid ($\delta=0.05$) and representative harmonics $k\in\{1,2,4,6\}$ at $E^\ast=0.25$. Both absolute dissipation $\varepsilon$ and normalized ratio $\Pi_k=\varepsilon_k/\varepsilon_{\mathrm{ref,reg}}$ are evaluated independently.}",
        r"\label{tab:harmonic_gci}",
        r"\scriptsize",
        r"\setlength{\tabcolsep}{4pt}",
        r"\resizebox{\textwidth}{!}{%",
        r"\begin{tabular}{llccccccccccc}",
        r"\toprule",
        r"$Re$ & Control & $\varepsilon_{128}$ & $\varepsilon_{256}$ & $\varepsilon_{512}$ & $p_{\mathrm{obs}}(\varepsilon)$ & $\mathrm{GCI}_{512}(\varepsilon)$ (\%) & $\Pi_{128}$ & $\Pi_{256}$ & $\Pi_{512}$ & $p_{\mathrm{obs}}(\Pi)$ & $\mathrm{GCI}_{512}(\Pi)$ (\%) \\",
        r"\midrule",
    ]
    cname_map = {
        "uniform_smooth": r"Reg.\ uniform ($\delta=0.05$)",
        "k1": r"$k=1$ ($\sin\pi x$)",
        "k2": r"$k=2$ ($\sin 2\pi x$)",
        "k4": r"$k=4$ ($\sin 4\pi x$)",
        "k6": r"$k=6$ ($\sin 6\pi x$)",
    }
    for g in p4["gci_3grid"]:
        p_e = f"{g['eps_p_obs']:.2f}" if np.isfinite(g["eps_p_obs"]) else "---"
        gci_e = f"{g['eps_gci_pct']:.2f}" if np.isfinite(g["eps_gci_pct"]) else "---"
        if "Pi512" in g:
            pi_str = f"{g['Pi128']:.4f} & {g['Pi256']:.4f} & {g['Pi512']:.4f} & {g['Pi_p_obs']:.2f} & {g['Pi_gci_pct']:.2f}"
        else:
            pi_str = "1.0000 & 1.0000 & 1.0000 & --- & ---"
        glines.append(
            f"{g['Re']} & {cname_map.get(g['case'], g['case'])} & "
            f"{fmt_sci(g['eps128'], 3)} & {fmt_sci(g['eps256'], 3)} & {fmt_sci(g['eps512'], 3)} & "
            f"{p_e} & {gci_e} & {pi_str} \\\\"
        )
    glines += [
        r"\bottomrule",
        r"\end{tabular}}",
        r"\end{table*}",
    ]
    open(os.path.join(OUT_DIR, "main_table_harmonic_gci.tex"), "w", encoding="utf-8").write("\n".join(glines) + "\n")

    # -------------------------------------------------------------------------
    # 3. Main Table: Multi-seed Branch Statistics (tab:multiseed_stats)
    # -------------------------------------------------------------------------
    mlines = [
        r"\begin{table*}[t]",
        r"\centering",
        r"\caption{Multi-seed MRT-LBM validation statistics across $19$ independent PINN commands under the pre-registered D2 protocol ($Re=500, E^\ast=0.25, N=256$, $32$ captured periods). Confidence intervals (95\% CI) are computed via command-level bootstrap ($10\,000$ resamples). $B_{3a}$ (mixed $t/k=2$) and $B_{3b}$ ($k=2$-dominant modulated) are reported separately without pooling. Pairwise bootstrap differences confirm $\overline{D}_{B_2}>\overline{D}_{B_1}$ with $P(\Delta>0)=100\%$ (95\% CI $[+2.10, +3.13]\times 10^{-3}$), whereas $\overline{D}_{B_1}-\overline{D}_{B_{3a}}$ spans zero ($[-0.41, +0.13]\times 10^{-3}$).}",
        r"\label{tab:multiseed_stats}",
        r"\scriptsize",
        r"\setlength{\tabcolsep}{3.2pt}",
        r"\resizebox{\textwidth}{!}{%",
        r"\begin{tabular}{lcccccccccc}",
        r"\toprule",
        r"Branch group & $n$ & $\overline{D}$ (mean $\pm$ SD) & CV (\%) & 95\% CI ($\overline{D}$) & $\Phi_f$ (\%) & $J$ & $R_{\mathrm{St}}$ & Lid/Core (\%) & Lid $D_f$ (\%) & Bal.\ res.\ (\%) \\",
        r"\midrule",
    ]
    glabels = {
        "B1 (all 8 pre-registered)": r"$B_1$ (all pre-reg.)",
        "B2 (all 8 pre-registered)": r"$B_2$ (all pre-reg.)",
        "B2 (hydro-pure B2 only)":   r"$B_2$ (hydro-pure, $f_t\ge 0.97$)",
        "B3a (mixed t/k2)":          r"$B_{3a}$ (mixed $t/k=2$)",
        "B3b (k2-dominant mod)":     r"$B_{3b}$ ($k=2$-dom.\ mod.)",
    }
    for g in ms_stats["groups"]:
        lbl = glabels.get(g["group"], g["group"])
        d_str = f"$( {100*g['D_mean']:.3f} \\pm {100*g['D_std']:.3f} )\\times 10^{{-2}}$" if g["n"] > 1 else f"${100*g['D_mean']:.3f}\\times 10^{{-2}}$"
        cv_str = f"{g['D_cv_pct']:.2f}" if g["n"] > 1 else "---"
        ci_str = f"$[{100*g['D_ci95'][0]:.3f},\\,{100*g['D_ci95'][1]:.3f}]\\times 10^{{-2}}$" if g["n"] > 1 else "---"
        pf_str = f"${g['Phi_f_mean_pct']:.1f}\\pm{g['Phi_f_std_pct']:.1f}$" if g["n"] > 1 else f"{g['Phi_f_mean_pct']:.1f}"
        rst_str = f"${g['R_St_mean']:.3f}\\pm{g['R_St_std']:.3f}$" if g["n"] > 1 else f"{g['R_St_mean']:.3f}"
        bal_str = f"[{g['bal_res_range_pct'][0]:+.2f}, {g['bal_res_range_pct'][1]:+.2f}]" if g["n"] > 1 else f"{g['bal_res_range_pct'][0]:+.2f}"
        mlines.append(
            f"{lbl} & {g['n']} & {d_str} & {cv_str} & {ci_str} & {pf_str} & {g['J_mean']:.2f} & {rst_str} & "
            f"{g['lid_share_mean_pct']:.1f}/{g['core_share_mean_pct']:.1f} & {g['lid_fluct_mean_pct']:.1f} & {bal_str} \\\\"
        )
    mlines += [
        r"\bottomrule",
        r"\end{tabular}}",
        r"\end{table*}",
    ]
    open(os.path.join(OUT_DIR, "main_table_multiseed_stats.tex"), "w", encoding="utf-8").write("\n".join(mlines) + "\n")

    # -------------------------------------------------------------------------
    # 4. Supp Table: Full 19-Command Multi-Seed Dataset (tab:s29_multiseed_full)
    # -------------------------------------------------------------------------
    slines = [
        r"\begin{table*}[htbp]",
        r"\centering",
        r"\caption{Complete individual diagnostics for all $19$ pre-registered multi-seed MRT-LBM D2 captures at $Re=500, E^\ast=0.25, N=256$ (Phases 2A and 2B). Each command is archived with its normalized Fourier matrix SHA-256 prefix. ``Status'' indicates strict compliance with all pre-registered tolerances ($|\bar E_{\mathrm{act}}-0.25|\le 10^{-4}$, $|\text{res.}|\le 3.0\%$, half-window drift $\Delta H\le 0.5\%$, and hydrodynamic branch bounds).}",
        r"\label{tab:s29_multiseed_full}",
        r"\tiny",
        r"\setlength{\tabcolsep}{2.2pt}",
        r"\resizebox{\textwidth}{!}{%",
        r"\begin{tabular}{llcccccccccccccc}",
        r"\toprule",
        r"Command ID (SHA-256) & PINN$\to$LBM & $f_t$ & $f_2$ & $\overline{D}$ & $D_m$ & $D_f$ & $\Phi_f$ (\%) & $J$ & $R_K$ (\%) & $D_{\mathrm{St}}$ & $R_{\mathrm{St}}$ & Lid $D_f$ (\%) & Core $D_f$ (\%) & Res.\ (\%) & Status \\",
        r"\midrule",
    ]
    for r in ms_rows:
        cid = r["cmd_id"].replace("_", r"\_")
        cls = f"{r['pinn_branch']}$\\to${r['hydro_class']}"
        st = "PASS" if r["all_pass"] else "CHECK"
        slines.append(
            f"\\texttt{{{cid}}} & {cls} & {r['f_t']:.3f} & {r['f_2']:.3f} & "
            f"{fmt_sci(r['D_bar'], 3)} & {fmt_sci(r['D_m'], 2)} & {fmt_sci(r['D_f'], 2)} & "
            f"{100*r['Phi_f']:.1f} & {r['J']:.2f} & {100*r['R_K']:.1f} & "
            f"{fmt_sci(r['D_St'], 2)} & {r['R_St']:.3f} & "
            f"{r['lid_fluct_share_pct']:.1f} & {r['core_fluct_share_pct']:.1f} & "
            f"{r['bal_res_pct']:+.2f} & {st} \\\\"
        )
    slines += [
        r"\bottomrule",
        r"\end{tabular}}",
        r"\end{table*}",
    ]
    open(os.path.join(OUT_DIR, "supp_table_multiseed_full.tex"), "w", encoding="utf-8").write("\n".join(slines) + "\n")
    print("Generated all 4 LaTeX tables in", OUT_DIR)


if __name__ == "__main__":
    main()
