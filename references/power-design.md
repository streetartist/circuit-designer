# Power Design

Power-tree workflow:

1. List all rails, voltage tolerance, current budget, startup order, noise limits, and always-on requirements.
2. Choose regulators with input range, thermal margin, enable sequencing, and fault behavior.
3. Add input protection, reverse polarity protection, TVS, fusing, inrush control, and bulk capacitance when needed.
4. Place decoupling by IC power pin group, not as a generic BOM afterthought.
5. Define PCB netclasses for high-current paths and switching nodes.

Switching regulators:

- Require datasheet layout guidance.
- Keep hot loop compact.
- Keep feedback away from switching node.
- Use manufacturer recommended inductor/capacitor values unless recalculated.
- Require DRC plus visual layout review.
