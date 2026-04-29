# Simulation Tests

Use simulation checks as pass/fail gates when possible.

Operating point:

- Rails are present.
- Bias points are within part limits.
- No obvious saturated amplifier unless intended.

Transient:

- Startup behavior.
- Oscillation frequency and amplitude.
- Settling time.
- Overshoot.
- Current peaks.

AC:

- Gain.
- Cutoff frequency.
- Phase margin for feedback circuits when model supports it.

Monte Carlo/tolerance:

- Use for filters, oscillators, references, and resistor-divider thresholds when tolerances matter.

Always record assumptions about ideal models versus vendor models.
