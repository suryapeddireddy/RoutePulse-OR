# RoutePulse-OR: IEOR Interview & Admissions Guide

## 3 Quantified Resume / CV Bullets

1. Built a Google OR-Tools CVRPTW decision-support application for 25 customers and 5 trucks, reducing route distance by **32.42%** and operating cost by **$262.11** versus a nearest-neighbor greedy baseline.
2. Added deterministic mid-shift rush-order simulation and 5-truck re-optimization, raising fleet payload utilization to **94.38%** while achieving **100% on-time service** and **$49.58** in cost savings.
3. Deployed an interactive Python/Streamlit fleet-analytics dashboard with OR-Tools route search bounded by a **3-second solve limit**, map/Gantt visualization, and exact capacity, time-window, and cost validation.

## Concise Statement of Purpose Paragraph

My work on RoutePulse-OR strengthened my interest in applying combinatorial optimization and metaheuristic local search to operationally resilient supply chains. Designing a capacitated vehicle-routing problem with time windows taught me how to convert real fleet constraints into decision variables and propagation rules, while Google OR-Tools enabled fast route construction and improvement under strict real-time limits. Extending the model to mid-shift rush orders emphasized that robust logistics decisions must absorb disruption without sacrificing on-time service. I am pursuing graduate study in Industrial Engineering and Operations Research to build scalable optimization systems that unite mathematical rigor, reproducible experimentation, and actionable operational decision support.

## Plain-English Mathematical Defense Cheat Sheet

### What CVRPTW means

CVRPTW chooses which truck serves each customer and in what order. The route must start and end at the depot, stay within truck payload capacity, arrive during each customer's allowed time window, and satisfy the depot shift horizon.

### Customer-visit constraint

The equation

\[
\sum_{k \in K}\sum_{j \in V,\ j\ne i}x_{ijk}=1
\]

means “every real customer must be assigned exactly once.” It prevents an order from being delivered twice and prevents a feasible route from silently skipping the order.

### Flow-conservation constraint

Flow conservation means that a truck which enters a customer must leave that customer. Mathematically,

\[
\sum_{j}x_{ijk}=\sum_{j}x_{jik}.
\]

This creates continuous routes rather than disconnected arcs. Each used truck also starts from and returns to the depot exactly once.

### Vehicle payload-capacity constraint

\[
\sum_{i\in N}q_i\sum_{j}x_{ijk}\le Q
\]

means the total weight on truck \(k\), in kg, cannot exceed that truck's payload limit \(Q\) kg.

### Time-window constraint

The window

\[
a_i\le t_{ik}\le b_i
\]

means truck \(k\) may arrive at customer \(i\) no earlier than \(a_i\) and no later than \(b_i\), in minutes.

### Big-M time propagation

For the equation

\[
t_{ik}+s_i+\tau_{ij}\le t_{jk}+M(1-x_{ijk}),
\]

plain English is: “If truck \(k\) actually travels from \(i\) to \(j\), arrival at \(j\) must be at or after departure from \(i\), including service time and travel time.” If the arc is not used, \(x_{ijk}=0\), the \(M(1-x)\) term makes the inequality inactive. \(M\) must be large enough to disable the constraint for unused arcs without weakening used-arc propagation.

In the implementation, OR-Tools dimensions enforce cumulative arrival time, travel/service propagation, the 480-minute depot horizon, and each node's delivery range.

### Objective

The model minimizes fixed cost for each active truck plus distance-dependent operating cost and, in soft-window variants, late delivery penalty. In this project, the benchmark objective also compares route distance, operating cost, utilization, dropped orders, and on-time rate.

### `PATH_CHEAPEST_ARC`

This is the construction heuristic: it builds a first feasible route set by repeatedly inserting low-cost arcs. It provides a starting solution quickly but is not, by itself, guaranteed to find the global optimum.

### `GUIDED_LOCAL_SEARCH`

This metaheuristic improves solutions by exploring route changes such as insertions, swaps, and relocations. It adds penalties to solution features used repeatedly, making the search move toward less-explored alternatives and escape local minima. The project applies this strategy within a strict time limit.

### Why exact MILP may scale exponentially

An exact mixed-integer model introduces binary arc and fleet-use decisions and may enumerate combinations or branch-and-bound nodes. In route problems, possible customer orders grow factorially: the number of permutations of \(n\) customers is \(n!\), and vehicle assignments, arcs, and subroutes add more combinatorial choices. Thus exact search can require exponential-like growth in the worst case and become impractical as \(n\) grows.

The notation \(O(n!)\) here is a useful plain-English worst-case perspective for enumerating customer permutations, not a claim that every OR-Tools implementation has a literal \(n!\) runtime. Number of nodes, vehicles, constraints, and instance structure all affect actual search complexity.

### Why Guided Local Search is usable at near-real-time speed

Guided Local Search does not prove global optimality, but it explores and improves many feasible route neighborhoods within a bounded search window. RoutePulse-OR uses a default 3-second solver limit, with headless benchmark runs completing in approximately **3.0 seconds**. This is fast enough for an interactive dispatch prototype, while exactness may require waiting for a globally proven MILP solution.
