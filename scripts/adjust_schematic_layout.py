#!/usr/bin/env python3
"""Auto-adjust orthogonal schematic wires to avoid component boxes."""

from __future__ import annotations

import argparse
import heapq
import json
import math
from copy import deepcopy
from typing import Any

from circuitdsl import component_map, load_dsl, write_text


Point = tuple[float, float]
GridPoint = tuple[int, int]
Box = tuple[float, float, float, float]


def component_box(item: dict[str, Any], comps: dict[str, dict[str, Any]], margin: float = 18.0) -> Box:
    ref = str(item["ref"])
    comp = comps.get(ref, {})
    ctype = str(item.get("symbol", comp.get("type", "component"))).lower()
    x, y = [float(v) for v in item.get("at", [0, 0])]
    orient = str(item.get("orient", "right")).lower()
    if ctype == "opamp":
        w, h = 210.0, 220.0
    elif ctype in {"resistor", "inductor"}:
        w, h = (120.0, 42.0) if orient not in {"down", "up", "vertical"} else (42.0, 120.0)
    elif ctype == "capacitor":
        w, h = (72.0, 54.0) if orient not in {"down", "up", "vertical"} else (54.0, 72.0)
    elif ctype == "diode":
        w, h = 76.0, 56.0
    elif ctype in {"vsource", "voltage_source", "sourcev"}:
        w, h = 76.0, 76.0
    elif ctype == "switch":
        w, h = (70.0, 42.0) if orient not in {"down", "up", "vertical"} else (42.0, 70.0)
    else:
        w, h = 84.0, 48.0
    return (x - w / 2 - margin, y - h / 2 - margin, x + w / 2 + margin, y + h / 2 + margin)


def point_in_box(point: Point, box: Box) -> bool:
    x, y = point
    x1, y1, x2, y2 = box
    return x1 <= x <= x2 and y1 <= y <= y2


def segment_hits_box(a: Point, b: Point, box: Box) -> bool:
    x1, y1 = a
    x2, y2 = b
    bx1, by1, bx2, by2 = box
    if abs(y1 - y2) < 1e-6:
        y = y1
        if not (by1 <= y <= by2):
            return False
        return max(min(x1, x2), bx1) < min(max(x1, x2), bx2)
    if abs(x1 - x2) < 1e-6:
        x = x1
        if not (bx1 <= x <= bx2):
            return False
        return max(min(y1, y2), by1) < min(max(y1, y2), by2)
    return False


def path_hits_obstacle(points: list[Point], boxes: list[Box], *, exempt: list[Box]) -> bool:
    for a, b in zip(points, points[1:]):
        for box in boxes:
            if box in exempt:
                continue
            if segment_hits_box(a, b, box):
                return True
    return False


def snap(point: Point, grid: float) -> GridPoint:
    return (int(round(point[0] / grid)), int(round(point[1] / grid)))


def unsnap(point: GridPoint, grid: float) -> Point:
    return (point[0] * grid, point[1] * grid)


def collapse_path(points: list[Point]) -> list[list[float]]:
    if len(points) <= 2:
        return [[x, y] for x, y in points]
    out = [points[0]]
    for idx, point in enumerate(points[1:-1], start=1):
        prev = out[-1]
        nxt = points[idx + 1]
        if (abs(prev[0] - point[0]) < 1e-6 and abs(point[0] - nxt[0]) < 1e-6) or (
            abs(prev[1] - point[1]) < 1e-6 and abs(point[1] - nxt[1]) < 1e-6
        ):
            continue
        out.append(point)
    out.append(points[-1])
    return [[x, y] for x, y in out]


def astar_route(
    start: Point,
    goal: Point,
    boxes: list[Box],
    *,
    grid: float,
    canvas: tuple[float, float],
    exempt: list[Box],
) -> list[Point] | None:
    start_g = snap(start, grid)
    goal_g = snap(goal, grid)
    max_x = int(math.ceil(canvas[0] / grid))
    max_y = int(math.ceil(canvas[1] / grid))

    def blocked(node: GridPoint) -> bool:
        point = unsnap(node, grid)
        if node in {start_g, goal_g}:
            return False
        for box in boxes:
            if box in exempt:
                continue
            if point_in_box(point, box):
                return True
        return False

    frontier: list[tuple[float, float, GridPoint, tuple[int, int] | None]] = []
    heapq.heappush(frontier, (0.0, 0.0, start_g, None))
    came_from: dict[tuple[GridPoint, tuple[int, int] | None], tuple[GridPoint, tuple[int, int] | None] | None] = {(start_g, None): None}
    cost_so_far: dict[tuple[GridPoint, tuple[int, int] | None], float] = {(start_g, None): 0.0}
    directions = [(1, 0), (-1, 0), (0, 1), (0, -1)]

    while frontier:
        _prio, cost, current, direction = heapq.heappop(frontier)
        if current == goal_g:
            state = (current, direction)
            rev: list[Point] = [goal]
            while state is not None:
                prev = came_from[state]
                node, _dir = state
                if node not in {start_g, goal_g}:
                    rev.append(unsnap(node, grid))
                state = prev
            rev.append(start)
            rev.reverse()
            return rev
        for next_dir in directions:
            nxt = (current[0] + next_dir[0], current[1] + next_dir[1])
            if nxt[0] < 0 or nxt[1] < 0 or nxt[0] > max_x or nxt[1] > max_y or blocked(nxt):
                continue
            turn_penalty = 0.35 if direction and direction != next_dir else 0.0
            next_cost = cost + 1.0 + turn_penalty
            state = (nxt, next_dir)
            if state not in cost_so_far or next_cost < cost_so_far[state]:
                cost_so_far[state] = next_cost
                heuristic = abs(goal_g[0] - nxt[0]) + abs(goal_g[1] - nxt[1])
                heapq.heappush(frontier, (next_cost + heuristic, next_cost, nxt, next_dir))
                came_from[state] = (current, direction)
    return None


def adjust_schematic(data: dict[str, Any], *, grid: float = 20.0, clearance: float = 18.0) -> dict[str, Any]:
    adjusted = deepcopy(data)
    schematic = adjusted.get("schematic")
    if not isinstance(schematic, dict):
        return adjusted
    comps = component_map(adjusted)
    boxes = [component_box(item, comps, clearance) for item in schematic.get("components", [])]
    canvas = schematic.get("canvas", {})
    bounds = (float(canvas.get("width", 1280.0)), float(canvas.get("height", 760.0)))

    for wire in schematic.get("wires", []):
        points = [tuple(map(float, p)) for p in wire.get("points", [])]
        if len(points) < 2:
            continue
        start = points[0]
        end = points[-1]
        exempt = [box for box in boxes if point_in_box(start, box) or point_in_box(end, box)]
        if not path_hits_obstacle(points, boxes, exempt=exempt):
            continue
        rerouted = astar_route(start, end, boxes, grid=grid, canvas=bounds, exempt=exempt)
        if rerouted:
            wire["points"] = collapse_path(rerouted)
    schematic["auto_adjusted"] = True
    schematic["auto_adjust_grid"] = grid
    schematic["auto_adjust_clearance"] = clearance
    return adjusted


def main() -> int:
    parser = argparse.ArgumentParser()
    parser.add_argument("dsl")
    parser.add_argument("--out", required=True)
    parser.add_argument("--grid", type=float, default=20.0)
    parser.add_argument("--clearance", type=float, default=18.0)
    args = parser.parse_args()
    data = load_dsl(args.dsl)
    adjusted = adjust_schematic(data, grid=args.grid, clearance=args.clearance)
    write_text(args.out, json.dumps(adjusted, indent=2))
    print(f"Wrote {args.out}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
