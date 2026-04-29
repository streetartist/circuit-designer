#!/usr/bin/env python3
"""Render motif-driven schematic SVG from Circuit DSL.

This renderer is intentionally conservative: it supports known analog motifs and
fails fast when the DSL does not provide a recognized schematic intent. That is
better than generating a misleading, ugly schematic from a flat netlist.
"""

from __future__ import annotations

import argparse
import html
import sys
from typing import Any

from circuitdsl import component_map, load_dsl, validate, write_text


def esc(value: Any) -> str:
    return html.escape(str(value))


def value(comps: dict[str, dict[str, Any]], ref: str) -> str:
    comp = comps.get(ref, {})
    return str(comp.get("value", comp.get("mpn", "")))


def line(x1: float, y1: float, x2: float, y2: float, cls: str = "wire") -> str:
    return f'<line class="{cls}" x1="{x1:g}" y1="{y1:g}" x2="{x2:g}" y2="{y2:g}"/>'


def wire(points: list[tuple[float, float]]) -> str:
    attr = " ".join(f"{x:g},{y:g}" for x, y in points)
    return f'<polyline class="wire" points="{attr}"/>'


def dot(x: float, y: float) -> str:
    return f'<circle class="node" cx="{x:g}" cy="{y:g}" r="5"/>'


def net_label(text: str, x: float, y: float, anchor: str = "start") -> list[str]:
    w = max(52, len(text) * 12 + 20)
    if anchor == "end":
        x -= w
    return [
        f'<path class="netlabel" d="M {x:g} {y - 16:g} L {x + w - 12:g} {y - 16:g} L {x + w:g} {y:g} L {x + w - 12:g} {y + 16:g} L {x:g} {y + 16:g} Z"/>',
        f'<text x="{x + 10:g}" y="{y + 6:g}" class="nettext">{esc(text)}</text>',
    ]


def ground(x: float, y: float) -> list[str]:
    return [
        line(x, y, x, y + 18, "part"),
        line(x - 28, y + 18, x + 28, y + 18, "part"),
        line(x - 18, y + 36, x + 18, y + 36, "part"),
        line(x - 8, y + 54, x + 8, y + 54, "part"),
    ]


def resistor(ref: str, val: str, x1: float, y1: float, x2: float, y2: float) -> list[str]:
    if abs(y1 - y2) < 1:
        y = y1
        left = min(x1, x2)
        right = max(x1, x2)
        cx = (left + right) / 2
        body_w = min(76, max(50, right - left - 42))
        body_h = 28
        bx = cx - body_w / 2
        return [
            line(left, y, bx, y),
            f'<rect class="part-box" x="{bx:g}" y="{y - body_h / 2:g}" width="{body_w:g}" height="{body_h:g}"/>',
            line(bx + body_w, y, right, y),
            f'<text x="{cx - 34:g}" y="{y - 26:g}">{esc(ref)} {esc(val)}</text>',
        ]
    x = x1
    top = min(y1, y2)
    bottom = max(y1, y2)
    cy = (top + bottom) / 2
    body_w = 30
    body_h = min(76, max(50, bottom - top - 42))
    by = cy - body_h / 2
    return [
        line(x, top, x, by),
        f'<rect class="part-box" x="{x - body_w / 2:g}" y="{by:g}" width="{body_w:g}" height="{body_h:g}"/>',
        line(x, by + body_h, x, bottom),
        f'<text x="{x + 26:g}" y="{cy + 6:g}">{esc(ref)} {esc(val)}</text>',
    ]


def capacitor(ref: str, val: str, x1: float, y1: float, x2: float, y2: float) -> list[str]:
    if abs(y1 - y2) < 1:
        y = y1
        cx = (x1 + x2) / 2
        return [
            line(x1, y, cx - 11, y),
            line(cx - 11, y - 27, cx - 11, y + 27, "part"),
            line(cx + 11, y - 27, cx + 11, y + 27, "part"),
            line(cx + 11, y, x2, y),
            f'<text x="{cx - 36:g}" y="{y - 34:g}">{esc(ref)} {esc(val)}</text>',
        ]
    x = x1
    cy = (y1 + y2) / 2
    return [
        line(x, y1, x, cy - 11),
        line(x - 27, cy - 11, x + 27, cy - 11, "part"),
        line(x - 27, cy + 11, x + 27, cy + 11, "part"),
        line(x, cy + 11, x, y2),
        f'<text x="{x + 34:g}" y="{cy + 6:g}">{esc(ref)} {esc(val)}</text>',
    ]


def diode(ref: str, x1: float, y: float, x2: float, orientation: str) -> list[str]:
    cx = (x1 + x2) / 2
    parts = [line(x1, y, cx - 34, y), line(cx + 34, y, x2, y)]
    if orientation == "left":
        parts.extend(
            [
                f'<polygon class="part-fill" points="{cx + 22:g},{y - 26:g} {cx + 22:g},{y + 26:g} {cx - 22:g},{y:g}"/>',
                line(cx - 28, y - 28, cx - 28, y + 28, "part"),
            ]
        )
    else:
        parts.extend(
            [
                f'<polygon class="part-fill" points="{cx - 22:g},{y - 26:g} {cx - 22:g},{y + 26:g} {cx + 22:g},{y:g}"/>',
                line(cx + 28, y - 28, cx + 28, y + 28, "part"),
            ]
        )
    parts.append(f'<text x="{cx - 20:g}" y="{y - 38:g}">{esc(ref)}</text>')
    return parts


def opamp(ref: str, val: str, x: float, y: float) -> list[str]:
    return [
        f'<polygon class="symbol-fill" points="{x - 100:g},{y - 110:g} {x - 100:g},{y + 110:g} {x + 110:g},{y:g}"/>',
        f'<text x="{x - 80:g}" y="{y - 50:g}" class="label">+</text>',
        f'<text x="{x - 76:g}" y="{y + 60:g}" class="label">-</text>',
        f'<text x="{x - 10:g}" y="{y - 4:g}" class="label">{esc(ref)}</text>',
        f'<text x="{x - 28:g}" y="{y + 24:g}" class="small">{esc(val)}</text>',
    ]


def rail(text: str, x: float, y: float) -> list[str]:
    return [
        f'<rect class="rail" x="{x - 42:g}" y="{y - 18:g}" width="84" height="36" rx="6"/>',
        f'<text x="{x - 24:g}" y="{y + 7:g}" class="small">{esc(text)}</text>',
    ]


def find_motif(intent: dict[str, Any], motif_type: str) -> dict[str, Any]:
    for motif in intent.get("motifs", []):
        if motif.get("type") == motif_type:
            return motif
    raise ValueError(f"schematic_intent.motifs missing {motif_type!r}")


def render_wien_bridge_oscillator(data: dict[str, Any]) -> str:
    comps = component_map(data)
    intent = data["schematic_intent"]
    stage = intent.get("main_stage", {})
    bridge = find_motif(intent, "wien_bridge")
    feedback = find_motif(intent, "feedback_gain")
    load = find_motif(intent, "output_load")

    op_ref = stage.get("opamp", "U1")
    series = bridge.get("series", ["R1", "C1"])
    shunt = bridge.get("shunt_parallel", ["R2", "C2"])
    r_lower = feedback.get("to_ground", "R3")
    r_fb = feedback.get("feedback", "R4")
    clamp = feedback.get("clamp_parallel", ["D1", "D2"])
    load_ref = load.get("load", "RL")

    width = 1280
    height = 760
    lines: list[str] = [
        f'<svg xmlns="http://www.w3.org/2000/svg" width="{width}" height="{height}" viewBox="0 0 {width} {height}">',
        "<style>",
        "text{font-family:Arial,Helvetica,sans-serif;fill:#172026;font-size:18px}",
        ".title{font-size:30px;font-weight:700}.small{font-size:14px;fill:#4b5563}.note{font-size:13px;fill:#59636e}.label{font-weight:700}",
        ".wire{stroke:#172026;stroke-width:3;fill:none;stroke-linecap:round;stroke-linejoin:round}",
        ".part{stroke:#172026;stroke-width:3;fill:none;stroke-linecap:round;stroke-linejoin:round}",
        ".symbol-fill,.part-fill{stroke:#172026;stroke-width:3;fill:#fffaf0;stroke-linejoin:round}",
        ".part-box{stroke:#172026;stroke-width:3;fill:#fffaf0}",
        ".node{fill:#172026}.rail{fill:#eef8f5;stroke:#0f766e;stroke-width:2}.netlabel{fill:#eef2ff;stroke:#4f46e5;stroke-width:1.5}.nettext{font-size:14px;font-weight:700;fill:#312e81}",
        "</style>",
        '<text x="40" y="46" class="title">Wien Bridge Sine Wave Oscillator</text>',
        '<text x="40" y="74" class="small">Continuous schematic from schematic_intent: Wien bridge to + input, gain/limit feedback to - input, output load at right.</text>',
    ]

    # Coordinates deliberately match a familiar continuous analog schematic.
    out_x = 955
    out_y = 350
    plus_x = 570
    plus_y = 300
    minus_x = 570
    minus_y = 405
    inv_x = 505
    inv_y = minus_y
    top_y = 145
    wien_x = 445
    gnd_y = 640

    # Main op-amp and output path.
    lines.extend(opamp(op_ref, value(comps, op_ref), 680, out_y))
    lines.extend(rail("+12V", 680, 158))
    lines.extend(rail("-12V", 680, 556))
    lines.extend([line(680, 176, 680, 240), line(680, 460, 680, 538)])
    lines.extend([line(790, out_y, out_x, out_y), dot(out_x, out_y)])
    lines.append(f'<text x="{out_x + 18}" y="{out_y + 6}" class="label">OUT</text>')

    # Positive feedback: continuous OUT -> R1 -> C1 -> + input path.
    lines.append('<text x="220" y="118" class="label">Wien bridge positive feedback</text>')
    lines.extend([wire([(out_x, out_y), (out_x, top_y), (240, top_y)])])
    lines.extend(resistor(series[0], value(comps, series[0]), 240, top_y, 360, top_y))
    lines.extend(capacitor(series[1], value(comps, series[1]), 360, top_y, 500, top_y))
    lines.extend([wire([(500, top_y), (wien_x, top_y), (wien_x, plus_y), (plus_x, plus_y)]), dot(wien_x, plus_y)])
    lines.append(f'<text x="{wien_x - 116}" y="{plus_y - 12}" class="small">WIEN_MID</text>')

    # Shunt R2/C2 in parallel from WIEN_MID to ground, directly under the + input node.
    lines.extend([wire([(wien_x, plus_y), (365, plus_y), (365, 380)]), wire([(wien_x, plus_y), (515, plus_y), (515, 380)])])
    lines.extend(resistor(shunt[0], value(comps, shunt[0]), 365, 380, 365, 515))
    lines.extend(capacitor(shunt[1], value(comps, shunt[1]), 515, 380, 515, 515))
    lines.extend([wire([(365, 515), (365, 560), (515, 560), (515, 515)]), line(440, 560, 440, 585)])
    lines.extend(ground(440, 585))

    # Inverting node: short local connection from - input to the feedback network.
    lines.extend([line(plus_x, minus_y, inv_x, inv_y), dot(inv_x, inv_y)])
    lines.append(f'<text x="{inv_x - 58}" y="{inv_y - 12}" class="small">INV</text>')

    # R3 from INV to ground.
    lines.extend(resistor(r_lower, value(comps, r_lower), inv_x, inv_y, inv_x, 505))
    lines.extend(ground(inv_x, 530))

    # R4 feedback: one clean rectangular loop from OUT to INV.
    fb_y = 560
    lines.extend([wire([(out_x, out_y), (out_x, fb_y), (840, fb_y)])])
    lines.extend(resistor(r_fb, value(comps, r_fb), 840, fb_y, 650, fb_y))
    lines.extend([wire([(650, fb_y), (inv_x, fb_y), (inv_x, inv_y)])])

    # D1/D2 clamp in parallel with R4, on a second clean branch between the same nodes.
    clamp_y1 = 630
    clamp_y2 = 685
    lines.extend([wire([(out_x, fb_y), (out_x, clamp_y1), (840, clamp_y1)]), wire([(inv_x, fb_y), (inv_x, clamp_y1), (650, clamp_y1)])])
    lines.extend(diode(clamp[0], 650, clamp_y1, 840, "right"))
    lines.extend([wire([(650, clamp_y2), (840, clamp_y2)]), line(650, clamp_y1, 650, clamp_y2), line(840, clamp_y1, 840, clamp_y2)])
    lines.extend(diode(clamp[1], 650, clamp_y2, 840, "left"))

    # Output load.
    lines.extend([line(out_x, out_y, 1100, out_y), line(1100, out_y, 1100, 415)])
    lines.extend(resistor(load_ref, value(comps, load_ref), 1100, 415, 1100, 535))
    lines.extend(ground(1100, 560))

    lines.append('<text x="40" y="738" class="note">Continuous layout: one outer feedback loop, local grounds, rectangular passive symbols, and no cross-page net labels in the main circuit.</text>')
    lines.append("</svg>")
    return "\n".join(lines)


def render(data: dict[str, Any]) -> str:
    intent = data.get("schematic_intent")
    if not isinstance(intent, dict):
        raise ValueError("DSL has no schematic_intent object")
    topology = intent.get("topology")
    if topology == "wien_bridge_oscillator":
        return render_wien_bridge_oscillator(data)
    raise ValueError(f"Unsupported schematic_intent.topology: {topology!r}")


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
