# -*- coding: utf-8 -*-
"""Analyze Phase 4 multi-Re harmonic hierarchy (k=1..6 + uniform_smooth)
and stratified 3-grid convergence (N=128, 256, 512) at Re in {100, 500, 1000}, E*=0.25.
"""
import csv
import glob
import json
import os
import numpy as np

ROOT = r"C:\Users\user\Documents\data_suivi\pof\resubmission_2026-12-17"
INDIR = os.path.join(ROOT, "results", "14_harmonic_multi_re")
P1_RAW = os.path.join(ROOT, "results", "p1_gci_iso", "p1_gci_raw.csv")


def load_all():
    data = {}
    # First seed from p1_gci_raw.csv for Re=500 N=512 (uniform_smooth, k1, k2)
    if os.path.exists(P1_RAW):
        with open(P1_RAW, encoding="utf-8") as fh:
            for r in csv.DictReader(fh):
                c = r["case"]
                if c in ("uniform_smooth", "k1", "k2"):
                    key = (c, int(r["Re"]), int(r["N"]))
                    data[key] = {
                        "case": c,
                        "Re": int(r["Re"]),
                        "N": int(r["N"]),
                        "eps": float(r["eps"]),
                        "K": float(r["K"]),
                        "Z": float(r["Z"]),
                        "iters": int(r["iters"]),
                        "residual": float(r["residual"]),
                        "source": "p1_gci_raw",
                    }
    # Override/add with Phase 4 scalar files
    for fp in glob.glob(os.path.join(INDIR, "scalars_*.json")):
        rec = json.load(open(fp, encoding="utf-8"))
        key = (rec["case"], int(rec["Re"]), int(rec["N"]))
        rec["source"] = "phase4"
        data[key] = rec
    return data


def compute_gci(f1, f2, f3, r=2.0, Fs=1.25):
    """Richardson extrapolation & GCI on 3 grids (f3=coarse 128, f2=med 256, f1=fine 512)."""
    e32 = f2 - f3
    e21 = f1 - f2
    if abs(e21) < 1e-15 or abs(e32) < 1e-15:
        return {"p_obs": float("nan"), "f_ext": f1, "gci_fine_pct": 0.0, "monotone": True}
    ratio = e32 / e21
    if ratio <= 0:
        return {"p_obs": float("nan"), "f_ext": float("nan"), "gci_fine_pct": float("nan"), "monotone": False}
    p = float(np.log(ratio) / np.log(r))
    if p <= 0.05:
        return {"p_obs": p, "f_ext": float("nan"), "gci_fine_pct": float("nan"), "monotone": True}
    f_ext = float(f1 + (f1 - f2) / (r**p - 1.0))
    ea21 = abs((f1 - f2) / f1)
    gci = float(100.0 * Fs * ea21 / (r**p - 1.0))
    return {"p_obs": p, "f_ext": f_ext, "gci_fine_pct": gci, "monotone": True}


def fit_power_law(ks, vals):
    lk = np.log(np.asarray(ks, dtype=float))
    lv = np.log(np.asarray(vals, dtype=float))
    slope, intercept = np.polyfit(lk, lv, 1)
    pred = intercept + slope * lk
    ss_res = float(np.sum((lv - pred) ** 2))
    ss_tot = float(np.sum((lv - np.mean(lv)) ** 2))
    r2 = 1.0 - ss_res / max(ss_tot, 1e-30)
    return {"C": float(np.exp(intercept)), "alpha": float(slope), "R2": float(r2)}


def main():
    data = load_all()
    print(f"Loaded {len(data)} (case, Re, N) records.\n")

    summary = {"hierarchy_N256": {}, "scaling_N256": {}, "gci_3grid": []}

    # 1. Multi-Re hierarchy at N=256 (normalized by uniform_smooth at same Re, N)
    for Re in (100, 500, 1000):
        ref = data.get(("uniform_smooth", Re, 256))
        if not ref:
            continue
        eps_ref = ref["eps"]
        print(f"=== Re={Re}, N=256 (eps_ref_reg = {eps_ref:.6e}) ===")
        rows = []
        ks, pis = [], []
        for k in range(1, 7):
            c = f"k{k}"
            r = data.get((c, Re, 256))
            if not r:
                continue
            pi_k = r["eps"] / eps_ref
            ks.append(k)
            pis.append(pi_k)
            reg = r.get("regions_pct", {})
            row = {
                "k": k, "eps": r["eps"], "Pi_k": pi_k, "K": r["K"], "Z": r["Z"],
                "lid_pct": reg.get("lid", float("nan")),
                "core_pct": reg.get("core", float("nan")),
                "corners_pct": reg.get("corners", float("nan")),
                "side_pct": reg.get("side", float("nan")),
                "N_delta_90": r.get("N_delta_90", float("nan")),
                "bal_res_pct": r.get("bal_res_pct", float("nan")),
            }
            rows.append(row)
            print(
                f"  k={k}: eps={r['eps']:.5e} Pi_k={pi_k:.4f} K={r['K']:.4e} Z={r['Z']:.3f} | "
                f"lid={row['lid_pct']:.1f}% core={row['core_pct']:.1f}% corners={row['corners_pct']:.1f}% | "
                f"N_d90={row['N_delta_90']:.1f}"
            )
        summary["hierarchy_N256"][str(Re)] = {"eps_ref_reg": eps_ref, "modes": rows}
        if len(ks) == 6:
            fit_all = fit_power_law(ks, pis)
            fit_26 = fit_power_law(ks[1:], pis[1:])
            summary["scaling_N256"][str(Re)] = {"k1_to_k6": fit_all, "k2_to_k6": fit_26}
            print(
                f"  Power-law Pi_k ~ C k^alpha: "
                f"[k=1..6] C={fit_all['C']:.3f}, alpha={fit_all['alpha']:.3f}, R2={fit_all['R2']:.4f} | "
                f"[k=2..6] C={fit_26['C']:.3f}, alpha={fit_26['alpha']:.3f}, R2={fit_26['R2']:.4f}\n"
            )

    # 2. 3-Grid GCI (128, 256, 512) wherever all 3 grids exist
    print("=== 3-Grid GCI (N = 128, 256, 512) ===")
    for Re in (100, 500, 1000):
        ref128 = data.get(("uniform_smooth", Re, 128))
        ref256 = data.get(("uniform_smooth", Re, 256))
        ref512 = data.get(("uniform_smooth", Re, 512))
        for c in ("uniform_smooth", "k1", "k2", "k4", "k6"):
            r128 = data.get((c, Re, 128))
            r256 = data.get((c, Re, 256))
            r512 = data.get((c, Re, 512))
            if r128 and r256 and r512:
                g_eps = compute_gci(r512["eps"], r256["eps"], r128["eps"])
                entry = {
                    "Re": Re, "case": c,
                    "eps128": r128["eps"], "eps256": r256["eps"], "eps512": r512["eps"],
                    "eps_p_obs": g_eps["p_obs"], "eps_gci_pct": g_eps["gci_fine_pct"],
                }
                if c != "uniform_smooth" and ref128 and ref256 and ref512:
                    pi128 = r128["eps"] / ref128["eps"]
                    pi256 = r256["eps"] / ref256["eps"]
                    pi512 = r512["eps"] / ref512["eps"]
                    g_pi = compute_gci(pi512, pi256, pi128)
                    entry.update({
                        "Pi128": pi128, "Pi256": pi256, "Pi512": pi512,
                        "Pi_p_obs": g_pi["p_obs"], "Pi_gci_pct": g_pi["gci_fine_pct"],
                    })
                    pi_str = f" | Pi: {pi128:.4f} -> {pi256:.4f} -> {pi512:.4f} (p={g_pi['p_obs']:.2f}, GCI={g_pi['gci_fine_pct']:.2f}%)"
                else:
                    pi_str = ""
                summary["gci_3grid"].append(entry)
                print(
                    f"  Re={Re:4d} {c:14s}: eps {r128['eps']:.5e} -> {r256['eps']:.5e} -> {r512['eps']:.5e} "
                    f"(p={g_eps['p_obs']:.2f}, GCI={g_eps['gci_fine_pct']:.2f}%){pi_str}"
                )

    out_path = os.path.join(INDIR, "phase4_summary.json")
    with open(out_path, "w", encoding="utf-8") as fh:
        json.dump(summary, fh, indent=2)
    print(f"\nSaved -> {out_path}")


if __name__ == "__main__":
    main()
