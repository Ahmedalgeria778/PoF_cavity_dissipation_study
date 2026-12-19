# -*- coding: utf-8 -*-
"""Phase 4: Multi-Re stationary harmonic hierarchy (k=1..6 + regularized uniform lid)
and stratified 3-grid spatial convergence (N=128, 256, 512) at Re in {100, 500, 1000}, E*=0.25.

Uses the exact validated MRT-LBM solver (lbm_mrt_pinn_validation.LBM_MRT_Solver).
Computes eps, K, Z, P_lid, 5-region dissipation decomposition, and delta_90,k / dy.
"""
import argparse
import json
import os
import sys
import time
import numpy as np

if not hasattr(np, "trapz"):
    np.trapz = np.trapezoid

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.abspath(os.path.join(HERE, ".."))
OUTDIR = os.path.join(ROOT, "results", "14_harmonic_multi_re")
os.makedirs(OUTDIR, exist_ok=True)

PAPER2 = os.path.normpath(os.path.join(
    os.path.expanduser("~"),
    "Documents", "travail pc taki_final", "Default Project",
    "papier 2 date_14_09_2026", "Paper2_branch_selection",
))
sys.path.insert(0, PAPER2)
from paper_paths import find_lbm

LBM_DIR = find_lbm()
sys.path.insert(0, LBM_DIR)
from lbm_mrt_pinn_validation import LBM_MRT_Solver

E_TARGET = 0.25


def build_lid_profile(case, N):
    x = np.linspace(0.0, 1.0, N)
    if case == "uniform_smooth":
        delta = 0.05
        u = np.ones(N, dtype=np.float64)
        left = x < delta
        right = x > (1.0 - delta)
        u[left] = 0.5 * (1.0 - np.cos(np.pi * x[left] / delta))
        u[right] = 0.5 * (1.0 - np.cos(np.pi * (1.0 - x[right]) / delta))
    elif case == "uniform":
        u = np.ones(N, dtype=np.float64)
    elif case.startswith("k") and case[1:].isdigit():
        k = int(case[1:])
        u = np.sin(k * np.pi * x)
    else:
        raise ValueError(f"Unknown case: {case}")
    e_raw = float(np.trapz(u * u, x))
    scale = np.sqrt(E_TARGET / e_raw)
    u = u * scale
    e_real = float(np.trapz(u * u, x))
    return u, e_real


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


def compute_diagnostics(ux, uy, u_lid, Re):
    N = ux.shape[0]
    h = 1.0 / (N - 1)
    nu = 1.0 / Re
    dux = np.gradient(ux, h, axis=1)
    duy = np.gradient(ux, h, axis=0)
    dvx = np.gradient(uy, h, axis=1)
    dvy = np.gradient(uy, h, axis=0)
    S11, S22, S12 = dux, dvy, 0.5 * (duy + dvx)
    phi = nu * (2.0 * S11**2 + 2.0 * S22**2 + 4.0 * S12**2)

    w = np.ones(N, dtype=np.float64)
    w[0] = w[-1] = 0.5
    W = np.outer(w, w) * (h * h)
    eps = float(np.sum(phi * W))
    K = float(np.sum(0.5 * (ux**2 + uy**2) * W))
    vort = dvx - duy
    Z = float(np.sum((vort**2) * W))

    # Wall mechanical power at lid (row -1): P_lid = nu * int u_lid * (du/dy)_lid dx
    # Using second-order one-sided derivative at lid y=1: (3 u[-1] - 4 u[-2] + u[-3])/(2h)
    du_dy_lid = (3.0 * ux[-1, :] - 4.0 * ux[-2, :] + ux[-3, :]) / (2.0 * h)
    P_lid = float(nu * np.trapz(u_lid * du_dy_lid, dx=h))
    bal_res_pct = 100.0 * (P_lid - eps) / eps if eps > 0 else float("nan")

    # 5-region spatial decomposition
    masks = region_masks(N)
    reg = {k: float(np.sum(phi * W * m)) for k, m in masks.items()}
    reg_pct = {k: 100.0 * v / eps for k, v in reg.items()}

    # Dissipation-layer thickness delta_90: depth from y=1 containing 90% of upper-half (y>=0.5) dissipation
    x_grid = np.linspace(0.0, 1.0, N)
    y_grid = np.linspace(0.0, 1.0, N)
    phi_y = np.trapz(phi, x_grid, axis=1)  # integral over x at each y
    upper = y_grid >= 0.5
    y_up = y_grid[upper][::-1]       # descending from y=1.0 to 0.5
    phi_up = phi_y[upper][::-1]
    depth = 1.0 - y_up               # distance from lid: 0 to 0.5
    # Cumulative trapezoid integral from lid downward
    cum = np.zeros_like(depth)
    cum[1:] = np.cumsum(0.5 * (phi_up[:-1] + phi_up[1:]) * np.diff(depth))
    tot_up = float(cum[-1])
    target = 0.90 * tot_up
    idx = int(np.searchsorted(cum, target))
    if idx <= 0:
        delta_90 = 0.0
    elif idx >= len(depth):
        delta_90 = float(depth[-1])
    else:
        frac = (target - cum[idx - 1]) / max(cum[idx] - cum[idx - 1], 1e-30)
        delta_90 = float(depth[idx - 1] + frac * (depth[idx] - depth[idx - 1]))
    n_delta_90 = delta_90 / h

    return {
        "eps": eps,
        "K": K,
        "Z": Z,
        "P_lid": P_lid,
        "bal_res_pct": bal_res_pct,
        "regions": reg,
        "regions_pct": reg_pct,
        "delta_90": delta_90,
        "N_delta_90": n_delta_90,
    }


def run_one(case, Re, N, max_iter=None, tol=1e-8, force=False):
    tag = f"{case}_Re{Re}_N{N}"
    json_path = os.path.join(OUTDIR, f"scalars_{tag}.json")
    npz_path = os.path.join(OUTDIR, f"fields_{tag}.npz")
    if os.path.exists(json_path) and os.path.exists(npz_path) and not force:
        print(f"[SKIP] {tag} already computed", flush=True)
        return json.load(open(json_path, encoding="utf-8"))

    if max_iter is None:
        max_iter = {128: 200000, 256: 350000, 512: 300000}.get(N, 300000)

    u_lid, e_real = build_lid_profile(case, N)
    t0 = time.time()
    solver = LBM_MRT_Solver(Re=Re, N=N, lid_profile="uniform", max_iter=max_iter, tol=tol)
    solver.lid_profile = case
    solver.U_lid_norm = np.ascontiguousarray(u_lid, dtype=np.float64)[None, :]
    solver.U_lid2d = solver.U_ref * solver.U_lid_norm
    solver.run(verbose=False)
    elapsed = time.time() - t0

    diag = compute_diagnostics(solver.ux, solver.uy, u_lid, Re)
    rec = {
        "case": case,
        "Re": Re,
        "N": N,
        "E_star": E_TARGET,
        "E_real": e_real,
        "u_max": float(np.max(np.abs(u_lid))),
        "u_rms": float(np.sqrt(e_real)),
        "iters": int(solver.iters),
        "residual": float(solver.last_residual),
        "seconds": round(elapsed, 1),
        **diag,
    }
    np.savez_compressed(
        npz_path,
        ux=solver.ux.astype(np.float32),
        uy=solver.uy.astype(np.float32),
        U_lid=u_lid.astype(np.float64),
    )
    with open(json_path, "w", encoding="utf-8") as fh:
        json.dump(rec, fh, indent=2)
    print(
        f"[DONE] {tag}: eps={rec['eps']:.6e} K={rec['K']:.5e} Z={rec['Z']:.4f} "
        f"lid={rec['regions_pct']['lid']:.1f}% core={rec['regions_pct']['core']:.1f}% "
        f"N_d90={rec['N_delta_90']:.1f} res={rec['bal_res_pct']:+.2f}% "
        f"it={rec['iters']} ({rec['seconds']:.1f}s)",
        flush=True,
    )
    return rec


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--worker", choices=["A", "B", "all"], required=True)
    ap.add_argument("--force", action="store_true")
    args = ap.parse_args()

    all_cases = ["uniform_smooth", "k1", "k2", "k3", "k4", "k5", "k6"]
    rep_cases = ["uniform_smooth", "k1", "k2", "k4", "k6"]

    # Balanced split between Worker A and Worker B (8 threads each):
    # Worker A: Re=100 (N=128, 256, 512) + Re=500 (N=128 for k4,k6; N=256 all; N=512 for k4,k6)
    queue_A = (
        [(c, 100, 128) for c in all_cases]
        + [(c, 100, 256) for c in all_cases]
        + [(c, 500, 128) for c in ["uniform_smooth", "k1", "k2", "k4", "k6"]]
        + [(c, 500, 256) for c in all_cases]
        + [(c, 100, 512) for c in rep_cases]
        + [(c, 500, 512) for c in ["k4", "k6"]]
    )
    # Worker B: Re=1000 (N=128 rep, N=256 all, N=512 rep) + Re=500 N=512 uniform_smooth, k1, k2 (for fields/delta_90)
    queue_B = (
        [(c, 1000, 128) for c in rep_cases]
        + [(c, 1000, 256) for c in all_cases]
        + [(c, 1000, 512) for c in rep_cases]
        + [(c, 500, 512) for c in ["uniform_smooth", "k1", "k2"]]
    )

    queue = queue_A if args.worker == "A" else (queue_B if args.worker == "B" else queue_A + queue_B)
    for case, Re, N in queue:
        run_one(case, Re, N, force=args.force)


if __name__ == "__main__":
    main()
