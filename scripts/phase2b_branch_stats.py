# -*- coding: utf-8 -*-
"""Compute full command-level branch statistics for Phase 2A + Phase 2B.

Keeps B3a (mixed t/k2) and B3b (k2-dominant modulated) strictly separate.
Uses command-level bootstrap (10,000 resamples) for 95% confidence intervals.
"""
import json
import os
import numpy as np

ROOT = r"C:\Users\user\Documents\data_suivi\pof\resubmission_2026-12-17"
BASE = os.path.join(ROOT, "results", "13_multiseed_d2")


def bootstrap_ci(vals, n_boot=10000, seed=2026):
    arr = np.asarray(vals, dtype=np.float64)
    if len(arr) < 2:
        return [float(arr[0]), float(arr[0])]
    rng = np.random.default_rng(seed)
    idx = rng.integers(0, len(arr), size=(n_boot, len(arr)))
    means = np.mean(arr[idx], axis=1)
    lo, hi = np.percentile(means, [2.5, 97.5])
    return [float(lo), float(hi)]


def bootstrap_diff_ci(a, b, n_boot=10000, seed=2027):
    a = np.asarray(a, dtype=np.float64)
    b = np.asarray(b, dtype=np.float64)
    rng = np.random.default_rng(seed)
    ia = rng.integers(0, len(a), size=(n_boot, len(a)))
    ib = rng.integers(0, len(b), size=(n_boot, len(b)))
    diffs = np.mean(a[ia], axis=1) - np.mean(b[ib], axis=1)
    lo, hi = np.percentile(diffs, [2.5, 97.5])
    pct_pos = float(100.0 * np.mean(diffs > 0.0))
    return {"mean_diff": float(np.mean(a) - np.mean(b)), "ci95": [float(lo), float(hi)], "prob_gt_zero_pct": pct_pos}


def summarize_group(name, rows):
    n = len(rows)
    if n == 0:
        return None
    D = np.array([r["D_bar"] for r in rows])
    Dm = np.array([r["D_m"] for r in rows])
    Df = np.array([r["D_f"] for r in rows])
    Phif = np.array([r["Phi_f"] for r in rows])
    J = np.array([r["J"] for r in rows])
    K = np.array([r["K_bar"] for r in rows])
    RK = np.array([r["R_K"] for r in rows])
    RSt = np.array([r["R_St"] for r in rows])
    res = np.array([r["bal_res_pct"] for r in rows])
    dH = np.array([r["half_diff_pct"] for r in rows])
    lid = np.array([r["lid_share_pct"] for r in rows])
    core = np.array([r["core_share_pct"] for r in rows])
    lidf = np.array([r["lid_fluct_share_pct"] for r in rows])
    coref = np.array([r["core_fluct_share_pct"] for r in rows])

    ddof = 1 if n > 1 else 0
    return {
        "group": name,
        "n": n,
        "cmd_ids": [r["cmd_id"] for r in rows],
        "pass_all_count": int(sum(1 for r in rows if r["all_pass"])),
        "pass_class_count": int(sum(1 for r in rows if r["pass_class"])),
        "pass_bal_count": int(sum(1 for r in rows if r["pass_bal"])),
        "pass_stat_count": int(sum(1 for r in rows if r["pass_stat"])),
        "D_mean": float(np.mean(D)),
        "D_std": float(np.std(D, ddof=ddof)),
        "D_cv_pct": float(100.0 * np.std(D, ddof=ddof) / np.mean(D)),
        "D_median": float(np.median(D)),
        "D_min": float(np.min(D)),
        "D_max": float(np.max(D)),
        "D_ci95": bootstrap_ci(D),
        "Dm_mean": float(np.mean(Dm)),
        "Df_mean": float(np.mean(Df)),
        "Phi_f_mean_pct": float(100.0 * np.mean(Phif)),
        "Phi_f_std_pct": float(100.0 * np.std(Phif, ddof=ddof)),
        "Phi_f_range_pct": [float(100.0 * np.min(Phif)), float(100.0 * np.max(Phif))],
        "J_mean": float(np.mean(J)),
        "J_range": [float(np.min(J)), float(np.max(J))],
        "K_mean": float(np.mean(K)),
        "RK_mean_pct": float(100.0 * np.mean(RK)),
        "R_St_mean": float(np.mean(RSt)),
        "R_St_std": float(np.std(RSt, ddof=ddof)),
        "R_St_range": [float(np.min(RSt)), float(np.max(RSt))],
        "bal_res_range_pct": [float(np.min(res)), float(np.max(res))],
        "half_diff_max_pct": float(np.max(dH)),
        "lid_share_mean_pct": float(np.mean(lid)),
        "core_share_mean_pct": float(np.mean(core)),
        "lid_fluct_mean_pct": float(np.mean(lidf)),
        "core_fluct_mean_pct": float(np.mean(coref)),
    }


def main():
    prereg = json.load(open(os.path.join(BASE, "phase2b_preregistration.json"), encoding="utf-8"))
    rows = json.load(open(os.path.join(BASE, "multiseed_d2_summary.json"), encoding="utf-8"))
    by_id = {r["cmd_id"]: r for r in rows}

    b1_rows = [by_id[c] for c in prereg["B1_selected"] if c in by_id]
    b2_rows = [by_id[c] for c in prereg["B2_selected"] if c in by_id]
    b2_pure = [r for r in b2_rows if r["hydro_class"] == "B2"]
    b3a_rows = [r for r in rows if r["pinn_branch"] == "B3" and r["subfamily"] == "B3_mixed_t_k2"]
    b3b_rows = [r for r in rows if r["pinn_branch"] == "B3" and r["subfamily"] == "B3b_k2_dominant_mod"]

    groups = [
        summarize_group("B1 (all 8 pre-registered)", b1_rows),
        summarize_group("B2 (all 8 pre-registered)", b2_rows),
        summarize_group("B2 (hydro-pure B2 only)", b2_pure),
        summarize_group("B3a (mixed t/k2)", b3a_rows),
        summarize_group("B3b (k2-dominant mod)", b3b_rows),
    ]
    groups = [g for g in groups if g is not None]

    comparisons = {}
    if b1_rows and b2_rows:
        comparisons["B2_all_minus_B1"] = bootstrap_diff_ci(
            [r["D_bar"] for r in b2_rows], [r["D_bar"] for r in b1_rows]
        )
    if b1_rows and b2_pure:
        comparisons["B2_pure_minus_B1"] = bootstrap_diff_ci(
            [r["D_bar"] for r in b2_pure], [r["D_bar"] for r in b1_rows]
        )
    if b1_rows and b3a_rows:
        comparisons["B1_minus_B3a"] = bootstrap_diff_ci(
            [r["D_bar"] for r in b1_rows], [r["D_bar"] for r in b3a_rows]
        )

    out = {"groups": groups, "comparisons": comparisons}
    out_path = os.path.join(BASE, "phase2b_branch_stats.json")
    with open(out_path, "w", encoding="utf-8") as fh:
        json.dump(out, fh, indent=2)

    print(f"Saved -> {out_path}\n")
    for g in groups:
        print(f"=== {g['group']} (N={g['n']}, pass_all={g['pass_all_count']}/{g['n']}, pass_class={g['pass_class_count']}/{g['n']}) ===")
        print(f"  D_bar   = {g['D_mean']:.5e} +/- {g['D_std']:.2e} (CV={g['D_cv_pct']:.2f}%), med={g['D_median']:.5e}, range=[{g['D_min']:.5e}, {g['D_max']:.5e}], CI95=[{g['D_ci95'][0]:.5e}, {g['D_ci95'][1]:.5e}]")
        print(f"  Phi_f   = {g['Phi_f_mean_pct']:.2f}% +/- {g['Phi_f_std_pct']:.2f}% (range {g['Phi_f_range_pct'][0]:.1f}%..{g['Phi_f_range_pct'][1]:.1f}%) | J = {g['J_mean']:.2f} ({g['J_range'][0]:.2f}..{g['J_range'][1]:.2f})")
        print(f"  R_St    = {g['R_St_mean']:.4f} +/- {g['R_St_std']:.4f} (range {g['R_St_range'][0]:.4f}..{g['R_St_range'][1]:.4f}) | R_K = {g['RK_mean_pct']:.2f}%")
        print(f"  Regions = lid {g['lid_share_mean_pct']:.1f}% (fluct {g['lid_fluct_mean_pct']:.1f}%), core {g['core_share_mean_pct']:.1f}% (fluct {g['core_fluct_mean_pct']:.1f}%)")
        print(f"  Balance = [{g['bal_res_range_pct'][0]:+.2f}%, {g['bal_res_range_pct'][1]:+.2f}%] | max half-diff = {g['half_diff_max_pct']:.4f}%\n")

    print("=== Bootstrap Pairwise Differences ===")
    for k, v in comparisons.items():
        print(f"  {k}: diff={v['mean_diff']:+.5e}, CI95=[{v['ci95'][0]:+.5e}, {v['ci95'][1]:+.5e}], P(>0)={v['prob_gt_zero_pct']:.2f}%")


if __name__ == "__main__":
    main()
