# Architecture

Keep the optimization engine separate from the Streamlit presentation layer. The engine accepts instance data and returns structured results; the UI handles controls, visualization, and simulation interactions.

## Components

- `src/data_generator.py`: Generate realistic clustered urban/regional distribution instances, such as one central depot and 20–35 commercial customers. Include real latitude/longitude coordinates, order weights in kg, service durations in minutes, and `[earliest, latest]` delivery windows. Provide a deterministic rush-order injector so simulations can be reproduced.
- `src/vrp_solver.py`: Implement the Google OR-Tools CVRPTW solver and return structured routes, per-truck load utilization (%), total distance (km), operating cost ($), idle/wait time (minutes), and node-by-node arrival schedules. Include a baseline Nearest-Neighbor Greedy Heuristic for direct KPI benchmarking. Enforce the configured solver time limit on every run.
- `app.py`: Build the interactive Streamlit dashboard with map visualization, a route-schedule Gantt chart, Greedy vs. OR-Tools benchmark cards, and a live “Inject Rush Orders” simulation.
