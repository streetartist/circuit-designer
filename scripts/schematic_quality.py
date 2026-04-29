#!/usr/bin/env python3
"""Basic quality checks for motif-rendered schematics."""

from __future__ import annotations

import argparse
import sys

from circuitdsl import load_dsl, validate
from schematic_motifs import render_motif_intent, setup_drawing


def segment_intersects_box(seg: tuple[tuple[float, float], tuple[float, float]], box: tuple[float, float, float, float]) -> bool:
    (x1, y1), (x2, y2) = seg
    bx1, by1, bx2, by2 = box
    if abs(y1 - y2) < 1e-9:
        y = y1
        if not (by1 <= y <= by2):
            return False
        return max(min(x1, x2), bx1) <= min(max(x1, x2), bx2)
    if abs(x1 - x2) < 1e-9:
        x = x1
        if not (bx1 <= x <= bx2):
            return False
        return max(min(y1, y2), by1) <= min(max(y1, y2), by2)
    return False


def check(data: dict) -> list[str]:
    ctx = setup_drawing(data)
    render_motif_intent(ctx)
    warnings: list[str] = []
    for text, _at, box in ctx.labels:
        for seg in ctx.wires:
            if segment_intersects_box(seg, box):
                warnings.append(f"label may overlap wire: {text!r}")
                break
    return warnings


def main() -> int:
    parser = argparse.ArgumentParser()
    parser.add_argument("dsl")
    args = parser.parse_args()
    data = load_dsl(args.dsl)
    errors = validate(data)
    if errors:
        for err in errors:
            print(f"ERROR: {err}", file=sys.stderr)
        return 1
    warnings = check(data)
    for warning in warnings:
        print(f"WARNING: {warning}")
    print(f"OK: {len(warnings)} quality warning(s)")
    return 0 if not warnings else 10


if __name__ == "__main__":
    sys.exit(main())
