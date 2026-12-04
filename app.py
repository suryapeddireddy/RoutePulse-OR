"""Interactive Streamlit dashboard for RoutePulse-OR."""

from __future__ import annotations

import copy
from datetime import datetime, timedelta
from typing import Dict, List

import pandas as pd
import plotly.graph_objects as go
import streamlit as st

from src.data_generator import generate_distribution_instance, inject_rush_orders
from src.vrp_solver import solve_cvrptw_greedy, solve_cvrptw_ortools


TRUCK_COLORS = [
    "#0F62FE", "#F1C21B", "#DA1E28", "#8A3FFC",
    "#198038", "#EE538B", "#007D79", "#FF832B",
]
SHIFT_DATE = datetime(2026, 1, 1, 8, 0)


st.set_page_config(
    page_title="RoutePulse-OR",
    page_icon="🚚",
    layout="wide",
)


st.markdown(
    """
    <style>
    :root {
        --routepulse-blue: #0F62FE;
        --routepulse-blue-dark: #0B4DBB;
        --routepulse-ink: #161616;
        --routepulse-muted: #525252;
        --routepulse-border: #E0E5EC;
        --routepulse-surface: #F4F7FB;
    }

    .block-container {
        max-width: 1500px;
        padding-top: 1.25rem;
        padding-bottom: 3rem;
    }

    [data-testid="stAppViewContainer"] {
        background: linear-gradient(180deg, #F7F9FC 0%, #FFFFFF 260px);
    }

    [data-testid="stSidebar"] {
        background: #FFFFFF;
        border-right: 1px solid var(--routepulse-border);
    }

    [data-testid="stSidebar"] > div:first-child {
        padding-top: 1.25rem;
    }

    [data-testid="stSidebar"] [data-testid="stMarkdownContainer"] h2,
    [data-testid="stSidebar"] [data-testid="stMarkdownContainer"] h3 {
        color: var(--routepulse-ink);
    }

    [data-testid="stMetric"] {
        background: #FFFFFF;
        border: 1px solid var(--routepulse-border);
        border-radius: 14px;
        padding: 18px 18px 16px;
        box-shadow: 0 4px 16px rgba(22, 22, 22, 0.05);
        min-height: 132px;
    }

    [data-testid="stMetricLabel"] {
        color: var(--routepulse-muted);
        font-size: 0.82rem;
        font-weight: 700;
        letter-spacing: 0.02em;
        line-height: 1.25;
        text-transform: uppercase;
    }

    [data-testid="stMetricValue"] {
        color: var(--routepulse-ink);
        font-size: 1.75rem;
        font-weight: 750;
    }

    [data-testid="stMetricDelta"] {
        font-weight: 650;
    }

    .stTabs [data-baseweb="tab-list"] {
        gap: 8px;
        border-bottom: 1px solid var(--routepulse-border);
    }

    .stTabs [data-baseweb="tab"] {
        border-radius: 8px 8px 0 0;
        padding: 10px 16px;
        color: var(--routepulse-muted);
        font-weight: 700;
    }

    .stTabs [aria-selected="true"] {
        color: var(--routepulse-blue-dark);
        border-bottom-color: var(--routepulse-blue);
    }

    .stDataFrame {
        border: 1px solid var(--routepulse-border);
        border-radius: 12px;
        overflow: hidden;
    }

    .brand-header {
        display: flex;
        align-items: center;
        justify-content: space-between;
        gap: 24px;
        margin: 0 0 18px;
        padding: 20px 22px;
        border: 1px solid #D7E2F5;
        border-radius: 16px;
        background:
            radial-gradient(circle at 92% 12%, rgba(15, 98, 254, 0.12), transparent 28%),
            linear-gradient(135deg, #FFFFFF 0%, #F2F6FF 100%);
        box-shadow: 0 8px 24px rgba(15, 98, 254, 0.06);
    }

    .brand-kicker {
        color: var(--routepulse-blue-dark);
        font-size: 0.72rem;
        font-weight: 800;
        letter-spacing: 0.12em;
        margin-bottom: 5px;
        text-transform: uppercase;
    }

    .brand-title {
        color: var(--routepulse-ink);
        font-size: clamp(1.55rem, 2.5vw, 2.25rem);
        font-weight: 800;
        line-height: 1.12;
        margin: 0;
    }

    .brand-subtitle {
        color: var(--routepulse-muted);
        font-size: 0.92rem;
        margin: 8px 0 0;
        max-width: 780px;
    }

    .brand-status {
        flex: 0 0 auto;
        border: 1px solid #C4D7FF;
        border-radius: 999px;
        background: #FFFFFF;
        color: var(--routepulse-blue-dark);
        font-size: 0.78rem;
        font-weight: 800;
        padding: 8px 12px;
        white-space: nowrap;
    }

    .brand-status::before {
        content: "";
        display: inline-block;
        width: 8px;
        height: 8px;
        margin-right: 7px;
        border-radius: 50%;
        background: #198038;
        box-shadow: 0 0 0 3px #DEF2E6;
    }

    @media (max-width: 900px) {
        .block-container {
            padding-left: 1rem;
            padding-right: 1rem;
        }

        .brand-header {
            align-items: flex-start;
            flex-direction: column;
            padding: 17px;
        }

        [data-testid="stMetric"] {
            min-height: 118px;
            padding: 14px;
        }

        [data-testid="stMetricValue"] {
            font-size: 1.45rem;
        }
    }
    </style>
    """,
    unsafe_allow_html=True,
)


@st.cache_data(show_spinner=False)
def build_instance(
    n_customers: int,
    n_vehicles: int,
    capacity: int,
    seed: int,
    rush_enabled: bool,
    n_rush: int,
) -> Dict:
    instance = generate_distribution_instance(
        n_customers=n_customers,
        n_vehicles=n_vehicles,
        vehicle_capacity_kg=capacity,
        seed=seed,
    )
    if rush_enabled:
        instance = inject_rush_orders(instance, n_rush=n_rush, seed=seed + 57)
    return instance


@st.cache_data(show_spinner=False)
def solve_instance(
    instance: Dict,
    time_limit_seconds: int,
    fixed_vehicle_cost: float,
    cost_per_km: float,
) -> Dict:
    ortools_result = solve_cvrptw_ortools(
        copy.deepcopy(instance),
        time_limit_seconds=time_limit_seconds,
        fixed_vehicle_cost=fixed_vehicle_cost,
        cost_per_km=cost_per_km,
    )
    greedy_result = solve_cvrptw_greedy(
        copy.deepcopy(instance),
        fixed_vehicle_cost=fixed_vehicle_cost,
        cost_per_km=cost_per_km,
    )
    return {"ortools": ortools_result, "greedy": greedy_result}


def minutes_to_clock(minutes: int) -> str:
    return (SHIFT_DATE + timedelta(minutes=int(minutes))).strftime("%H:%M")


def build_manifest(instance: Dict, result: Dict) -> pd.DataFrame:
    rows = []
    node_lookup = {node["node_id"]: node for node in instance["nodes"]}
    for route in result["routes"]:
        for sequence, stop in enumerate(route["stops"], start=1):
            node = node_lookup[stop["node_id"]]
            rows.append({
                "Truck ID": f"Truck {route['vehicle_id'] + 1}",
                "Sequence": sequence,
                "Node ID": stop["node_id"],
                "Stop Label": stop["label"],
                "Latitude": stop["lat"],
                "Longitude": stop["lon"],
                "Arrival Time": minutes_to_clock(stop["arrival_min"]),
                "Arrival (min)": stop["arrival_min"],
                "Window Start": node["window_start"],
                "Window End": node["window_end"],
                "Order Weight (kg)": stop["demand_kg"],
                "Wait Time (min)": stop["wait_min"],
                "Rush Order": "Yes" if node.get("priority") == "high" else "No",
            })
    return pd.DataFrame(rows)


def build_map(instance: Dict, result: Dict, label: str) -> go.Figure:
    fig = go.Figure()
    depot = instance["nodes"][0]

    fig.add_trace(go.Scattermap(
        lat=[depot["lat"]],
        lon=[depot["lon"]],
        mode="markers",
        marker={"size": 17, "symbol": "square", "color": "#161616"},
        name="Central Depot",
        hovertemplate="<b>Central Depot</b><br>08:00 – 16:00<extra></extra>",
    ))

    node_lookup = {node["node_id"]: node for node in instance["nodes"]}
    route_sequences = {}
    assigned_node_ids = set()

    for route in result["routes"]:
        vehicle_id = route["vehicle_id"]
        color = TRUCK_COLORS[vehicle_id % len(TRUCK_COLORS)]
        sequence = [0] + [stop["node_id"] for stop in route["stops"]] + [0]
        route_sequences[vehicle_id] = sequence

        lats = [node_lookup[node_id]["lat"] for node_id in sequence]
        lons = [node_lookup[node_id]["lon"] for node_id in sequence]
        fig.add_trace(go.Scattermap(
            lat=lats,
            lon=lons,
            mode="lines",
            line={"width": 3, "color": color},
            name=f"Truck {vehicle_id + 1}",
            hoverinfo="skip",
        ))

        for stop in route["stops"]:
            assigned_node_ids.add(stop["node_id"])
            node = node_lookup[stop["node_id"]]
            is_rush = node.get("priority") == "high"
            fig.add_trace(go.Scattermap(
                lat=[stop["lat"]],
                lon=[stop["lon"]],
                mode="markers",
                marker={
                    "size": 13 if is_rush else 9,
                    "symbol": "diamond" if is_rush else "circle",
                    "color": "#DA1E28" if is_rush else color,
                },
                name="Rush Order" if is_rush else f"Truck {vehicle_id + 1}",
                hovertemplate=(
                    "<b>%{text}</b><br>"
                    f"Truck: {vehicle_id + 1}<br>"
                    f"Arrival Time: {minutes_to_clock(stop['arrival_min'])}<br>"
                    f"Time Window: {minutes_to_clock(stop['window_start'])} – "
                    f"{minutes_to_clock(stop['window_end'])}<br>"
                    f"Order Weight: {stop['demand_kg']} kg<br>"
                    f"Wait Time: {stop['wait_min']} min"
                    "<extra></extra>"
                ),
                text=[stop["label"]],
            ))

    dropped = set(result["kpis"]["dropped_nodes"])
    if dropped:
        dropped_nodes = [node_lookup[node_id] for node_id in dropped]
        fig.add_trace(go.Scattermap(
            lat=[node["lat"] for node in dropped_nodes],
            lon=[node["lon"] for node in dropped_nodes],
            mode="markers",
            marker={"size": 11, "symbol": "x", "color": "#161616"},
            name="Unserved",
            text=[node["label"] for node in dropped_nodes],
            hovertemplate="<b>%{text}</b><br>Unserved / capacity exceeded<extra></extra>",
        ))

    center_lat = instance["center_lat"]
    center_lon = instance["center_lon"]
    fig.update_layout(
        title=f"{label} Route Network",
        map={
            "style": "open-street-map",
            "center": {"lat": center_lat, "lon": center_lon},
            "zoom": 9,
        },
        margin={"l": 0, "r": 0, "t": 45, "b": 0},
        height=620,
        legend={"orientation": "h", "y": -0.05},
    )
    return fig


def build_gantt(instance: Dict, result: Dict) -> go.Figure:
    fig = go.Figure()
    category_colors = {
        "Driving Transit": "#0F62FE",
        "Customer Unloading Service": "#198038",
        "Early-Arrival Waiting Slack": "#F1C21B",
    }

    for route in result["routes"]:
        vehicle_id = route["vehicle_id"]
        truck_name = f"Truck {vehicle_id + 1}"
        current_node = 0
        current_time = 0

        for stop in route["stops"]:
            node_id = stop["node_id"]
            travel = instance["time_matrix_min"][current_node][node_id]
            raw_arrival = current_time + travel
            arrival = max(raw_arrival, stop["window_start"])
            wait = max(0, arrival - raw_arrival)

            if travel > 0:
                fig.add_trace(go.Bar(
                    x=[travel * 60 * 1000],
                    y=[truck_name],
                    base=SHIFT_DATE + timedelta(minutes=current_time),
                    orientation="h",
                    marker={"color": category_colors["Driving Transit"]},
                    name="Driving Transit",
                    showlegend=(vehicle_id == result["routes"][0]["vehicle_id"]),
                    customdata=[f"{travel} min"],
                    hovertemplate=f"{truck_name}<br>Driving: %{{customdata}}<extra></extra>",
                ))

            if wait > 0:
                fig.add_trace(go.Bar(
                    x=[wait * 60 * 1000],
                    y=[truck_name],
                    base=SHIFT_DATE + timedelta(minutes=raw_arrival),
                    orientation="h",
                    marker={"color": category_colors["Early-Arrival Waiting Slack"]},
                    name="Early-Arrival Waiting Slack",
                    showlegend=(vehicle_id == result["routes"][0]["vehicle_id"]),
                    customdata=[f"{wait} min"],
                    hovertemplate=f"{truck_name}<br>Waiting: %{{customdata}}<extra></extra>",
                ))

            service = stop["departure_min"] - stop["arrival_min"]
            if service > 0:
                fig.add_trace(go.Bar(
                    x=[service * 60 * 1000],
                    y=[truck_name],
                    base=SHIFT_DATE + timedelta(minutes=stop["arrival_min"]),
                    orientation="h",
                    marker={"color": category_colors["Customer Unloading Service"]},
                    name="Customer Unloading Service",
                    showlegend=(vehicle_id == result["routes"][0]["vehicle_id"]),
                    customdata=[stop["label"]],
                    hovertemplate=f"{truck_name}<br>%{{customdata}}<br>{service} min service<extra></extra>",
                ))

            current_time = stop["departure_min"]
            current_node = node_id

        return_travel = instance["time_matrix_min"][current_node][0]
        if return_travel > 0:
            fig.add_trace(go.Bar(
                x=[return_travel * 60 * 1000],
                y=[truck_name],
                base=SHIFT_DATE + timedelta(minutes=current_time),
                orientation="h",
                marker={"color": category_colors["Driving Transit"]},
                name="Driving Transit",
                showlegend=False,
                customdata=[f"{return_travel} min"],
                hovertemplate=f"{truck_name}<br>Return drive: %{{customdata}}<extra></extra>",
            ))

    fig.update_layout(
        barmode="overlay",
        height=420,
        xaxis={
            "type": "date",
            "range": [SHIFT_DATE, SHIFT_DATE + timedelta(minutes=480)],
            "tickformat": "%H:%M",
            "title": "Shift Time",
        },
        yaxis={"title": "Commercial Fleet", "categoryorder": "array",
               "categoryarray": [f"Truck {r['vehicle_id'] + 1}" for r in reversed(result["routes"])]},
        margin={"l": 20, "r": 20, "t": 20, "b": 30},
        legend={"orientation": "h", "y": 1.12},
    )
    return fig


def build_vehicle_table(result: Dict) -> pd.DataFrame:
    rows = []
    for route in result["routes"]:
        rows.append({
            "Truck ID": f"Truck {route['vehicle_id'] + 1}",
            "Stops": len(route["stops"]),
            "Load (kg) / Capacity": f"{route['total_load_kg']} kg",
            "Utilization (%)": round(route["utilization_pct"], 2),
            "Distance (km)": round(route["total_distance_km"], 3),
            "Total Shift (min)": route["route_duration_min"],
        })
    return pd.DataFrame(rows)


st.markdown(
    """
    <div class="brand-header">
      <div>
        <div class="brand-kicker">Operations Intelligence</div>
        <h1 class="brand-title">RoutePulse-OR</h1>
        <p class="brand-subtitle">
          Capacitated fleet routing and dynamic dispatch optimizer
          for CVRPTW planning and rush-order simulation.
        </p>
      </div>
      <div class="brand-status">OR-Tools Optimizer Ready</div>
    </div>
    """,
    unsafe_allow_html=True,
)

with st.sidebar:
    st.header("Fleet & Scenario Controls")
    st.subheader("Network Parameters")
    n_customers = st.number_input("Number of Commercial Customers", 15, 40, 25, 1)
    n_vehicles = st.number_input("Available Fleet Size (Trucks)", 3, 8, 5, 1)
    capacity = st.number_input("Truck Payload Capacity (kg)", 600, 1500, 1000, 50)
    seed = st.number_input("Random Network Seed", 1, 100, 42, 1)

    st.subheader("Cost & Solver Settings")
    fixed_cost = st.number_input("Fixed Dispatch Cost per Truck ($)", 80.0, 250.0, 120.0, 5.0)
    cost_per_km = st.number_input("Variable Travel Cost ($/km)", 1.0, 3.5, 1.8, 0.1)
    time_limit = st.number_input("OR-Tools Search Time Limit (s)", 1, 5, 2, 1)

    st.subheader("Dynamic Mid-Shift Disruption")
    rush_enabled = st.checkbox("Inject Mid-Shift Rush Orders", value=False)
    n_rush = st.slider(
        "Number of Urgent Rush Orders",
        1, 4, 2,
        disabled=not rush_enabled,
    )

instance = build_instance(
    int(n_customers),
    int(n_vehicles),
    int(capacity),
    int(seed),
    rush_enabled,
    int(n_rush) if rush_enabled else 0,
)

try:
    with st.spinner("Optimizing fleet routes..."):
        solutions = solve_instance(
            instance,
            int(time_limit),
            float(fixed_cost),
            float(cost_per_km),
        )
except Exception as exc:
    st.error(f"Routing optimization failed: {exc}")
    st.stop()

ortools_result = solutions["ortools"]
greedy_result = solutions["greedy"]
ortools_kpis = ortools_result["kpis"]
greedy_kpis = greedy_result["kpis"]

cost_savings = greedy_kpis["total_cost_usd"] - ortools_kpis["total_cost_usd"]
cost_savings_pct = (
    cost_savings / greedy_kpis["total_cost_usd"] * 100.0
    if greedy_kpis["total_cost_usd"] else 0.0
)
distance_savings = greedy_kpis["total_distance_km"] - ortools_kpis["total_distance_km"]
dropped_rush = sum(
    1 for node_id in ortools_kpis["dropped_nodes"]
    if instance["nodes"][node_id].get("priority") == "high"
)

kpi1, kpi2, kpi3, kpi4 = st.columns(4)
with kpi1:
    st.metric(
        "Total Fleet Operating Cost ($)",
        f"${ortools_kpis['total_cost_usd']:,.2f}",
        f"${cost_savings:+,.2f} / {cost_savings_pct:+.1f}% vs. Greedy",
    )
with kpi2:
    st.metric(
        "Total Distance Traveled (km)",
        f"{ortools_kpis['total_distance_km']:,.3f} km",
        f"{distance_savings:+,.3f} km vs. Greedy",
    )
with kpi3:
    st.metric(
        "Active Trucks & Avg Payload Utilization (%)",
        f"{ortools_kpis['vehicles_used']} / {n_vehicles} Trucks",
        f"{ortools_kpis['avg_utilization_pct']:.1f}% Load",
    )
with kpi4:
    rush_note = (
        f"{dropped_rush} rush order dropped"
        if dropped_rush else "No rush orders dropped"
    )
    st.metric(
        "On-Time Service Rate (%)",
        f"{ortools_kpis['on_time_rate_pct']:.1f}%",
        rush_note,
    )

tab_map, tab_gantt, tab_model = st.tabs([
    "Interactive Fleet Route Map",
    "Vehicle Schedule Gantt & Load Utilization",
    "CVRPTW Mathematical Model & Interview Brief",
])

with tab_map:
    comparison = st.radio(
        "Route comparison",
        ["OR-Tools Optimal Routes", "Greedy Heuristic Routes", "Side-by-Side"],
        horizontal=True,
    )
    if comparison == "Side-by-Side":
        left, right = st.columns(2)
        with left:
            st.plotly_chart(
                build_map(instance, ortools_result, "OR-Tools Optimal"),
                use_container_width=True,
                key="map_ortools",
            )
        with right:
            st.plotly_chart(
                build_map(instance, greedy_result, "Greedy Heuristic"),
                use_container_width=True,
                key="map_greedy",
            )
    elif comparison == "Greedy Heuristic Routes":
        st.plotly_chart(
            build_map(instance, greedy_result, "Greedy Heuristic"),
            use_container_width=True,
            key="map_greedy_single",
        )
    else:
        st.plotly_chart(
            build_map(instance, ortools_result, "OR-Tools Optimal"),
            use_container_width=True,
            key="map_ortools_single",
        )

with tab_gantt:
    gantt_option = st.radio(
        "Schedule view",
        ["OR-Tools Schedule", "Greedy Schedule"],
        horizontal=True,
        key="gantt_option",
    )
    gantt_result = ortools_result if gantt_option == "OR-Tools Schedule" else greedy_result
    st.plotly_chart(build_gantt(instance, gantt_result), use_container_width=True)

    st.subheader("Per-Vehicle Summary")
    st.dataframe(
        build_vehicle_table(gantt_result),
        use_container_width=True,
        hide_index=True,
    )

with tab_model:
    left, right = st.columns([1.3, 0.7])
    with left:
        st.subheader("CVRPTW Mathematical Formulation")
        st.markdown("**Decision Variables**")
        st.latex(r"x_{ijk} \in \{0,1\}")
        st.latex(r"t_{ik} \geq 0")
        st.latex(r"u_k \in \{0,1\}")
        st.latex(r"\ell_i \geq 0")
        st.markdown(
            r"$x_{ijk}=1$ when vehicle $k$ travels from node $i$ to node $j$; "
            r"$t_{ik}$ is arrival time (minutes); $u_k$ indicates fleet use; "
            r"$\ell_i$ is late time (minutes)."
        )

        st.markdown("**Objective Function**")
        st.latex(
            r"\min \sum_{k\in K} F u_k "
            r"+ \sum_{k\in K}\sum_{(i,j)} c_{ij}x_{ijk}"
        )

        st.markdown("**Capacity Constraint**")
        st.latex(r"\sum_{i\in N} q_i v_{ik} \leq Q \quad \forall k\in K")

        st.markdown("**Time-Window Constraints**")
        st.latex(r"a_i \leq t_{ik} \leq b_i")
        st.latex(
            r"t_{ik}+s_i+\tau_{ij}\leq t_{jk}+M(1-x_{ijk})"
        )

        st.markdown("**Other Constraints**")
        st.latex(
            r"\sum_{k\in K}\sum_{j\in V,j\neq i}x_{ijk}=1 "
            r"\quad \forall i\in N"
        )
        st.latex(
            r"\sum_{j\in V,j\neq i}x_{ijk}"
            r"=\sum_{j\in V,j\neq i}x_{jik}"
        )

    with right:
        st.subheader("Solver Interview Brief")
        st.markdown(
            """
            **Construction heuristic**  
            `PATH_CHEAPEST_ARC` builds an initial feasible route set by repeatedly
            adding the lowest-cost arc.

            **Local improvement**  
            `GUIDED_LOCAL_SEARCH` penalizes frequently reused arcs, helping the
            search escape local minima while enforcing a strict time limit.

            **Dispatch comparison**  
            The nearest-neighbor greedy baseline selects the closest feasible
            customer for each truck, then applies capacity and time-window checks.

            **Operational use**  
            Compare active trucks, load utilization, dropped orders, distance,
            and cost before committing a dispatch plan.
            """
        )

    manifest = build_manifest(instance, ortools_result)
    if manifest.empty:
        manifest = pd.DataFrame(columns=[
            "Truck ID", "Sequence", "Node ID", "Stop Label", "Arrival Time",
            "Order Weight (kg)", "Rush Order",
        ])
    st.download_button(
        "Download Route Manifest (CSV)",
        data=manifest.to_csv(index=False).encode("utf-8"),
        file_name="routepulse_or_manifest.csv",
        mime="text/csv",
    )
