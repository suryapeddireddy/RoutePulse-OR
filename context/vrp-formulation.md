# CVRPTW Mathematical Model

## Problem definition

Let \(V = \{0\} \cup N\), where \(0\) is the central depot and \(N = \{1,\ldots,n\}\) is the set of customers. A homogeneous fleet \(K = \{1,\ldots,m\}\) has vehicle capacity \(Q\) kg. Customer \(i\) has demand \(q_i\) kg, service duration \(s_i\) minutes, and delivery window \([a_i,b_i]\) in minutes. For each arc \((i,j)\), \(c_{ij}\) is its operating cost in dollars and \(\tau_{ij}\) is travel time in minutes.

## Decision variables

- \(x_{ijk} \in \{0,1\}\): 1 if vehicle \(k\) travels directly from node \(i\) to node \(j\); otherwise 0.
- \(t_{ik} \ge 0\): arrival time in minutes of vehicle \(k\) at node \(i\).
- \(u_k \in \{0,1\}\): 1 if vehicle \(k\) is used; otherwise 0.
- \(\ell_i \ge 0\): lateness in minutes at customer \(i\), used only when delivery windows are soft.
- \(v_{ik}=\sum_{j \in V,\ j\ne i}x_{jik}\): 1 if vehicle \(k\) visits customer \(i\); otherwise 0.

## Objective

Minimize total fleet operating cost:

\[
\sum_{k \in K} F\,u_k
+ \sum_{k \in K}\sum_{(i,j)} c_{ij}x_{ijk}
+ \sum_{i \in N} p_i\ell_i
\]

Here \(F\) is the fixed cost in dollars per used vehicle, and \(p_i\) is the late penalty in dollars per minute. For hard windows, set \(\ell_i=0\) and omit the late-penalty term.

## Core constraints

1. **Every customer is visited exactly once**

\[
\sum_{k \in K}\sum_{j \in V,\ j\ne i}x_{jik}=1
\qquad \forall i\in N.
\]

2. **Flow conservation and depot use**

\[
\sum_{j \in V,\ j\ne i}x_{ijk}
=\sum_{j \in V,\ j\ne i}x_{jik}
\qquad \forall i\in N,\ k\in K.
\]

Each active vehicle leaves and returns to the depot exactly once:

\[
\sum_{j\in N}x_{0jk}=u_k,\qquad
\sum_{i\in N}x_{i0k}=u_k
\qquad \forall k\in K.
\]

3. **Vehicle payload capacity**

\[
\sum_{i\in N}q_i\sum_{j\in V,\ j\ne i}x_{ijk}\le Q
\qquad \forall k\in K.
\]

4. **Time windows and travel-time propagation**

For hard windows, arrivals at served customers satisfy:

\[
a_i \le t_{ik} \le b_i
\qquad \forall i\in N,\ k\in K \text{ serving }i.
\]

For each used arc, service and travel time propagate arrival times:

\[
t_{ik}+s_i+\tau_{ij}\le t_{jk}+M(1-x_{ijk})
\qquad \forall (i,j),\ k\in K.
\]

For soft windows, gate the upper bound and lateness to the assigned vehicle:

\[
t_{ik}\le b_i+\ell_i+M(1-v_{ik}),\qquad
\ell_i\ge t_{ik}-b_i-M(1-v_{ik})
\qquad \forall i\in N,\ k\in K.
\]

This activates the late-penalty term only for a vehicle serving customer \(i\). \(M\) is a sufficiently large time bound. Depot timing and any return deadline are defined by the instance.

## Solution strategy

Use Google OR-Tools Routing with `PATH_CHEAPEST_ARC` to construct an initial solution and `GUIDED_LOCAL_SEARCH` to improve it. Configure a strict `time_limit_seconds` on every solver run.
