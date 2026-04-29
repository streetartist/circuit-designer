#!/usr/bin/env python3
"""Reusable Schemdraw motif primitives for Circuit DSL schematics."""

from __future__ import annotations

from dataclasses import dataclass, field
from typing import Any

from circuitdsl import component_map


Point = tuple[float, float]


@dataclass
class MotifContext:
    data: dict[str, Any]
    drawing: Any
    elm: Any
    comps: dict[str, dict[str, Any]] = field(init=False)
    anchors: dict[str, Point] = field(default_factory=dict)
    nodes: dict[str, Point] = field(default_factory=dict)
    motif_bounds: dict[str, tuple[float, float, float, float]] = field(default_factory=dict)
    wires: list[tuple[Point, Point]] = field(default_factory=list)
    labels: list[tuple[str, Point, tuple[float, float, float, float]]] = field(default_factory=list)
    obstacles: list[tuple[float, float, float, float]] = field(default_factory=list)

    def __post_init__(self) -> None:
        self.comps = component_map(self.data)

    def value(self, ref: str) -> str:
        comp = self.comps.get(ref, {})
        return str(comp.get("value", comp.get("mpn", "")))

    def label(self, ref: str) -> str:
        value = self.value(ref)
        return f"{ref} {value}" if value else ref

    def add_line(self, a: Point, b: Point) -> None:
        self.drawing.add(self.elm.Line().at(a).to(b))
        self.wires.append((a, b))

    def add_polyline(self, points: list[Point]) -> None:
        for a, b in zip(points, points[1:]):
            self.add_line(a, b)

    def add_ground(self, at: Point) -> None:
        self.drawing.add(self.elm.Ground().at(at))

    def add_dot(self, at: Point) -> None:
        self.drawing.add(self.elm.Dot().at(at))

    def add_label(self, text: str, at: Point, **kwargs: Any) -> None:
        self.drawing.add(self.elm.Label().at(at).label(text, **kwargs))
        width = max(0.45, min(1.8, max(len(line) for line in text.splitlines()) * 0.085))
        height = max(0.26, len(text.splitlines()) * 0.24)
        self.labels.append((text, at, (at[0] - width / 2, at[1] - height / 2, at[0] + width / 2, at[1] + height / 2)))

    def add_obstacle(self, rect: tuple[float, float, float, float], *, pad: float = 0.0) -> None:
        x1, y1, x2, y2 = rect
        self.obstacles.append((x1 - pad, y1 - pad, x2 + pad, y2 + pad))

    def _rects_overlap(self, a: tuple[float, float, float, float], b: tuple[float, float, float, float]) -> bool:
        ax1, ay1, ax2, ay2 = a
        bx1, by1, bx2, by2 = b
        return ax1 < bx2 and ax2 > bx1 and ay1 < by2 and ay2 > by1

    def add_label_smart(self, text: str, candidates: list[Point], **kwargs: Any) -> None:
        width = max(0.45, min(1.8, max(len(line) for line in text.splitlines()) * 0.085))
        height = max(0.26, len(text.splitlines()) * 0.24)
        best_at = candidates[0]
        best_score: tuple[int, int, float] | None = None
        for index, at in enumerate(candidates):
            rect = (at[0] - width / 2, at[1] - height / 2, at[0] + width / 2, at[1] + height / 2)
            obstacle_hits = sum(1 for obstacle in self.obstacles if self._rects_overlap(rect, obstacle))
            label_hits = sum(1 for placed in self.labels if self._rects_overlap(rect, placed[2]))
            score = (obstacle_hits, label_hits, float(index))
            if best_score is None or score < best_score:
                best_score = score
                best_at = at
        self.add_label(text, best_at, **kwargs)


def find_motif(data: dict[str, Any], motif_type: str) -> dict[str, Any] | None:
    intent = data.get("schematic_intent", {})
    for motif in intent.get("motifs", []):
        if motif.get("type") == motif_type:
            return motif
    return None


def require_motif(data: dict[str, Any], motif_type: str) -> dict[str, Any]:
    motif = find_motif(data, motif_type)
    if motif is None:
        raise ValueError(f"schematic_intent.motifs missing {motif_type!r}")
    return motif


def setup_drawing(data: dict[str, Any], unit: float = 2.0, fontsize: int = 10, lw: float = 2.0) -> MotifContext:
    try:
        import schemdraw
        import schemdraw.elements as elm
    except Exception as exc:
        raise RuntimeError("Schemdraw rendering requires schemdraw") from exc

    drawing = schemdraw.Drawing(unit=unit)
    drawing.config(fontsize=fontsize, lw=lw)
    return MotifContext(data=data, drawing=drawing, elm=elm)


def render_opamp_stage(ctx: MotifContext, stage: dict[str, Any], *, at: Point = (8.0, 0.0), out_x: float = 12.2) -> None:
    elm = ctx.elm
    op_ref = stage.get("opamp", "U1")
    op = ctx.drawing.add(elm.Opamp().at(at).label(f"{op_ref}\n{ctx.value(op_ref)}", loc="center"))

    minus = tuple(op.in1)
    plus = tuple(op.in2)
    opout = tuple(op.out)
    out_node = (out_x, 0.0)
    inv_node = (at[0] - 1.4, minus[1])

    ctx.add_line(opout, out_node)
    ctx.add_dot(out_node)
    ctx.add_label(str(stage.get("output", "OUT")), (out_x - 1.0, 0.28), loc="right")
    ctx.add_line(minus, inv_node)
    ctx.add_dot(inv_node)
    ctx.add_label(str(stage.get("minus_input", "INV")), (inv_node[0] - 0.46, inv_node[1] + 0.36))

    ctx.add_line(tuple(op.vd), (op.vd.x, 1.6))
    ctx.drawing.add(elm.Vdd().at((op.vd.x, 1.6)).label("+12V"))
    ctx.add_line(tuple(op.vs), (op.vs.x, -1.6))
    ctx.drawing.add(elm.Vss().at((op.vs.x, -1.6)).label("-12V"))

    ctx.anchors.update(
        {
            "opamp.plus": plus,
            "opamp.minus": minus,
            "opamp.out": opout,
            "OUT": out_node,
            "INV": inv_node,
        }
    )
    ctx.motif_bounds["opamp_stage"] = (at[0] - 1.0, at[1] - 1.6, out_x, at[1] + 1.8)


def render_output_load(ctx: MotifContext, motif: dict[str, Any], *, x: float | None = None) -> None:
    load_ref = motif.get("load", "RL")
    out_node = ctx.anchors[str(motif.get("from", "OUT"))]
    load_x = x if x is not None else out_node[0] + 1.25
    ctx.add_line(out_node, (load_x, out_node[1]))
    ctx.drawing.add(ctx.elm.Resistor().down().at((load_x, out_node[1])).label(ctx.label(load_ref), loc="right").length(1.55))
    ctx.add_ground((load_x, out_node[1] - 1.55))
    ctx.motif_bounds["output_load"] = (out_node[0], out_node[1] - 1.8, load_x + 0.8, out_node[1] + 0.4)


def render_wien_bridge(ctx: MotifContext, motif: dict[str, Any], *, top_y: float = 2.75, loop_y: float = 3.45) -> None:
    elm = ctx.elm
    r1, c1 = motif.get("series", ["R1", "C1"])
    r2, c2 = motif.get("shunt_parallel", ["R2", "C2"])
    out_node = ctx.anchors[str(motif.get("from", "OUT"))]
    plus = ctx.anchors["opamp.plus"]
    wien_node = (4.8, plus[1])
    r1_left = (1.32, top_y)
    r1_right = (2.98, top_y)
    loop_left = (0.72, loop_y)

    ctx.add_polyline([out_node, (out_node[0], loop_y), loop_left, (loop_left[0], top_y), r1_left])
    ctx.add_dot(r1_left)
    ctx.add_label(str(motif.get("from", "OUT")), (0.3, top_y - 0.22))
    ctx.drawing.add(elm.Resistor().at(r1_left).to(r1_right))
    ctx.add_label(f"{r1}\n{ctx.value(r1)}", (2.0, top_y - 0.82))
    ctx.add_line(r1_right, (3.28, top_y))
    ctx.drawing.add(elm.Capacitor().at((3.28, top_y)).to((4.48, top_y)))
    ctx.add_label(f"{c1}\n{ctx.value(c1)}", (3.9, top_y - 0.82))
    ctx.add_polyline([(4.48, top_y), (wien_node[0], top_y), wien_node, plus])
    ctx.add_dot(wien_node)

    shunt_bottom = wien_node[1] - 1.95
    r2_x = 1.85
    c2_x = 3.2
    ctx.add_line(wien_node, (r2_x, wien_node[1]))
    ctx.drawing.add(elm.Resistor().at((r2_x, wien_node[1])).to((r2_x, shunt_bottom)))
    ctx.add_label(ctx.label(r2), (r2_x - 0.45, shunt_bottom - 0.45))
    ctx.add_line(wien_node, (c2_x, wien_node[1]))
    ctx.drawing.add(elm.Capacitor().at((c2_x, wien_node[1])).to((c2_x, shunt_bottom)))
    ctx.add_label(ctx.label(c2), (c2_x - 0.15, wien_node[1] + 0.48))
    ctx.add_line((r2_x, shunt_bottom), (c2_x, shunt_bottom))
    ctx.add_ground(((r2_x + c2_x) / 2, shunt_bottom))

    ctx.anchors[str(motif.get("to", "WIEN_MID"))] = wien_node
    ctx.motif_bounds["wien_bridge"] = (0.4, shunt_bottom - 0.6, out_node[0], loop_y + 0.4)


def render_to_ground(
    ctx: MotifContext,
    ref: str,
    node_name: str,
    *,
    x_offset: float = -1.25,
    length: float = 1.45,
    side: str = "left",
) -> None:
    node = ctx.anchors[node_name]
    if side == "below":
        x = node[0] - 0.75
        bottom = node[1] - length
        ctx.add_line(node, (x, node[1]))
        ctx.add_dot(node)
        ctx.drawing.add(ctx.elm.Resistor().at((x, node[1])).to((x, bottom)))
        ctx.add_label(f"{ref}\n{ctx.value(ref)}", (x - 0.72, node[1] - 0.82))
        ctx.add_ground((x, bottom))
        return
    x = node[0] + x_offset
    bottom = node[1] - length
    ctx.add_line(node, (x, node[1]))
    ctx.add_dot(node)
    ctx.drawing.add(ctx.elm.Resistor().at((x, node[1])).to((x, bottom)))
    ctx.add_label(f"{ref}\n{ctx.value(ref)}", (x - 1.05, node[1] + 0.38))
    ctx.add_ground((x, bottom))


def render_feedback_resistor(ctx: MotifContext, ref: str, from_node: str, to_node: str, *, y: float = -3.2) -> None:
    src = ctx.anchors[from_node]
    dst = ctx.anchors[to_node]
    left_x = dst[0] + 0.85
    right_x = src[0] - 2.2
    ctx.add_polyline([src, (src[0], y), (right_x, y)])
    ctx.drawing.add(ctx.elm.Resistor().at((right_x, y)).to((left_x, y)))
    ctx.add_label(ctx.label(ref), ((left_x + right_x) / 2, y + 0.62))
    ctx.add_polyline([(left_x, y), (dst[0], y), dst])


def render_antiparallel_diode_clamp(ctx: MotifContext, refs: list[str], from_node: str, to_node: str, *, y: float = -4.45) -> None:
    src = ctx.anchors[from_node]
    dst = ctx.anchors[to_node]
    left = dst[0]
    right = src[0]
    top = y + 0.28
    bottom = y - 0.42
    d1, d2 = refs
    ctx.add_line((right, -3.2), (right, top))
    ctx.add_line((left, -3.2), (left, top))
    ctx.add_line((left, top), (left + 0.95, top))
    ctx.drawing.add(ctx.elm.Diode().at((left + 0.95, top)).to((right - 2.15, top)))
    ctx.add_line((right - 2.15, top), (right, top))
    ctx.add_label(d1, ((left + right) / 2, top + 0.42))
    ctx.add_line((left, bottom), (left + 0.95, bottom))
    ctx.drawing.add(ctx.elm.Diode().at((right - 2.15, bottom)).to((left + 0.95, bottom)))
    ctx.add_line((right - 2.15, bottom), (right, bottom))
    ctx.add_line((left, top), (left, bottom))
    ctx.add_line((right, top), (right, bottom))
    ctx.add_label(d2, ((left + right) / 2, bottom - 0.42))


def render_feedback_gain(ctx: MotifContext, motif: dict[str, Any]) -> None:
    from_node = str(motif.get("from", "OUT"))
    to_node = str(motif.get("to", "INV"))
    if to_node not in ctx.anchors:
        minus = ctx.anchors["opamp.minus"]
        inv = ctx.anchors["INV"]
        ctx.add_line(minus, inv)
        ctx.anchors[to_node] = inv
    if motif.get("to_ground"):
        side = str(motif.get("to_ground_side", "left"))
        render_to_ground(ctx, str(motif["to_ground"]), to_node, side=side)
    if motif.get("feedback"):
        render_feedback_resistor(ctx, str(motif["feedback"]), from_node, to_node)
    if motif.get("clamp_parallel"):
        render_antiparallel_diode_clamp(ctx, list(motif["clamp_parallel"]), from_node, to_node)


def ensure_anchor_from_opamp_minus(ctx: MotifContext, node_name: str) -> None:
    if node_name in ctx.anchors:
        return
    minus = ctx.anchors["opamp.minus"]
    inv = ctx.anchors["INV"]
    ctx.add_line(minus, inv)
    ctx.add_dot(inv)
    ctx.add_label(node_name, (inv[0] - 0.42, inv[1] + 0.34))
    ctx.anchors[node_name] = inv


def render_motif_intent(ctx: MotifContext) -> None:
    intent = ctx.data.get("schematic_intent", {})
    if intent.get("topology") == "buck_converter_async":
        for motif in intent.get("motifs", []):
            if motif.get("type") == "buck_converter_async":
                render_buck_converter_async(ctx, motif)
                return
        raise ValueError("buck_converter_async topology requires buck_converter_async motif")
    if intent.get("topology") == "breathing_led_555":
        for motif in intent.get("motifs", []):
            if motif.get("type") == "breathing_led_555":
                render_breathing_led_555(ctx, motif)
                return
        raise ValueError("breathing_led_555 topology requires breathing_led_555 motif")
    stage = intent.get("main_stage", {})
    if stage.get("type") not in {"non_inverting_opamp", "opamp_non_inverting_stage", None}:
        raise ValueError(f"unsupported main_stage.type: {stage.get('type')!r}")
    render_opamp_stage(ctx, stage)
    motifs = intent.get("motifs", [])
    for motif in motifs:
        if motif.get("type") == "input_source":
            render_input_source(ctx, motif)
    for motif in motifs:
        mtype = motif.get("type")
        if mtype == "input_source":
            continue
        if mtype == "wien_bridge":
            render_wien_bridge(ctx, motif)
        elif mtype == "feedback_gain":
            render_feedback_gain(ctx, motif)
        elif mtype == "to_ground":
            node = str(motif.get("from", motif.get("node", "INV")))
            ensure_anchor_from_opamp_minus(ctx, node)
            render_to_ground(
                ctx,
                str(motif.get("component", motif.get("ref", "R"))),
                node,
                side=str(motif.get("side", motif.get("place", "left"))),
            )
        elif mtype == "feedback_resistor":
            to_node = str(motif.get("to", "INV"))
            ensure_anchor_from_opamp_minus(ctx, to_node)
            render_feedback_resistor(
                ctx,
                str(motif.get("component", motif.get("ref", "R"))),
                str(motif.get("from", "OUT")),
                to_node,
                y=float(motif.get("y", -3.2)),
            )
        elif mtype == "antiparallel_diode_clamp":
            to_node = str(motif.get("to", "INV"))
            ensure_anchor_from_opamp_minus(ctx, to_node)
            render_antiparallel_diode_clamp(
                ctx,
                list(motif.get("diodes", motif.get("components", ["D1", "D2"]))),
                str(motif.get("from", "OUT")),
                to_node,
                y=float(motif.get("y", -4.45)),
            )
        elif mtype == "output_load":
            render_output_load(ctx, motif)
        elif mtype == "input_source":
            render_input_source(ctx, motif)
        else:
            raise ValueError(f"unsupported schematic motif: {mtype!r}")


def render_input_source(ctx: MotifContext, motif: dict[str, Any]) -> None:
    node_name = str(motif.get("to", "IN"))
    target = str(motif.get("target", "opamp.plus"))
    target_point = ctx.anchors.get(target)
    if target_point is None:
        raise ValueError(f"input_source target anchor not found: {target!r}")
    left = (target_point[0] - 3.0, target_point[1])
    ctx.add_label(node_name, (left[0] - 0.45, left[1] + 0.25))
    ctx.add_dot(left)
    ctx.add_line(left, target_point)
    ctx.anchors[node_name] = left


def render_buck_converter_async(ctx: MotifContext, motif: dict[str, Any]) -> None:
    elm = ctx.elm
    vin = str(motif.get("vin_source", "VIN"))
    sw = str(motif.get("switch", "SW1"))
    diode = str(motif.get("diode", "D1"))
    ind = str(motif.get("inductor", "L1"))
    cap = str(motif.get("capacitor", "C1"))
    load = str(motif.get("load", "RL"))

    vin_top = (1.0, 1.8)
    vin_bot = (1.0, -1.6)
    sw_left = (1.0, 1.8)
    sw_right = (3.0, 1.8)
    switch_node = (3.0, 0.0)
    out_left = (5.0, 0.0)
    out_node = (8.0, 0.0)
    ground_y = -1.7

    ctx.drawing.add(elm.SourceV().at(vin_bot).to(vin_top).label(vin, loc="left"))
    ctx.add_ground(vin_bot)
    ctx.drawing.add(elm.Switch().at(sw_left).to(sw_right).label(sw))
    ctx.add_polyline([sw_right, (3.0, 0.0)])
    ctx.add_dot(switch_node)
    ctx.add_label("SW", (2.48, 0.72))

    ctx.drawing.add(elm.Diode().at((3.0, ground_y)).to(switch_node))
    ctx.add_label(diode, (3.45, -0.92))
    ctx.add_ground((3.0, ground_y))

    ctx.drawing.add(elm.Inductor().at(switch_node).to(out_left).label(f"{ind} {ctx.value(ind)}"))
    ctx.add_line(out_left, out_node)
    ctx.add_dot(out_node)
    ctx.add_label("VOUT", (out_node[0] - 0.05, out_node[1] + 0.5))

    ctx.drawing.add(elm.Capacitor().at((6.1, 0.0)).to((6.1, ground_y)))
    ctx.add_label(f"{cap} {ctx.value(cap)}", (6.45, -0.35))
    ctx.add_ground((6.1, ground_y))

    ctx.drawing.add(elm.Resistor().at(out_node).to((out_node[0], ground_y)))
    ctx.add_label(f"{load} {ctx.value(load)}", (out_node[0] + 0.68, -0.55))
    ctx.add_ground((out_node[0], ground_y))

    ctx.anchors.update({"VIN": vin_top, "SW": switch_node, "VOUT": out_node, "GND": (3.0, ground_y)})


def render_breathing_led_555(ctx: MotifContext, motif: dict[str, Any]) -> None:
    elm = ctx.elm

    vcc = str(motif.get("vcc_source", "V1"))
    timer_ref = str(motif.get("timer", "U1"))
    r_charge = str(motif.get("charge_resistor", "R1"))
    r_discharge = str(motif.get("discharge_resistor", "R2"))
    c_timing = str(motif.get("timing_capacitor", "C1"))
    c_shape = str(motif.get("shape_capacitor", "C2"))
    c_ctrl = str(motif.get("control_capacitor", "C3"))
    r_base = str(motif.get("base_resistor", "R3"))
    q_drive = str(motif.get("transistor", "Q1"))
    r_led = str(motif.get("led_resistor", "R4"))
    led_ref = str(motif.get("led", "D1"))

    vcc_top = (1.0, 4.2)
    vcc_bot = (1.0, 0.8)
    rail_start = (1.0, 4.2)
    rail_end = (11.8, 4.2)
    gnd_y = -3.8

    ctx.drawing.add(elm.SourceV().at(vcc_bot).to(vcc_top).label(f"{vcc}\n{ctx.value(vcc)}", loc="left"))
    ctx.add_ground(vcc_bot)
    ctx.add_line(rail_start, rail_end)
    ctx.add_label("VCC", (1.6, 4.55))

    timer_box = ctx.drawing.add(
        elm.Ic(
            pins=[
                elm.IcPin(name="VCC", side="left", slot="1/4"),
                elm.IcPin(name="TRIG", side="left", slot="2/4"),
                elm.IcPin(name="THR", side="left", slot="3/4"),
                elm.IcPin(name="GND", side="left", slot="4/4"),
                elm.IcPin(name="OUT", side="right", slot="1/4"),
                elm.IcPin(name="DIS", side="right", slot="2/4"),
                elm.IcPin(name="RST", side="right", slot="3/4"),
                elm.IcPin(name="CTRL", side="right", slot="4/4"),
            ],
            edgepadW=0.5,
            edgepadH=0.4,
            pinspacing=0.9,
            leadlen=0.9,
            lofst=0.2,
            label=f"{timer_ref}\nNE555",
        ).at((5.6, 0.2))
    )

    pin_vcc = tuple(timer_box.absanchors["VCC"])
    pin_trig = tuple(timer_box.absanchors["TRIG"])
    pin_thr = tuple(timer_box.absanchors["THR"])
    pin_gnd = tuple(timer_box.absanchors["GND"])
    pin_out = tuple(timer_box.absanchors["OUT"])
    pin_dis = tuple(timer_box.absanchors["DIS"])
    pin_rst = tuple(timer_box.absanchors["RST"])
    pin_ctrl = tuple(timer_box.absanchors["CTRL"])

    ctx.add_line(pin_vcc, (pin_vcc[0], 4.2))
    ctx.add_dot((pin_vcc[0], 4.2))
    ctx.add_line((pin_vcc[0], 4.2), (pin_rst[0], 4.2))
    ctx.add_line(pin_rst, (pin_rst[0], 4.2))
    ctx.add_line((pin_rst[0], 4.2), rail_end)
    ctx.add_line(pin_gnd, (pin_gnd[0], gnd_y))
    ctx.add_ground((pin_gnd[0], gnd_y))

    trig_join = (pin_trig[0] - 1.0, pin_trig[1])
    thr_join = (pin_thr[0] - 0.7, pin_thr[1])
    timing_node = (2.4, -0.7)
    dis_left = (9.35, pin_dis[1])
    dis_bottom_y = 0.1
    charge_top = (dis_left[0], 4.2)

    ctx.add_polyline([pin_trig, trig_join, (trig_join[0], timing_node[1]), timing_node])
    ctx.add_polyline([pin_thr, thr_join, (thr_join[0], timing_node[1]), timing_node])
    ctx.add_dot(timing_node)
    ctx.add_label("TIMING", (timing_node[0] - 0.15, timing_node[1] + 0.45))

    ctx.drawing.add(elm.Capacitor().at(timing_node).to((timing_node[0], gnd_y + 0.6)))
    ctx.add_label(f"{c_timing}\n{ctx.value(c_timing)}", (timing_node[0] + 0.55, -2.0))
    ctx.add_ground((timing_node[0], gnd_y + 0.6))

    ctx.add_line(pin_dis, dis_left)
    ctx.drawing.add(elm.Resistor().at(dis_left).to((dis_left[0], dis_bottom_y)))
    ctx.add_label(f"{r_discharge}\n{ctx.value(r_discharge)}", (dis_left[0] + 0.85, 0.7))
    ctx.add_polyline([(dis_left[0], dis_bottom_y), (dis_left[0], timing_node[1]), timing_node])

    ctx.drawing.add(elm.Resistor().at(charge_top).to((4.2, 4.2)))
    ctx.add_label(f"{r_charge}\n{ctx.value(r_charge)}", (5.9, 4.75))
    ctx.add_polyline([(4.2, 4.2), (4.2, timing_node[1]), timing_node])

    ctrl_drop = (pin_ctrl[0] + 0.8, pin_ctrl[1])
    ctx.add_line(pin_ctrl, ctrl_drop)
    ctx.drawing.add(elm.Capacitor().at(ctrl_drop).to((ctrl_drop[0], gnd_y + 1.0)))
    ctx.add_label(f"{c_ctrl}\n{ctx.value(c_ctrl)}", (ctrl_drop[0] + 0.55, ctrl_drop[1] - 0.7))
    ctx.add_ground((ctrl_drop[0], gnd_y + 1.0))

    shape_node = (10.6, pin_out[1])
    base_node = (10.6, -0.8)
    ctx.add_polyline([pin_out, (shape_node[0], pin_out[1])])
    ctx.add_dot(shape_node)
    ctx.add_label("PWM", (shape_node[0] - 0.15, shape_node[1] + 0.45))

    ctx.drawing.add(elm.Capacitor().at(shape_node).to(base_node))
    ctx.add_label(f"{c_shape}\n{ctx.value(c_shape)}", (11.15, 0.95))

    ctx.drawing.add(elm.Resistor().at(base_node).to((base_node[0], gnd_y + 0.7)))
    ctx.add_label(f"{r_base}\n{ctx.value(r_base)}", (11.1, -2.0))
    ctx.add_ground((base_node[0], gnd_y + 0.7))
    ctx.add_dot(base_node)

    q = ctx.drawing.add(elm.BjtNpn(circle=False).at((13.4, -1.2)))
    base_anchor = tuple(q.base)
    collector_anchor = tuple(q.collector)
    emitter_anchor = tuple(q.emitter)
    ctx.add_polyline([base_node, (base_anchor[0] - 0.7, base_node[1]), (base_anchor[0] - 0.7, base_anchor[1]), base_anchor])
    ctx.add_label(f"{q_drive}\nNPN", (13.9, -0.1))
    ctx.add_line(emitter_anchor, (emitter_anchor[0], gnd_y))
    ctx.add_ground((emitter_anchor[0], gnd_y))

    led_top = (collector_anchor[0], 4.2)
    led_mid = (collector_anchor[0], 2.8)
    ctx.drawing.add(elm.Resistor().down().at(led_top).label(f"{r_led}\n{ctx.value(r_led)}", loc="right").length(1.4))
    ctx.drawing.add(elm.LED().down().at(led_mid).label(f"{led_ref}\nLED", loc="right").length(1.4))
    ctx.add_line((collector_anchor[0], 1.4), collector_anchor)
    ctx.add_dot(collector_anchor)

    ctx.motif_bounds["breathing_led_555"] = (0.5, gnd_y - 0.3, 14.8, 4.8)
