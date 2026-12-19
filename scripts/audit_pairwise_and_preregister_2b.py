# -*- coding: utf-8 -*-
"""Pre-launch audit for Phase 2B:
1. Compute pairwise L2 (and sign-flip L2) distances in normalized c_ij space for B3, B1, and B2.
2. Select 8 distinct-seed B1 commands (1 ref + 7 new) and 8 distinct-seed B2 commands (1 ref + 7 new)
   using a strictly deterministic pre-registered rule (no LBM results inspected).
3. Freeze phase2b_preregistration.json before launching any new LBM simulation.
"""
import datetime
import json
import os
import numpy as np

ROOT = r"C:\Users\user\Documents\data_suivi\pof\resubmission_2026-12-17"
BASE = os.path.join(ROOT, "results", "13_multiseed_d2")
PROTO_PATH = os.path.join(BASE, "protocol_and_library.json")


def pairwise_stats(entries):
    n = len(entries)
    pairs = []
    for i in range(n):
        c1 = np.asarray(entries[i]["coeffs_norm"], dtype=np.float64)
        n1 = np.linalg.norm(c1)
        for j in range(i + 1, n):
            c2 = np.asarray(entries[j]["coeffs_norm"], dtype=np.float64)
            d_pos = float(np.linalg.norm(c1 - c2) / n1)
            d_neg = float(np.linalg.norm(c1 + c2) / n1)
            pairs.append({
                "a": entries[i]["cmd_id"],
                "b": entries[j]["cmd_id"],
                "l2_direct": round(d_pos, 5),
                "l2_signflip": round(d_neg, 5),
                "l2_min": round(min(d_pos, d_neg), 5),
            })
    return pairs


def select_distinct_seeds(entries, ref_key, target=8):
    """Deterministically select `target` commands with strictly distinct PINN seed numbers,
    always including the existing D2 reference first, then canonical source/seed order."""
    selected = []
    used_seeds = set()

    # 1. Include existing D2 reference first
    for e in entries:
        if e.get("matches_existing_d2_ref") == ref_key:
            selected.append(e)
            used_seeds.add(e["seed"])
            break

    # 2. Fill remaining slots with distinct seed numbers in canonical order
    for e in entries:
        if len(selected) >= target:
            break
        if e["seed"] in used_seeds:
            continue
        selected.append(e)
        used_seeds.add(e["seed"])

    return selected


def main():
    proto = json.load(open(PROTO_PATH, encoding="utf-8"))
    lib = proto["library"]

    # 1. Audit B3 pairwise distances (the 3 Phase 2A commands)
    b3_2a = [e for e in lib["B3"] if e["cmd_id"] in (
        "B3_cmd03_s0_2ff52cc0", "B3_cmd02_s4_0ecf9545", "B3_cmd04_s12_4541c5bc"
    )]
    b3_pairs = pairwise_stats(b3_2a)
    print("=== Phase 2A B3 Pairwise Normalized L2 Distances ===")
    for p in b3_pairs:
        print(f"  {p['a']} vs {p['b']}: L2={p['l2_direct']:.4f} | sign-flip={p['l2_signflip']:.4f} | min={p['l2_min']:.4f}")

    # 2. Select 8 distinct-seed B1 and 8 distinct-seed B2
    b1_sel = select_distinct_seeds(lib["B1"], "B1_ref", target=8)
    b2_sel = select_distinct_seeds(lib["B2"], "B2_ref", target=8)

    b1_pairs = pairwise_stats(b1_sel)
    b2_pairs = pairwise_stats(b2_sel)

    print(f"\n=== Phase 2B Selected B1 ({len(b1_sel)} distinct seeds) ===")
    for e in b1_sel:
        ref = " [EXISTING REF]" if e.get("matches_existing_d2_ref") else " [NEW RUN]"
        print(f"  {e['cmd_id']} | src={e['src']} seed={e['seed']} | ft={e['f_t']:.3f} f2={e['f_2']:.3f} C3={e['C3']:.3f} D_St={e['D_St_analytic']:.4e}{ref}")
    print(f"  B1 pairwise min L2_direct={min(p['l2_direct'] for p in b1_pairs):.4f}, min L2_sym={min(p['l2_min'] for p in b1_pairs):.4f}, median L2_sym={np.median([p['l2_min'] for p in b1_pairs]):.4f}")

    print(f"\n=== Phase 2B Selected B2 ({len(b2_sel)} distinct seeds) ===")
    for e in b2_sel:
        ref = " [EXISTING REF]" if e.get("matches_existing_d2_ref") else " [NEW RUN]"
        print(f"  {e['cmd_id']} | src={e['src']} seed={e['seed']} | ft={e['f_t']:.3f} f2={e['f_2']:.3f} C3={e['C3']:.3f} D_St={e['D_St_analytic']:.4e}{ref}")
    print(f"  B2 pairwise min L2_direct={min(p['l2_direct'] for p in b2_pairs):.4f}, min L2_sym={min(p['l2_min'] for p in b2_pairs):.4f}, median L2_sym={np.median([p['l2_min'] for p in b2_pairs]):.4f}")

    prereg = {
        "frozen_at": datetime.datetime.now().isoformat(timespec="seconds"),
        "protocol": proto["d2_parameters"],
        "criteria": proto["pre_registered_criteria"],
        "selection_rule_2b": "Include existing D2 reference first, then select remaining commands in canonical (source_priority, seed) order with strictly distinct PINN seed numbers (target=8 per branch, 1 ref + 7 new).",
        "B1_selected": [e["cmd_id"] for e in b1_sel],
        "B1_new_runs": [e["cmd_id"] for e in b1_sel if not e.get("matches_existing_d2_ref")],
        "B2_selected": [e["cmd_id"] for e in b2_sel],
        "B2_new_runs": [e["cmd_id"] for e in b2_sel if not e.get("matches_existing_d2_ref")],
        "pairwise_audit": {
            "B3_2a": b3_pairs,
            "B1_2b_min_direct": min(p["l2_direct"] for p in b1_pairs),
            "B1_2b_min_sym": min(p["l2_min"] for p in b1_pairs),
            "B1_2b_median_sym": float(np.median([p["l2_min"] for p in b1_pairs])),
            "B2_2b_min_direct": min(p["l2_direct"] for p in b2_pairs),
            "B2_2b_min_sym": min(p["l2_min"] for p in b2_pairs),
            "B2_2b_median_sym": float(np.median([p["l2_min"] for p in b2_pairs])),
            "B1_pairs": b1_pairs,
            "B2_pairs": b2_pairs,
        },
    }

    out = os.path.join(BASE, "phase2b_preregistration.json")
    with open(out, "w", encoding="utf-8") as fh:
        json.dump(prereg, fh, indent=2)
    print(f"\nFrozen pre-registration -> {out}")


if __name__ == "__main__":
    main()
