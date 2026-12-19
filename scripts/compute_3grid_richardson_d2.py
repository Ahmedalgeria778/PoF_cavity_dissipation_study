# -*- coding: utf-8 -*-
"""Compute three-grid Richardson extrapolation (N=128, 256, 512; r=2) for
the unsteady D2 branch captures B1, B2, B3 at Re=500, E*=0.25.

Reads:
  results/09_d2_capture/capture_{B1,B2,B3}_D2_N{128,256,512}.npz
Writes:
  results/d2_derived/richardson_3grid_d2.json
  supplementary/data_appendix/p4_table_resolution_n512_supp.tex
"""
import json
import math
import os
import numpy as np

ROOT = os.path.abspath(os.path.join(os.path.dirname(__file__), ".."))
CAP_DIR = os.path.join(ROOT, "results", "09_d2_capture")
OUT_JSON = os.path.join(ROOT, "results", "d2_derived", "richardson_3grid_d2.json")
OUT_TEX = os.path.join(ROOT, "supplementary", "data_appendix", "p4_table_resolution_n512_supp.tex")


def richardson_3grid(f128, f256, f512, r=2.0, Fs=1.25):
    e21 = f512 - f256
    e32 = f256 - f128
    if abs(e21) < 1e-16 or abs(e32) < 1e-16:
        return dict(p_obs=None, f_ext=f512, gci512_pct=0.0, monotone=True)
    ratio = e32 / e21
    monotone = ratio > 0
    if ratio <= 1.0:
        # Either oscillatory or diverging / pre-asymptotic (|e21| >= |e32|)
        return dict(p_obs=None, f_ext=None, gci512_pct=None, monotone=monotone, step_ratio=ratio)
    p_obs = math.log(ratio) / math.log(r)
    f_ext = f512 + e21 / (r**p_obs - 1.0)
    gci512_pct = 100.0 * Fs * abs(e21 / f512) / (r**p_obs - 1.0)
    return dict(p_obs=p_obs, f_ext=f_ext, gci512_pct=gci512_pct, monotone=monotone, step_ratio=ratio)


def load_case(case, N):
    p = os.path.join(CAP_DIR, f"capture_{case}_D2_N{N}.npz")
    d = np.load(p, allow_pickle=True)
    m = json.loads(str(d["meta"]))
    D = float(m["eps_cycle_mean"])
    Dm = float(m["eps_meanfield"])
    Df = D - Dm
    K = float(m["K_cycle_mean"])
    P = float(m["P_cycle_mean"])
    res_pct = 100.0 * (P - D) / D
    share_pct = 100.0 * Df / D
    off_pct = 100.0 * float(m["lid_max_error"])
    return dict(N=N, D=D, Dm=Dm, Df=Df, share_pct=share_pct, K=K, P=P, res_pct=res_pct, off_pct=off_pct)


def fmt_sci(v):
    if v is None:
        return "---"
    exp = int(math.floor(math.log10(abs(v))))
    mant = v / (10.0**exp)
    return f"${mant:.2f}\\times 10^{{{exp}}}$"


def main():
    results = {}
    for case in ["B1", "B2", "B3"]:
        g128 = load_case(case, 128)
        g256 = load_case(case, 256)
        g512 = load_case(case, 512)
        rD = richardson_3grid(g128["D"], g256["D"], g512["D"])
        rDm = richardson_3grid(g128["Dm"], g256["Dm"], g512["Dm"])
        rDf = richardson_3grid(g128["Df"], g256["Df"], g512["Df"])
        rK = richardson_3grid(g128["K"], g256["K"], g512["K"])
        results[case] = dict(N128=g128, N256=g256, N512=g512, richardson_D=rD, richardson_Dm=rDm, richardson_Df=rDf, richardson_K=rK)
        print(f"{case}: D128={g128['D']:.6e}, D256={g256['D']:.6e}, D512={g512['D']:.6e} | p_obs={rD['p_obs']} | D_ext={rD['f_ext']} | GCI512={rD['gci512_pct']}%")
        print(f"    share: 128={g128['share_pct']:.2f}%, 256={g256['share_pct']:.2f}%, 512={g512['share_pct']:.2f}% | res: {g128['res_pct']:.2f}%, {g256['res_pct']:.2f}%, {g512['res_pct']:.2f}%")

    os.makedirs(os.path.dirname(OUT_JSON), exist_ok=True)
    with open(OUT_JSON, "w", encoding="utf-8") as fh:
        json.dump(results, fh, indent=2)
    print("Wrote", OUT_JSON)


if __name__ == "__main__":
    main()
