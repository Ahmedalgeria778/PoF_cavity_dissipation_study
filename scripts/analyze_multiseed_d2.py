# -*- coding: utf-8 -*-
"""Analyze multi-seed MRT-LBM D2 captures against pre-registered criteria.

Evaluates every completed capture in results/13_multiseed_d2/captures/ together
with the three baseline D2 captures in results/09_d2_capture/ (B1_ref, B2_ref, B3_ref).
"""
import csv
import json
import os
import sys
import numpy as np

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
import lid_command as L

ROOT = os.path.abspath(os.path.join(HERE, ".."))
BASE_DIR = os.path.join(ROOT, "results", "13_multiseed_d2")
CAP_DIR = os.path.join(BASE_DIR, "captures")
D2_REF_DIR = os.path.join(ROOT, "results", "09_d2_capture")


def local_phi_grad(ux, uy, Re=500.0):
    N = ux.shape[0]
    h = 1.0 / (N - 1)
    dux = np.gradient(ux, h, axis=1)
    duy = np.gradient(ux, h, axis=0)
    dvx = np.gradient(uy, h, axis=1)
    dvy = np.gradient(uy, h, axis=0)
    S11 = dux
    S22 = dvy
    S12 = 0.5 * (duy + dvx)
    return (2.0 / Re) * (S11**2 + S22**2 + 2.0 * S12**2)


def region_masks(N, delta_c=0.10, delta_w=0.05):
    x = np.linspace(0.0, 1.0, N)
    y = np.linspace(0.0, 1.0, N)
    X, Y = np.meshgrid(x, y)
    corners = (Y >= 1.0 - delta_c) & ((X <= delta_c) | (X >= 1.0 - delta_c))
    lid = (Y >= 1.0 - delta_w) & (~corners)
    side = ((X <= delta_w) | (X >= 1.0 - delta_w)) & (~corners) & (~lid)
    bottom = (Y <= delta_w) & (~side) & (~corners) & (~lid)
    core = (~corners) & (~lid) & (~side) & (~bottom)
    return {"corners": corners, "lid": lid, "side": side, "bottom": bottom, "core": core}


def integrate_regions(phi, masks):
    N = phi.shape[0]
    h = 1.0 / (N - 1)
    w = np.ones(N)
    w[0] = w[-1] = 0.5
    W = np.outer(w, w) * (h * h)
    tot = float(np.sum(phi * W))
    reg = {k: float(np.sum(phi * W * m)) for k, m in masks.items()}
    return tot, reg


def classify_hydro(phi_f, J):
    if phi_f < 0.10 and J < 1.15:
        return "B1"
    if phi_f > 0.80 and J > 5.0:
        return "B2"
    if 0.10 <= phi_f <= 0.80 and 1.15 <= J <= 5.0:
        return "B3"
    return "BORDERLINE"


def analyze_capture(npz_path, cmd_entry, criteria):
    d = np.load(npz_path, allow_pickle=True)
    meta = json.loads(str(d["meta"]))
    cyc_eps = np.asarray(d["cyc_eps"], dtype=np.float64)
    D_bar = float(np.mean(d["eps_series"]))
    D_m = float(meta["eps_meanfield"])
    D_f = D_bar - D_m
    Phi_f = D_f / D_bar
    J = D_bar / D_m
    K_bar = float(np.mean(d["K_series"]))
    R_K = float(meta["R_K"])
    P_lid = float(np.mean(d["P_series"]))
    bal_res_pct = 100.0 * (P_lid - D_bar) / D_bar
    E_act = float(np.mean(d["E_act_series_t"]))

    half = len(cyc_eps) // 2
    D_h1 = float(np.mean(cyc_eps[:half]))
    D_h2 = float(np.mean(cyc_eps[half:]))
    half_diff_pct = 100.0 * abs(D_h1 - D_h2) / D_bar

    D_St = float(cmd_entry["D_St_analytic"])
    R_St = D_f / D_St if D_St > 1e-12 else float("nan")

    # 5-region decomposition on 8 phase-averaged fields
    ux_m, uy_m = d["ux_mean"], d["uy_mean"]
    ph_ux, ph_uy = d["phase_ux"], d["phase_uy"]
    N = ux_m.shape[0]
    masks = region_masks(N)
    phi_m = local_phi_grad(ux_m, uy_m, 500.0)
    tot_m, reg_m = integrate_regions(phi_m, masks)
    phi_8 = np.zeros_like(phi_m)
    for p in range(ph_ux.shape[0]):
        phi_8 += local_phi_grad(ph_ux[p], ph_uy[p], 500.0) / ph_ux.shape[0]
    tot_8, reg_8 = integrate_regions(phi_8, masks)
    reg_f = {k: reg_8[k] - reg_m[k] for k in reg_8}
    tot_f_8 = tot_8 - tot_m

    hydro_class = classify_hydro(Phi_f, J)
    pass_E = abs(E_act - 0.25) <= criteria["E_act_tol"]
    pass_bal = abs(bal_res_pct) <= criteria["power_balance_residual_max_pct"]
    pass_stat = half_diff_pct <= criteria["half_window_stationarity_max_pct"]
    pass_class = (hydro_class == cmd_entry["branch"])

    return {
        "cmd_id": cmd_entry["cmd_id"],
        "pinn_branch": cmd_entry["branch"],
        "subfamily": cmd_entry.get("subfamily", ""),
        "src": cmd_entry["src"],
        "seed": cmd_entry["seed"],
        "sha256_short": cmd_entry["sha256"][:12],
        "f_t": cmd_entry["f_t"],
        "f_2": cmd_entry["f_2"],
        "f_1": cmd_entry["f_1"],
        "C3": cmd_entry["C3"],
        "u_max": cmd_entry["u_max_norm"],
        "Re_eff": 500.0 * cmd_entry["u_max_norm"],
        "E_act": E_act,
        "D_bar": D_bar,
        "D_m": D_m,
        "D_f": D_f,
        "Phi_f": Phi_f,
        "J": J,
        "K_bar": K_bar,
        "R_K": R_K,
        "P_lid": P_lid,
        "bal_res_pct": bal_res_pct,
        "half_diff_pct": half_diff_pct,
        "D_St": D_St,
        "R_St": R_St,
        "D_8bin": tot_8,
        "lid_share_pct": 100.0 * reg_8["lid"] / tot_8,
        "core_share_pct": 100.0 * reg_8["core"] / tot_8,
        "corners_share_pct": 100.0 * reg_8["corners"] / tot_8,
        "lid_fluct_share_pct": 100.0 * reg_f["lid"] / tot_f_8 if tot_f_8 > 1e-12 else float("nan"),
        "core_fluct_share_pct": 100.0 * reg_f["core"] / tot_f_8 if tot_f_8 > 1e-12 else float("nan"),
        "hydro_class": hydro_class,
        "pass_E": pass_E,
        "pass_bal": pass_bal,
        "pass_stat": pass_stat,
        "pass_class": pass_class,
        "all_pass": pass_E and pass_bal and pass_stat and pass_class,
        "npz_file": os.path.basename(npz_path),
    }


def main():
    proto = json.load(open(os.path.join(BASE_DIR, "protocol_and_library.json"), encoding="utf-8"))
    criteria = proto["pre_registered_criteria"]

    rows = []
    for br in ("B1", "B2", "B3"):
        for entry in proto["library"][br]:
            cid = entry["cmd_id"]
            cand = os.path.join(CAP_DIR, f"capture_{cid}_D2_N256.npz")
            if not os.path.exists(cand):
                ref = entry.get("matches_existing_d2_ref")
                if ref:
                    br_short = ref.split("_")[0]
                    cand = os.path.join(D2_REF_DIR, f"capture_{br_short}_D2_N256.npz")
            if os.path.exists(cand):
                rows.append(analyze_capture(cand, entry, criteria))

    out_json = os.path.join(BASE_DIR, "multiseed_d2_summary.json")
    with open(out_json, "w", encoding="utf-8") as fh:
        json.dump(rows, fh, indent=2)

    if rows:
        out_csv = os.path.join(BASE_DIR, "multiseed_d2_summary.csv")
        with open(out_csv, "w", newline="", encoding="utf-8") as fh:
            w = csv.DictWriter(fh, fieldnames=list(rows[0].keys()))
            w.writeheader()
            w.writerows(rows)

    print(f"Analyzed {len(rows)} completed D2 captures -> {out_json}")
    for r in rows:
        status = "PASS" if r["all_pass"] else "CHECK"
        print(
            f"[{status}] {r['cmd_id']} ({r['pinn_branch']}->{r['hydro_class']}, {r['subfamily']}): "
            f"ft={r['f_t']:.3f} f2={r['f_2']:.3f} | "
            f"D={r['D_bar']:.5e} Dm={r['D_m']:.5e} Df={r['D_f']:.5e} "
            f"Phi_f={100*r['Phi_f']:.1f}% J={r['J']:.2f} | "
            f"D_St={r['D_St']:.5e} R_St={r['R_St']:.4f} | "
            f"lid={r['lid_share_pct']:.1f}% (fluct {r['lid_fluct_share_pct']:.1f}%) core={r['core_share_pct']:.1f}% | "
            f"res={r['bal_res_pct']:+.2f}% dH={r['half_diff_pct']:.4f}%"
        )


if __name__ == "__main__":
    main()
