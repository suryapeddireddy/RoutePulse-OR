# RoutePulse-OR

RoutePulse-OR is an interactive fleet-routing and dynamic-dispatch optimizer for Industrial Engineering and Operations Research, built with `ortools`, `numpy`, `pandas`, `plotly`, and `streamlit`.

## Core rules

- Read `context/vrp-formulation.md` and `context/architecture.md` before writing solver or UI code.
- Keep all physical quantities in explicit, consistent units: `km`, `minutes`, `kg`, `$`, and `%`.
- Give every solver run a strict `time_limit_seconds` limit, defaulting to `3s`, to keep the Streamlit UI responsive.
- Update `context/progress-tracker.md` after completing each milestone.
