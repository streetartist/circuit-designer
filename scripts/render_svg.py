#!/usr/bin/env python3
"""Render a readable SVG overview from Circuit DSL.

This intentionally favors deterministic output over CAD precision. Use KiCad for
production schematics.
"""

from __future__ import annotations

import argparse
import html
import sys

from circuitdsl import component_map, load_dsl, net_map, validate, write_text


def render(data: dict) -> str:
    comps = list(component_map(data).values())
    nets = net_map(data)
    width = 1100
    row_h = 74
    height = max(260, 150 + row_h * max(len(comps), len(nets)))
    title = data.get("project", {}).get("name", "circuit")
    lines = [
        f'<svg xmlns="http://www.w3.org/2000/svg" width="{width}" height="{height}" viewBox="0 0 {width} {height}">',
        "<style>",
        "text{font-family:Arial,Helvetica,sans-serif;font-size:14px;fill:#172026}",
        ".title{font-size:28px;font-weight:700}.small{font-size:12px;fill:#51606a}",
        ".comp{fill:#fffaf0;stroke:#b7791f;stroke-width:1.5}.net{fill:#eef8f5;stroke:#0f766e;stroke-width:1.5}",
        ".wire{stroke:#3b4850;stroke-width:1.2;fill:none}.pin{fill:#334155}",
        "</style>",
        f'<text x="40" y="50" class="title">{html.escape(str(title))}</text>',
        '<text x="40" y="78" class="small">Generated from Circuit DSL. Treat as an overview schematic, not a manufacturing drawing.</text>',
    ]
    comp_pos: dict[str, tuple[int, int]] = {}
    for i, comp in enumerate(comps):
        x = 60
        y = 120 + i * row_h
        ref = str(comp.get("ref", "?"))
        ctype = str(comp.get("type", "component"))
        value = str(comp.get("value", comp.get("mpn", "")))
        comp_pos[ref] = (x + 130, y + 24)
        lines.extend(
            [
                f'<rect class="comp" x="{x}" y="{y}" width="260" height="48" rx="6"/>',
                f'<text x="{x + 16}" y="{y + 22}" font-weight="700">{html.escape(ref)}</text>',
                f'<text x="{x + 86}" y="{y + 22}">{html.escape(ctype)}</text>',
                f'<text x="{x + 16}" y="{y + 40}" class="small">{html.escape(value)}</text>',
            ]
        )
    for i, (net_name, pins) in enumerate(nets.items()):
        x = 690
        y = 120 + i * row_h
        lines.extend(
            [
                f'<rect class="net" x="{x}" y="{y}" width="340" height="48" rx="6"/>',
                f'<text x="{x + 16}" y="{y + 22}" font-weight="700">{html.escape(net_name)}</text>',
                f'<text x="{x + 16}" y="{y + 40}" class="small">{html.escape(", ".join(pins))}</text>',
            ]
        )
        net_anchor = (x, y + 24)
        for pin in pins:
            ref = pin.split(".", 1)[0]
            if ref in comp_pos:
                cx, cy = comp_pos[ref]
                mid = 500
                lines.append(f'<path class="wire" d="M {cx + 190} {cy} C {mid} {cy}, {mid} {net_anchor[1]}, {net_anchor[0]} {net_anchor[1]}"/>')
                lines.append(f'<circle class="pin" cx="{cx + 190}" cy="{cy}" r="3"/>')
    lines.append("</svg>")
    return "\n".join(lines)


def main() -> int:
    parser = argparse.ArgumentParser()
    parser.add_argument("dsl")
    parser.add_argument("--out", required=True)
    args = parser.parse_args()
    data = load_dsl(args.dsl)
    errors = validate(data)
    if errors:
        for err in errors:
            print(f"ERROR: {err}", file=sys.stderr)
        return 1
    write_text(args.out, render(data))
    print(f"Wrote {args.out}")
    return 0


if __name__ == "__main__":
    sys.exit(main())
