#!/usr/bin/env python3
"""Render a layout-aware schematic SVG from Circuit DSL.

This compiler uses the optional top-level `schematic` object as the source of
truth for readable placement and orthogonal wiring. It does not infer a good
schematic layout from a raw netlist.
"""

from __future__ import annotations

import argparse
import html
import sys
from typing import Any

from adjust_schematic_layout import adjust_schematic
from circuitdsl import component_map, load_dsl, validate, write_text


Point = tuple[float, float]


def esc(value: Any) -> str:
    return html.escape(str(value))


def points_attr(points: list[list[float]]) -> str:
    return " ".join(f"{float(x):.1f},{float(y):.1f}" for x, y in points)


def polyline(points: list[list[float]], cls: str = "wire") -> str:
    return f'<polyline class="{cls}" points="{points_attr(points)}"/>'


def ground(x: float, y: float) -> list[str]:
    return [
        f'<line class="part" x1="{x:.1f}" y1="{y:.1f}" x2="{x:.1f}" y2="{y + 18:.1f}"/>',
        f'<line class="part" x1="{x - 28:.1f}" y1="{y + 18:.1f}" x2="{x + 28:.1f}" y2="{y + 18:.1f}"/>',
        f'<line class="part" x1="{x - 18:.1f}" y1="{y + 36:.1f}" x2="{x + 18:.1f}" y2="{y + 36:.1f}"/>',
        f'<line class="part" x1="{x - 8:.1f}" y1="{y + 54:.1f}" x2="{x + 8:.1f}" y2="{y + 54:.1f}"/>',
    ]


def draw_resistor(ref: str, value: str, x: float, y: float, orient: str) -> list[str]:
    if orient in {"down", "up", "vertical"}:
        pts = [[x, y - 60], [x - 16, y - 42], [x + 16, y - 24], [x - 16, y - 6], [x + 16, y + 12], [x - 16, y + 30], [x, y + 60]]
        text = f'<text x="{x + 28:.1f}" y="{y - 4:.1f}">{esc(ref)} {esc(value)}</text>'
    else:
        pts = [[x - 60, y], [x - 42, y - 16], [x - 24, y + 16], [x - 6, y - 16], [x + 12, y + 16], [x + 30, y - 16], [x + 60, y]]
        text = f'<text x="{x - 42:.1f}" y="{y - 28:.1f}">{esc(ref)} {esc(value)}</text>'
    return [polyline(pts, "part"), text]


def draw_capacitor(ref: str, value: str, x: float, y: float, orient: str) -> list[str]:
    if orient in {"down", "up", "vertical"}:
        return [
            f'<line class="part" x1="{x - 26:.1f}" y1="{y - 10:.1f}" x2="{x + 26:.1f}" y2="{y - 10:.1f}"/>',
            f'<line class="part" x1="{x - 26:.1f}" y1="{y + 10:.1f}" x2="{x + 26:.1f}" y2="{y + 10:.1f}"/>',
            f'<text x="{x + 34:.1f}" y="{y + 6:.1f}">{esc(ref)} {esc(value)}</text>',
        ]
    return [
        f'<line class="part" x1="{x - 10:.1f}" y1="{y - 26:.1f}" x2="{x - 10:.1f}" y2="{y + 26:.1f}"/>',
        f'<line class="part" x1="{x + 10:.1f}" y1="{y - 26:.1f}" x2="{x + 10:.1f}" y2="{y + 26:.1f}"/>',
        f'<text x="{x - 36:.1f}" y="{y - 34:.1f}">{esc(ref)} {esc(value)}</text>',
    ]


def draw_diode(ref: str, x: float, y: float, orient: str) -> list[str]:
    if orient == "left":
        return [
            f'<polygon class="part-fill" points="{x + 24:.1f},{y - 26:.1f} {x + 24:.1f},{y + 26:.1f} {x - 20:.1f},{y:.1f}"/>',
            f'<line class="part" x1="{x - 26:.1f}" y1="{y - 28:.1f}" x2="{x - 26:.1f}" y2="{y + 28:.1f}"/>',
            f'<text x="{x - 30:.1f}" y="{y - 38:.1f}">{esc(ref)}</text>',
        ]
    return [
        f'<polygon class="part-fill" points="{x - 24:.1f},{y - 26:.1f} {x - 24:.1f},{y + 26:.1f} {x + 20:.1f},{y:.1f}"/>',
        f'<line class="part" x1="{x + 26:.1f}" y1="{y - 28:.1f}" x2="{x + 26:.1f}" y2="{y + 28:.1f}"/>',
        f'<text x="{x - 20:.1f}" y="{y - 38:.1f}">{esc(ref)}</text>',
    ]


def draw_vsource(ref: str, value: str, x: float, y: float) -> list[str]:
    return [
        f'<circle class="part" cx="{x:.1f}" cy="{y:.1f}" r="34"/>',
        f'<line class="part" x1="{x - 12:.1f}" y1="{y - 10:.1f}" x2="{x + 12:.1f}" y2="{y - 10:.1f}"/>',
        f'<line class="part" x1="{x:.1f}" y1="{y - 22:.1f}" x2="{x:.1f}" y2="{y - 10:.1f}"/>',
        f'<line class="part" x1="{x - 8:.1f}" y1="{y + 12:.1f}" x2="{x + 8:.1f}" y2="{y + 12:.1f}"/>',
        f'<text x="{x - 50:.1f}" y="{y - 42:.1f}">{esc(ref)} {esc(value)}</text>',
    ]


def draw_inductor(ref: str, value: str, x: float, y: float, orient: str) -> list[str]:
    if orient in {"down", "up", "vertical"}:
        path = (
            f"M {x:.1f} {y - 60:.1f} L {x:.1f} {y - 50:.1f}"
            f" Q {x + 20:.1f} {y - 37.5:.1f} {x:.1f} {y - 25:.1f}"
            f" Q {x - 20:.1f} {y - 12.5:.1f} {x:.1f} {y:.1f}"
            f" Q {x + 20:.1f} {y + 12.5:.1f} {x:.1f} {y + 25:.1f}"
            f" Q {x - 20:.1f} {y + 37.5:.1f} {x:.1f} {y + 50:.1f}"
            f" L {x:.1f} {y + 60:.1f}"
        )
        text = f'<text x="{x + 34:.1f}" y="{y + 6:.1f}">{esc(ref)} {esc(value)}</text>'
    else:
        path = (
            f"M {x - 60:.1f} {y:.1f} L {x - 50:.1f} {y:.1f}"
            f" Q {x - 37.5:.1f} {y - 20:.1f} {x - 25:.1f} {y:.1f}"
            f" Q {x - 12.5:.1f} {y + 20:.1f} {x:.1f} {y:.1f}"
            f" Q {x + 12.5:.1f} {y - 20:.1f} {x + 25:.1f} {y:.1f}"
            f" Q {x + 37.5:.1f} {y + 20:.1f} {x + 50:.1f} {y:.1f}"
            f" L {x + 60:.1f} {y:.1f}"
        )
        text = f'<text x="{x - 30:.1f}" y="{y - 42:.1f}">{esc(ref)} {esc(value)}</text>'
    return [f'<path class="part" d="{path}"/>', text]


def draw_switch(ref: str, x: float, y: float, orient: str) -> list[str]:
    if orient in {"down", "up", "vertical"}:
        return [
            f'<line class="part" x1="{x:.1f}" y1="{y - 30:.1f}" x2="{x:.1f}" y2="{y - 8:.1f}"/>',
            f'<line class="part" x1="{x - 10:.1f}" y1="{y - 8:.1f}" x2="{x + 10:.1f}" y2="{y - 8:.1f}"/>',
            f'<line class="part" x1="{x - 6:.1f}" y1="{y - 8:.1f}" x2="{x + 10:.1f}" y2="{y + 12:.1f}"/>',
            f'<circle class="part" cx="{x + 10:.1f}" cy="{y + 12:.1f}" r="3"/>',
            f'<line class="part" x1="{x - 10:.1f}" y1="{y + 12:.1f}" x2="{x + 10:.1f}" y2="{y + 12:.1f}"/>',
            f'<line class="part" x1="{x:.1f}" y1="{y + 12:.1f}" x2="{x:.1f}" y2="{y + 30:.1f}"/>',
            f'<text x="{x + 20:.1f}" y="{y - 14:.1f}">{esc(ref)}</text>',
        ]
    return [
        f'<line class="part" x1="{x - 30:.1f}" y1="{y:.1f}" x2="{x - 8:.1f}" y2="{y:.1f}"/>',
        f'<line class="part" x1="{x - 8:.1f}" y1="{y - 10:.1f}" x2="{x - 8:.1f}" y2="{y + 10:.1f}"/>',
        f'<line class="part" x1="{x - 8:.1f}" y1="{y - 6:.1f}" x2="{x + 12:.1f}" y2="{y + 10:.1f}"/>',
        f'<circle class="part" cx="{x + 12:.1f}" cy="{y + 10:.1f}" r="3"/>',
        f'<line class="part" x1="{x + 12:.1f}" y1="{y - 10:.1f}" x2="{x + 12:.1f}" y2="{y + 10:.1f}"/>',
        f'<line class="part" x1="{x + 12:.1f}" y1="{y:.1f}" x2="{x + 30:.1f}" y2="{y:.1f}"/>',
        f'<text x="{x - 20:.1f}" y="{y - 18:.1f}">{esc(ref)}</text>',
    ]


def draw_opamp(ref: str, value: str, x: float, y: float) -> list[str]:
    return [
        f'<polygon class="symbol-fill" points="{x - 90:.1f},{y - 105:.1f} {x - 90:.1f},{y + 105:.1f} {x + 105:.1f},{y:.1f}"/>',
        f'<text x="{x - 68:.1f}" y="{y - 48:.1f}" class="label">+</text>',
        f'<text x="{x - 64:.1f}" y="{y + 58:.1f}" class="label">-</text>',
        f'<text x="{x - 8:.1f}" y="{y - 4:.1f}" class="label">{esc(ref)}</text>',
        f'<text x="{x - 22:.1f}" y="{y + 24:.1f}" class="small">{esc(value)}</text>',
    ]


def draw_component(item: dict[str, Any], comps: dict[str, dict[str, Any]]) -> list[str]:
    ref = str(item["ref"])
    comp = comps.get(ref, {})
    ctype = str(item.get("symbol", comp.get("type", "component"))).lower()
    x, y = [float(v) for v in item.get("at", [0, 0])]
    orient = str(item.get("orient", "right")).lower()
    value = str(item.get("value", comp.get("value", comp.get("mpn", ""))))
    if ctype == "opamp":
        return draw_opamp(ref, value, x, y)
    if ctype == "resistor":
        return draw_resistor(ref, value, x, y, orient)
    if ctype == "capacitor":
        return draw_capacitor(ref, value, x, y, orient)
    if ctype == "diode":
        return draw_diode(ref, x, y, orient)
    if ctype in {"vsource", "voltage_source", "sourcev"}:
        return draw_vsource(ref, value, x, y)
    if ctype == "inductor":
        return draw_inductor(ref, value, x, y, orient)
    if ctype == "switch":
        return draw_switch(ref, x, y, orient)
    return [
        f'<rect class="symbol-fill" x="{x - 42:.1f}" y="{y - 24:.1f}" width="84" height="48" rx="4"/>',
        f'<text x="{x - 30:.1f}" y="{y + 6:.1f}">{esc(ref)}</text>',
    ]


def render(data: dict[str, Any]) -> str:
    data = adjust_schematic(data) if isinstance(data.get("schematic"), dict) and data.get("schematic", {}).get("auto_adjust_wires", True) else data
    schematic = data.get("schematic")
    if not isinstance(schematic, dict):
        raise ValueError("DSL has no top-level schematic object; use render_svg.py for net overview")
    canvas = schematic.get("canvas", {})
    width = int(canvas.get("width", 1280))
    height = int(canvas.get("height", 760))
    title = schematic.get("title", data.get("project", {}).get("name", "circuit"))
    subtitle = schematic.get("subtitle", "")
    comps = component_map(data)
    lines = [
        f'<svg xmlns="http://www.w3.org/2000/svg" width="{width}" height="{height}" viewBox="0 0 {width} {height}">',
        "<style>",
        "text{font-family:Arial,Helvetica,sans-serif;fill:#172026;font-size:18px}",
        ".title{font-size:30px;font-weight:700}.small{font-size:14px;fill:#4b5563}.note{font-size:13px;fill:#59636e}.label{font-weight:700}",
        ".wire{stroke:#172026;stroke-width:3;fill:none;stroke-linecap:round;stroke-linejoin:round}",
        ".part{stroke:#172026;stroke-width:3;fill:none;stroke-linecap:round;stroke-linejoin:round}",
        ".symbol-fill{stroke:#172026;stroke-width:3;fill:#fffaf0;stroke-linejoin:round}",
        ".part-fill{stroke:#172026;stroke-width:3;fill:#fffaf0;stroke-linejoin:round}",
        ".node{fill:#172026}.rail{fill:#eef8f5;stroke:#0f766e;stroke-width:2}",
        "</style>",
        f'<text x="40" y="46" class="title">{esc(title)}</text>',
    ]
    if subtitle:
        lines.append(f'<text x="40" y="74" class="small">{esc(subtitle)}</text>')
    for label in schematic.get("section_labels", []):
        x, y = [float(v) for v in label.get("at", [0, 0])]
        cls = label.get("class", "label")
        lines.append(f'<text x="{x:.1f}" y="{y:.1f}" class="{esc(cls)}">{esc(label.get("text", ""))}</text>')
    for wire in schematic.get("wires", []):
        lines.append(polyline(wire["points"], "wire"))
    for item in schematic.get("components", []):
        lines.extend(draw_component(item, comps))
    for rail in schematic.get("rails", []):
        x, y = [float(v) for v in rail.get("at", [0, 0])]
        text = rail.get("text", "")
        lines.extend(
            [
                f'<rect class="rail" x="{x - 40:.1f}" y="{y - 17:.1f}" width="80" height="34" rx="6"/>',
                f'<text x="{x - 24:.1f}" y="{y + 6:.1f}" class="small">{esc(text)}</text>',
            ]
        )
    for j in schematic.get("junctions", []):
        x, y = [float(v) for v in j]
        lines.append(f'<circle class="node" cx="{x:.1f}" cy="{y:.1f}" r="5"/>')
    for g in schematic.get("grounds", []):
        x, y = [float(v) for v in g]
        lines.extend(ground(x, y))
    for label in schematic.get("labels", []):
        x, y = [float(v) for v in label.get("at", [0, 0])]
        cls = label.get("class", "small")
        lines.append(f'<text x="{x:.1f}" y="{y:.1f}" class="{esc(cls)}">{esc(label.get("text", ""))}</text>')
    for note in schematic.get("notes", []):
        x, y = [float(v) for v in note.get("at", [40, height - 30])]
        lines.append(f'<text x="{x:.1f}" y="{y:.1f}" class="note">{esc(note.get("text", ""))}</text>')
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
    try:
        svg = render(data)
    except Exception as exc:
        print(f"ERROR: {exc}", file=sys.stderr)
        return 2
    write_text(args.out, svg)
    print(f"Wrote {args.out}")
    return 0


if __name__ == "__main__":
    sys.exit(main())
