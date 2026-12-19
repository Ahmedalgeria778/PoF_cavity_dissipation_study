# -*- coding: utf-8 -*-
"""Run MRT-LBM D2 captures for pre-registered multi-seed PINN commands.

Reuses scripts/run_branch_capture_d2.py verbatim (same solver, same D2 timing,
same drift warmup, same 32-period capture) without modifying any physics.

Usage:
    py scripts/run_multiseed_d2.py --cmd-id B3_cmd02_s4_0ecf9545
    py scripts/run_multiseed_d2.py --cmd-id B3_cmd04_s12_4541c5bc
"""
import argparse
import json
import os
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
import run_branch_capture_d2 as D2

ROOT = os.path.abspath(os.path.join(HERE, ".."))
BASE_DIR = os.path.join(ROOT, "results", "13_multiseed_d2")
CMD_DIR = os.path.join(BASE_DIR, "commands")
CAP_DIR = os.path.join(BASE_DIR, "captures")
os.makedirs(CAP_DIR, exist_ok=True)


def load_protocol():
    p = os.path.join(BASE_DIR, "protocol_and_library.json")
    with open(p, encoding="utf-8") as fh:
        return json.load(fh)


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--cmd-id", required=True, help="Command ID from protocol_and_library.json")
    ap.add_argument("--N", type=int, choices=[256, 512], default=256)
    ap.add_argument("--forcing", choices=["hold", "exact"], default="hold")
    ap.add_argument("--capture-periods", type=int, default=32)
    ap.add_argument("--force", action="store_true")
    args = ap.parse_args()

    npz_file = f"{args.cmd_id}.npz"
    npz_path = os.path.join(CMD_DIR, npz_file)
    if not os.path.exists(npz_path):
        raise SystemExit(f"Command file not found: {npz_path}")

    # Register command in D2 module without altering solver behavior
    D2.CASE_FILES[args.cmd_id] = (npz_file, CMD_DIR)
    D2.set_outdir(CAP_DIR)

    out = os.path.join(CAP_DIR, D2.out_tag(args.cmd_id, args.N, args.forcing) + ".npz")
    if os.path.exists(out) and not args.force:
        print(f"SKIP (already captured): {out}", flush=True)
        return

    print(f"=== Launching D2 capture: {args.cmd_id} (N={args.N}, forcing={args.forcing}) ===", flush=True)
    D2.capture(args.cmd_id, args.N, args.forcing, args.capture_periods)


if __name__ == "__main__":
    main()
