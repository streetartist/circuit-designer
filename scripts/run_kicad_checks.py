#!/usr/bin/env python3
"""Run KiCad CLI ERC/DRC when available."""

from __future__ import annotations

import argparse
import shutil
import subprocess
import sys
from pathlib import Path


def run(cmd: list[str]) -> int:
    print(" ".join(cmd))
    return subprocess.run(cmd, text=True).returncode


def main() -> int:
    parser = argparse.ArgumentParser()
    parser.add_argument("project", help=".kicad_pro path")
    parser.add_argument("--out-dir", default=None)
    args = parser.parse_args()
    kicad = shutil.which("kicad-cli")
    if not kicad:
        print("ERROR: kicad-cli not found on PATH", file=sys.stderr)
        return 127
    pro = Path(args.project)
    out_dir = Path(args.out_dir) if args.out_dir else pro.parent / "checks"
    out_dir.mkdir(parents=True, exist_ok=True)
    sch = pro.with_suffix(".kicad_sch")
    pcb = pro.with_suffix(".kicad_pcb")
    rc = 0
    if sch.exists():
        rc = run([kicad, "sch", "erc", "--output", str(out_dir / "erc.rpt"), str(sch)]) or rc
    if pcb.exists():
        rc = run([kicad, "pcb", "drc", "--output", str(out_dir / "drc.rpt"), str(pcb)]) or rc
    if not sch.exists() and not pcb.exists():
        print("ERROR: no .kicad_sch or .kicad_pcb beside project", file=sys.stderr)
        return 2
    return rc


if __name__ == "__main__":
    sys.exit(main())
