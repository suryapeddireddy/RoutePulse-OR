Read `CLAUDE.md`, `context/vrp-formulation.md`, `context/architecture.md`, `src/data_generator.py`, `src/vrp_solver.py`, and `app.py`.

Rewrite `README.md` so any engineer, professor, recruiter, or end-user immediately understands both **how `RoutePulse-OR` works under the hood** AND **how to use the interactive web application** step by step:

1. **Executive Overview & Real-World Problem**:
   - Concise summary of `RoutePulse-OR` and the commercial logistics problem it solves (multi-drop fleet routing under truck payload limits, customer delivery time windows, and urgent mid-shift rush orders).

2. **How to Use the Web App (Step-by-Step User Guide)**:
   - Write a clear, practical walkthrough matching the exact controls in `app.py`:
     - **Step 1 — Configure Fleet & Distribution Scenario (Left Sidebar)**:
       - Adjust **Commercial Customers** (`15–40`), **Available Trucks** (`3–8`), **Truck Payload Capacity (`kg`)**, and **Network Seed** to generate a custom urban delivery network.
       - Tune **Fixed Dispatch Cost (`$/truck`)**, **Variable Travel Cost (`$/km`)**, and **Solver Search Time (`1–5s`)** to mirror real fleet economics.
     - **Step 2 — Read the Executive KPI Cards (Top Row)**:
       - Explain how to interpret the 4 top metrics (**Total Operating Cost**, **Total Distance Traveled**, **Active Trucks & Payload Utilization %**, and **On-Time Service Rate %**) and their green/red delta badges comparing **Google OR-Tools** directly against the **Nearest-Neighbor Greedy Baseline**.
     - **Step 3 — Explore the 3 Interactive Workspace Tabs**:
       - **Tab 1 (Interactive Fleet Route Map)**: How to zoom/pan the map, distinguish the Central Depot, regular customer clusters, and diamond-shaped rush orders, hover over stops to inspect arrival timestamps and time-window slack, and toggle between **OR-Tools Optimal Routes** vs. **Greedy Heuristic Routes**.
       - **Tab 2 (Vehicle Schedule Gantt & Load Utilization)**: How to read the 8-hour shift Gantt bars (**Driving Transit**, **Customer Unloading Service**, and **Early-Arrival Waiting Slack**) and inspect per-truck capacity utilization in the summary table.
       - **Tab 3 (CVRPTW Math Model & Route Manifest Export)**: How to review the live model equations and click **Download Route Manifest (CSV)** to export the full stop-by-stop dispatch schedule.
     - **Step 4 — Simulate a Live Mid-Shift Disruption ("Inject Rush Orders")**:
       - Toggle **"Inject Mid-Shift Rush Orders"** in the sidebar and increase the rush-order count (`1–4`) to see how tight mid-shift windows impact route geometry, waiting slack, and unserved-order penalties when fleet capacity is pushed to its limit.

3. **How the Engine Works Under the Hood (4-Stage Architecture)**:
   - Concise explanation of `src/data_generator.py` (Haversine + `1.3x` urban circuity matrix), `solve_cvrptw_greedy` (naive nearest-neighbor benchmark), `solve_cvrptw_ortools` (`PATH_CHEAPEST_ARC` + `GUIDED_LOCAL_SEARCH` with capacity and time dimensions), and `app.py` (reactive Streamlit state & Plotly rendering).

4. **CVRPTW Mathematical Formulation (With Plain-English Translations)**:
   - Clean LaTeX formulation (decision variables $x_{ijk}, t_{ik}$, objective function, and the 4 core constraints) with a 1-sentence plain-English explanation below each equation.

5. **Repository Structure & Quickstart Commands**:
   - File tree and copy-paste Windows PowerShell / macOS / Linux setup commands (`python -m venv .venv`, `pip install -r requirements.txt`, `python -m src.vrp_solver`, `streamlit run app.py`).