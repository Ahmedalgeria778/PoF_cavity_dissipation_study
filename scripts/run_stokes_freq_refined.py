# -*- coding: utf-8 -*-
"""Resolution-matched Stokes frequency test: n=2 at N=384 and n=4 at N=512
so that delta_n / dx >= 9 cells across n=1 (N=192 or N=256), n=2 (N=384), n=4 (N=512).
"""
import os, sys, json, time
import numpy as np

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.dirname(HERE)
sys.path.insert(0, HERE)
from run_stokes_frequency_test import run_harmonic

def main():
    out_dir = os.path.join(ROOT, "results", "12_stokes_freq_test")
    os.makedirs(out_dir, exist_ok=True)
    out_path = os.path.join(out_dir, "stokes_freq_refined.json")
    results = []
    for n_harm, N in [(2, 384), (4, 512)]:
        res = run_harmonic(n_harm, Re=500, N=N, E_star=0.25, warm_periods=10, cap_periods=6)
        results.append(res)
        with open(out_path, "w") as f:
            json.dump(results, f, indent=2)
    print("DONE stokes_freq_refined.json", flush=True)

if __name__ == "__main__":
    main()
