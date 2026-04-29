#!/usr/bin/env python3
"""Run ngspice in batch mode for a generated netlist."""

from __future__ import annotations

import argparse
import shutil
import subprocess
import sys
from pathlib import Path


def main() -> int:
    parser = argparse.ArgumentParser()
    parser.add_argument("netlist")
    parser.add_argument("--out-dir", required=True)
    args = parser.parse_args()
    ngspice = shutil.which("ngspice")
    if not ngspice:
        print("ERROR: ngspice not found on PATH", file=sys.stderr)
        return 127
    out_dir = Path(args.out_dir)
    out_dir.mkdir(parents=True, exist_ok=True)
    log = out_dir / "ngspice.log"
    result = subprocess.run([ngspice, "-b", "-o", str(log), args.netlist], text=True)
    print(f"Wrote {log}")
    return result.returncode


if __name__ == "__main__":
    sys.exit(main())
