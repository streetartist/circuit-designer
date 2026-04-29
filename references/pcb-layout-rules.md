# PCB Layout Rules

PCB DSL should include:

- `pcb.board`: size, layers, thickness, stackup when known.
- `pcb.netclasses`: clearance, trace width, via size, differential pair data.
- `pcb.placement_groups`: components that must be close, edge-mounted, thermally isolated, or kept away.
- `pcb.keepouts`: copper, component, antenna, high-voltage, or mechanical keepouts.

Layout sequence:

1. Board outline and mounting holes.
2. Connectors and mechanical constraints.
3. Power stages and decoupling.
4. Clocks and sensitive analog.
5. Major ICs and buses.
6. Planes and return paths.
7. Routing.
8. DRC and visual review.

Autorouting is a draft tool. Do not accept autorouted high-speed, high-current, RF, switching regulator, or safety-critical sections without review.
