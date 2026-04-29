#!/usr/bin/env python3
"""Emit a KiCad PCB scaffold from Circuit DSL.

This creates a valid board outline and review labels. It is an initial layout
artifact, not a production PCB.
"""

from __future__ import annotations

import argparse
import json
import re
import sys
import uuid
from pathlib import Path

from circuitdsl import load_dsl, validate, write_text


def clean_name(name: str) -> str:
    return re.sub(r"[^A-Za-z0-9_.-]", "_", name)


def board_size(data: dict) -> tuple[float, float]:
    board = data.get("pcb", {}).get("board", {}) if isinstance(data.get("pcb"), dict) else {}
    return float(board.get("width_mm", 80.0)), float(board.get("height_mm", 50.0))


def pcb(data: dict) -> str:
    width, height = board_size(data)
    project = clean_name(str(data.get("project", {}).get("name", "circuit")))
    lines = [
        "(kicad_pcb (version 20221018) (generator circuit-designer)",
        "  (general (thickness 1.6))",
        '  (paper "A4")',
        "  (layers",
        '    (0 "F.Cu" signal)',
        '    (31 "B.Cu" signal)',
        '    (32 "B.Adhes" user) (33 "F.Adhes" user)',
        '    (34 "B.Paste" user) (35 "F.Paste" user)',
        '    (36 "B.SilkS" user) (37 "F.SilkS" user)',
        '    (38 "B.Mask" user) (39 "F.Mask" user)',
        '    (44 "Edge.Cuts" user)',
        "  )",
        '  (setup (pad_to_mask_clearance 0))',
        f'  (gr_rect (start 0 0) (end {width:.3f} {height:.3f}) (stroke (width 0.1) (type default)) (fill none) (layer "Edge.Cuts") (uuid "{uuid.uuid4()}"))',
        f'  (gr_text "{project}" (at 3 5 0) (layer "F.SilkS")',
        '    (effects (font (size 1.5 1.5) (thickness 0.2)) (justify left bottom))',
        f'    (uuid "{uuid.uuid4()}")',
        "  )",
    ]
    x = 8.0
    y = 15.0
    for comp in data.get("components", []):
        ref = str(comp.get("ref", "?"))
        fp = str(comp.get("footprint", "footprint_unresolved"))
        lines.extend(
            [
                f'  (gr_text "{ref} {fp}" (at {x:.2f} {y:.2f} 0) (layer "F.SilkS")',
                '    (effects (font (size 1.0 1.0) (thickness 0.15)) (justify left bottom))',
                f'    (uuid "{uuid.uuid4()}")',
                "  )",
            ]
        )
        y += 4.0
        if y > height - 5:
            y = 15.0
            x += 28.0
    lines.append(")")
    return "\n".join(lines) + "\n"


def main() -> int:
    parser = argparse.ArgumentParser()
    parser.add_argument("dsl")
    parser.add_argument("--out-dir", required=True)
    args = parser.parse_args()
    data = load_dsl(args.dsl)
    errors = validate(data)
    if errors:
        for err in errors:
            print(f"ERROR: {err}", file=sys.stderr)
        return 1
    out_dir = Path(args.out_dir)
    project = clean_name(str(data.get("project", {}).get("name", "circuit")))
    out_dir.mkdir(parents=True, exist_ok=True)
    write_text(out_dir / f"{project}.kicad_pcb", pcb(data))
    pro = out_dir / f"{project}.kicad_pro"
    if not pro.exists():
        write_text(pro, json.dumps({"meta": {"version": 1}, "project": {"name": project}}, indent=2))
    print(f"Wrote {out_dir / (project + '.kicad_pcb')}")
    return 0


if __name__ == "__main__":
    sys.exit(main())
