#!/usr/bin/env python3
"""Complete, render, quality-check, and emit SPICE for a Circuit DSL."""

from __future__ import annotations

import argparse
import json
import sys
from pathlib import Path

from circuitdsl import load_dsl, validate, write_text
from complete_circuit import complete
from emit_spice import emit as emit_spice
from schematic_motifs import render_motif_intent, setup_drawing
from schematic_quality import check as quality_check


def main() -> int:
    parser = argparse.ArgumentParser()
    parser.add_argument("dsl")
    parser.add_argument("--out-dir", required=True)
    args = parser.parse_args()
    out_dir = Path(args.out_dir)
    out_dir.mkdir(parents=True, exist_ok=True)

    source = load_dsl(args.dsl)
    data = complete(source)
    errors = validate(data)
    if errors:
        for err in errors:
            print(f"ERROR: {err}", file=sys.stderr)
        return 1

    name = str(data.get("project", {}).get("name", "circuit"))
    completed_path = out_dir / f"{name}.completed.json"
    svg_path = out_dir / f"{name}.svg"
    png_path = out_dir / f"{name}.png"
    spice_path = out_dir / f"{name}.cir"
    report_path = out_dir / f"{name}.report.json"

    write_text(completed_path, json.dumps(data, indent=2))
    ctx = setup_drawing(data)
    render_motif_intent(ctx)
    ctx.drawing.save(str(svg_path))
    ctx.drawing.save(str(png_path))
    warnings = quality_check(data)
    write_text(spice_path, emit_spice(data))
    report = {"quality_warnings": warnings, "assumptions": data.get("assumptions", [])}
    write_text(report_path, json.dumps(report, indent=2))

    print(f"Wrote {completed_path}")
    print(f"Wrote {svg_path}")
    print(f"Wrote {png_path}")
    print(f"Wrote {spice_path}")
    print(f"Wrote {report_path}")
    return 0 if not warnings else 10


if __name__ == "__main__":
    sys.exit(main())
