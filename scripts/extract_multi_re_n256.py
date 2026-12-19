# -*- coding: utf-8 -*-
"""Extract unified N=256 multi-Re D2 summary (Re=100, 500, 1000; 32 periods each)
and write results/multi_re_d2_summary.csv + print LaTeX rows for Table 8 and Table S23.
"""
import csv
import json
import os
import numpy as np

ROOT = r"C:\Users\user\Documents\data_suivi\pof\resubmission_2026-12-17"
DIRS = {
    100: os.path.join(ROOT, "results", "11_multi_re_d2_Re100_N256"),
    500: os.path.join(ROOT, "results", "09_d2_capture"),
    1000: os.path.join(ROOT, "results", "11_multi_re_d2_Re1000_N256"),
}
FT_MAP = {"B1": 0.012161648735501532, "B2": 0.9976833193414729, "B3": 0.44818351205858176}


def fmt_sci(x, nd=2):
    exp = int(np.floor(np.log10(abs(x)))) if x != 0 else 0
    mant = x / (10.0 ** exp)
    return f"${mant:.{nd}f}\\times 10^{{{exp}}}$"


def main():
    rows = []
    for Re in (100, 500, 1000):
        nu = 1.0 / Re
        for br in ("B1", "B2", "B3"):
            p = os.path.join(DIRS[Re], f"capture_{br}_D2_N256.npz")
            d = np.load(p, allow_pickle=True)
            meta = json.loads(str(d["meta"]))
            eps_s = np.asarray(d["eps_series"], dtype=np.float64)
            D_bar = float(np.mean(eps_s))
            D_m = float(meta["eps_meanfield"])
            D_f = D_bar - D_m
            ratio = D_bar / D_m
            fluct_pct = 100.0 * D_f / D_bar
            A_eps = 0.5 * (float(np.max(eps_s)) - float(np.min(eps_s)))
            K_bar = float(np.mean(d["K_series"]))
            R_K_pct = 100.0 * float(meta["R_K"])
            P_lid = float(np.mean(d["P_series"]))
            bal_res_pct = 100.0 * (P_lid - D_bar) / D_bar
            # Single-fundamental Stokes estimate ft * E* * sqrt(nu * pi / 2)
            D_St = FT_MAP[br] * 0.25 * np.sqrt(nu * np.pi / 2.0)
            R_St = D_f / D_St
            rows.append({
                "Re": Re, "N": 256, "Branch": br,
                "Dbar": D_bar, "D_mf": D_m, "D_fluct": D_f,
                "ratio": ratio, "fluct_pct": fluct_pct, "A_eps": A_eps,
                "Kbar": K_bar, "R_K_pct": R_K_pct, "P_lid": P_lid,
                "bal_res_pct": bal_res_pct, "res_pct": bal_res_pct, "D_St": D_St, "R_St": R_St,
            })

    csv_path = os.path.join(ROOT, "results", "multi_re_d2_summary.csv")
    with open(csv_path, "w", newline="", encoding="utf-8") as fh:
        w = csv.DictWriter(fh, fieldnames=list(rows[0].keys()))
        w.writeheader()
        w.writerows(rows)
    print(f"Updated {csv_path}\n")

    print("=== UNIFIED N=256 TABLE 8 / S23 ROWS ===")
    for r in rows:
        print(
            f"Re={r['Re']:4d} {r['Branch']}: D={r['Dbar']:.4e} Dm={r['D_mf']:.4e} "
            f"J={r['ratio']:5.2f} fluct={r['fluct_pct']:5.1f}% A_eps={r['A_eps']:.2e} "
            f"K={r['Kbar']:.3e} RK={r['R_K_pct']:5.1f}% res={r['bal_res_pct']:+5.2f}% "
            f"D_f/D_St={r['R_St']:.2f}"
        )


if __name__ == "__main__":
    main()
