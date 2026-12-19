# -*- coding: utf-8 -*-
"""Phase 1A / Phase 2A-2B: Build SHA-256 PINN command library and pre-register
the multi-seed MRT-LBM D2 validation protocol (Re=500, E*=0.25, N=256).

All selection rules, numerical tolerances, and hydrodynamic classification
criteria are fixed and archived BEFORE inspecting any new LBM results.
"""
import csv
import datetime
import hashlib
import json
import os
import sys
import numpy as np

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
import lid_command as L

ROOT = os.path.abspath(os.path.join(HERE, ".."))
OUTDIR = os.path.join(ROOT, "results", "13_multiseed_d2")
CMD_DIR = os.path.join(OUTDIR, "commands")
os.makedirs(CMD_DIR, exist_ok=True)

REV = r"C:\Users\user\Documents\travail pc taki_final\Default Project\PoF_R_lid_driven_paper\results_reviewers"
P2 = r"C:\Users\user\Documents\travail pc taki_final\Default Project\papier 2 date_14_09_2026"

SOURCES = [
    ("seed_study", os.path.join(REV, "04_seed_study", "seed_study.csv")),
    ("campaign_audit", os.path.join(P2, "Paper2_branch_selection", "results", "00_branch_audit", "campaign_class_audit.csv")),
    ("ablation_audit", os.path.join(P2, "Paper2_branch_selection", "results", "00_branch_audit", "ablation_class_audit.csv")),
    ("audit_multiseed", os.path.join(REV, "audit_multiseed", "audit_multiseed_results.csv")),
]

BASELINES = {
    "B1_ref": os.path.join(ROOT, "data", "lid_series", "fourier_Re500.npz"),
    "B2_ref": os.path.join(ROOT, "data", "lid_series", "B2_seed5_E025_re500_e0.25.npz"),
    "B3_ref": os.path.join(ROOT, "data", "lid_series", "B3_seed0_E025_re500_e0.25.npz"),
}


def extract_c(row):
    c = np.zeros((L.N_MX, L.N_MT), dtype=np.float64)
    for i in range(L.N_MX):
        for j in range(L.N_MT):
            k = f"c_{i}_{j}"
            if k in row and row[k] not in ("", "nan", "None", None):
                c[i, j] = float(row[k])
    return c


def modal_metrics(c):
    E = np.zeros_like(c)
    for i in range(L.N_MX):
        for j in range(L.N_MT):
            wt = 1.0 if j == 0 else 0.5
            E[i, j] = 0.5 * wt * (c[i, j] ** 2)
    Etot = float(np.sum(E))
    if Etot <= 1e-16:
        return None
    f_t = float(np.sum(E[:, 1:]) / Etot)
    f_1 = float(E[0, 0] / Etot)
    f_2 = float(E[1, 0] / Etot)
    f_ge3 = float(np.sum(E[2:, 0]) / Etot)
    C3 = float(np.sum(np.sort(E.ravel())[-3:]) / Etot)
    if f_t > 0.5:
        br = "B2"
    elif f_2 > 0.5 and f_t < 0.1:
        br = "B1"
    else:
        br = "B3"
    # Analytic second-Stokes estimate at Re=500, E*=0.25:
    # D_St = sum_{n>=1} E_n * sqrt(nu * omega_n / 2), omega_n = n*pi, nu = 1/500
    c_norm = c * np.sqrt(0.25 / Etot)
    nu = 1.0 / 500.0
    D_St = 0.0
    for j in range(1, L.N_MT):
        E_j = float(np.sum(0.5 * 0.5 * (c_norm[:, j] ** 2)))
        omega_j = j * np.pi
        D_St += E_j * np.sqrt(nu * omega_j / 2.0)
    # Also compute U_max and U_rms on N=256, NT=256 grid
    x = np.linspace(0.0, 1.0, 256)
    t = np.arange(L.NT_WAVE) * (L.T_PERIOD / L.NT_WAVE)
    U = L.evaluate(c_norm, x, t)
    u_max = float(np.max(np.abs(U)))
    u_rms = float(np.sqrt(L.actuation_energy(U, x)))
    return {
        "E_raw": Etot,
        "f_t": f_t,
        "f_1": f_1,
        "f_2": f_2,
        "f_ge3": f_ge3,
        "C3": C3,
        "branch": br,
        "D_St_analytic": float(D_St),
        "u_max_norm": u_max,
        "u_rms_norm": u_rms,
    }


def c_l2_rel(c1, c2):
    # Compare up to overall sign symmetry U -> -U (or direct L2)
    d_pos = np.linalg.norm(c1 - c2) / max(np.linalg.norm(c1), 1e-12)
    return float(d_pos)


def save_command_npz(cmd_id, c_norm, sha256):
    x = np.linspace(0.0, 1.0, 256)
    t = np.arange(L.NT_WAVE) * (L.T_PERIOD / L.NT_WAVE)
    U = L.evaluate(c_norm, x, t)
    path = os.path.join(CMD_DIR, f"{cmd_id}.npz")
    np.savez_compressed(
        path,
        U_series=U,
        U_mean=np.mean(U, axis=0),
        N=np.int64(256),
        NT_PER=np.int64(L.NT_WAVE),
        T_PERIOD=np.float64(L.T_PERIOD),
        max_abs=np.float64(np.max(np.abs(U))),
        coeffs=c_norm,
        sha256=sha256,
    )
    return path


def main():
    # Load baseline references
    base_c = {}
    for k, p in BASELINES.items():
        d = L.load_case(p)
        c = d["c"]
        m = modal_metrics(c)
        base_c[k] = c * np.sqrt(0.25 / m["E_raw"])

    raw_records = []
    for src_name, fp in SOURCES:
        if not os.path.exists(fp):
            continue
        with open(fp, encoding="utf-8", errors="ignore") as f:
            for idx, row in enumerate(csv.DictReader(f)):
                re_val = row.get("Re") or row.get("re")
                if not re_val or abs(float(re_val) - 500.0) > 1e-6:
                    continue
                btype = (row.get("basis_type") or row.get("btype") or "fourier").lower()
                if "fourier" not in btype:
                    continue
                if src_name == "audit_multiseed":
                    if row.get("label", "") not in ("ar_square", "bas_fourier_re500", "cap_baseline", "mc_6x5"):
                        continue
                if src_name == "ablation_audit":
                    lam = row.get("lambda_var", "")
                    if not lam or abs(float(lam) - 1.0) > 1e-6:
                        continue
                if src_name == "campaign_audit":
                    e_star = row.get("E_star", "")
                    if not e_star or abs(float(e_star) - 0.25) > 1e-6:
                        continue
                c = extract_c(row)
                m = modal_metrics(c)
                if m is None:
                    continue
                c_norm = c * np.sqrt(0.25 / m["E_raw"])
                sha = hashlib.sha256(np.round(c_norm, 6).tobytes()).hexdigest()
                raw_records.append({
                    "src": src_name,
                    "seed": str(row.get("seed", "")),
                    "label": str(row.get("label") or row.get("point_id") or ""),
                    "sha256": sha,
                    "c_norm": c_norm,
                    **m,
                })

    # Deduplicate: merge exact or near-identical commands (relative L2 < 0.02)
    unique = []
    for rec in raw_records:
        dup = False
        for u in unique:
            if c_l2_rel(rec["c_norm"], u["c_norm"]) < 0.02:
                u["aliases"].append(f"{rec['src']}:seed{rec['seed']}:{rec['label']}")
                dup = True
                break
        if not dup:
            # Check distance to existing D2 baselines
            matched_ref = None
            for bk, bc in base_c.items():
                if c_l2_rel(rec["c_norm"], bc) < 0.02:
                    matched_ref = bk
                    break
            rec["aliases"] = [f"{rec['src']}:seed{rec['seed']}:{rec['label']}"]
            rec["matches_existing_d2_ref"] = matched_ref
            unique.append(rec)

    # Sort deterministically by (branch, src priority, numeric seed)
    src_order = {"seed_study": 0, "campaign_audit": 1, "ablation_audit": 2, "audit_multiseed": 3}
    unique.sort(key=lambda r: (r["branch"], src_order.get(r["src"], 9), int(r["seed"]) if r["seed"].isdigit() else 999, r["sha256"]))

    by_branch = {"B1": [], "B2": [], "B3": []}
    for r in unique:
        br = r["branch"]
        idx = len(by_branch[br]) + 1
        cmd_id = f"{br}_cmd{idx:02d}_s{r['seed']}_{r['sha256'][:8]}"
        npz_path = save_command_npz(cmd_id, r["c_norm"], r["sha256"])
        entry = {k: v for k, v in r.items() if k != "c_norm"}
        entry["cmd_id"] = cmd_id
        entry["npz_path"] = os.path.relpath(npz_path, ROOT)
        entry["coeffs_norm"] = r["c_norm"].tolist()
        # Sub-family tag for B3
        if br == "B3":
            if r["f_t"] >= 0.35 and r["f_2"] >= 0.35:
                entry["subfamily"] = "B3_mixed_t_k2"
            elif r["f_2"] > 0.65:
                entry["subfamily"] = "B3b_k2_dominant_mod"
            elif r["f_ge3"] > 0.30:
                entry["subfamily"] = "B3c_high_k"
            else:
                entry["subfamily"] = "B3a_temporal_mod"
        by_branch[br].append(entry)

    # Pre-registered selection:
    # Phase 2A: ALL unique B3 commands (excluding none)
    phase2a_ids = [e["cmd_id"] for e in by_branch["B3"]]
    # Phase 2B: first 8 unique B1 and first 8 unique B2 in canonical order
    phase2b_b1_ids = [e["cmd_id"] for e in by_branch["B1"][:8]]
    phase2b_b2_ids = [e["cmd_id"] for e in by_branch["B2"][:8]]

    protocol = {
        "created_at": datetime.datetime.now().isoformat(timespec="seconds"),
        "description": "Pre-registered Phase 2A (B3 pilot) and Phase 2B (B1/B2 multi-seed) MRT-LBM D2 validation protocol.",
        "d2_parameters": {
            "Re": 500,
            "E_star": 0.25,
            "N": 256,
            "T_period": 2.0,
            "omega_1": float(np.pi),
            "steps_per_period": 10240,
            "forcing": "hold",
            "warmup_min_periods": 18,
            "warmup_max_periods": 60,
            "drift_tol": 2e-3,
            "capture_periods": 32,
            "sample_stride": 8,
        },
        "pre_registered_criteria": {
            "E_act_tol": 1e-4,
            "power_balance_residual_max_pct": 3.0,
            "half_window_stationarity_max_pct": 0.5,
            "hydrodynamic_branch_rules": {
                "B1": "Phi_f < 0.10 and J < 1.15",
                "B2": "Phi_f > 0.80 and J > 5.0",
                "B3": "0.10 <= Phi_f <= 0.80 and 1.15 <= J <= 5.0",
            },
            "stokes_validation_metric": "R_St = D_fluct / D_St_analytic (target: within 15% of 1.0 for oscillating modes)",
        },
        "selection_rule": "Deduplicate Re=500, E*=0.25, AR=1, lambda_var=1, 6x5 Fourier archive commands by relative L2 < 0.02 on normalized c_ij; sort deterministically by (source_priority, seed, sha256); Phase 2A runs all unique B3 commands; Phase 2B runs the first 8 unique B1 and first 8 unique B2 commands.",
        "phase2a_B3_pilot": phase2a_ids,
        "phase2b_B1": phase2b_b1_ids,
        "phase2b_B2": phase2b_b2_ids,
        "counts": {k: len(v) for k, v in by_branch.items()},
        "library": by_branch,
    }

    out_json = os.path.join(OUTDIR, "protocol_and_library.json")
    with open(out_json, "w", encoding="utf-8") as fh:
        json.dump(protocol, fh, indent=2)

    print(f"Wrote {out_json}")
    for br in ("B1", "B2", "B3"):
        print(f"\n=== {br} ({len(by_branch[br])} distinct commands after L2<0.02 dedup) ===")
        for e in by_branch[br]:
            ref = f" [MATCHES {e['matches_existing_d2_ref']}]" if e["matches_existing_d2_ref"] else ""
            sub = f" [{e.get('subfamily', '')}]" if br == "B3" else ""
            print(f"  {e['cmd_id']} | src={e['src']} seed={e['seed']} | ft={e['f_t']:.3f} f2={e['f_2']:.3f} f1={e['f_1']:.3f} C3={e['C3']:.3f} D_St={e['D_St_analytic']:.4e}{sub}{ref}")


if __name__ == "__main__":
    main()
