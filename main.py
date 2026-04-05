from pulp import LpProblem, LpMinimize, LpVariable, lpSum, LpStatus, value, PULP_CBC_CMD
import matplotlib.pyplot as plt
from collections import defaultdict
from pathlib import Path


def build_and_solve_model():
    # Sets
    hubs = ["CVG", "AFW"]
    focus_cities = ["Leipzig", "Hyderabad", "SanBernardino"]
    centers = ["Paris", "Delhi", "NewYork", "LosAngeles"]

    # Capacities from the scenario
    hub_capacity = {
        "CVG": 95650,
        "AFW": 44350
    }

    focus_capacity = {
        "Leipzig": 85000,
        "Hyderabad": 19000,
        "SanBernardino": 36000
    }

    # Reduced set of real center demands from the scenario
    demand = {
        "Paris": 6500,
        "Delhi": 19000,
        "NewYork": 11200,
        "LosAngeles": 7200
    }

    # Allowed routes and costs based on the scenario tables
    cost_x = {
        ("CVG", "Leipzig"): 1.5,
        ("CVG", "SanBernardino"): 0.5,
        ("AFW", "SanBernardino"): 0.5
    }

    cost_y = {
        ("CVG", "Paris"): 1.6,
        ("CVG", "NewYork"): 0.5,
        ("CVG", "LosAngeles"): 0.5,
        ("AFW", "NewYork"): 0.5,
        ("AFW", "LosAngeles"): 0.5
    }

    cost_z = {
        ("Leipzig", "Paris"): 0.5,
        ("Leipzig", "Delhi"): 1.5,
        ("Leipzig", "NewYork"): 1.6,
        ("Hyderabad", "Delhi"): 0.5,
        ("SanBernardino", "NewYork"): 0.7
    }

    # Model
    model = LpProblem("Amazon_Air_Optimization", LpMinimize)

    # Decision variables
    x = LpVariable.dicts("x", cost_x.keys(), lowBound=0)
    y = LpVariable.dicts("y", cost_y.keys(), lowBound=0)
    z = LpVariable.dicts("z", cost_z.keys(), lowBound=0)

    # Objective function
    model += (
        lpSum(cost_x[route] * x[route] for route in cost_x) +
        lpSum(cost_y[route] * y[route] for route in cost_y) +
        lpSum(cost_z[route] * z[route] for route in cost_z)
    ), "Total_Transportation_Cost"

    # Hub capacity constraints
    for hub in hubs:
        model += (
            lpSum(x[(i, j)] for (i, j) in cost_x if i == hub) +
            lpSum(y[(i, k)] for (i, k) in cost_y if i == hub)
            <= hub_capacity[hub],
            f"HubCapacity_{hub}"
        )

    # Focus city capacity constraints
    for fc in focus_cities:
        inbound = lpSum(x[(i, j)] for (i, j) in cost_x if j == fc)
        model += (inbound <= focus_capacity[fc], f"FocusCapacity_{fc}")

    # Flow conservation constraints
    for fc in focus_cities:
        inbound = lpSum(x[(i, j)] for (i, j) in cost_x if j == fc)
        outbound = lpSum(z[(j, k)] for (j, k) in cost_z if j == fc)
        model += (outbound == inbound, f"FlowConservation_{fc}")

    # Demand satisfaction constraints
    for center in centers:
        direct = lpSum(y[(i, k)] for (i, k) in cost_y if k == center)
        via_focus = lpSum(z[(j, k)] for (j, k) in cost_z if k == center)
        model += (direct + via_focus == demand[center], f"Demand_{center}")

    # Solve
    model.solve(PULP_CBC_CMD(msg=False))

    return {
        "model": model,
        "hubs": hubs,
        "focus_cities": focus_cities,
        "centers": centers,
        "hub_capacity": hub_capacity,
        "focus_capacity": focus_capacity,
        "demand": demand,
        "cost_x": cost_x,
        "cost_y": cost_y,
        "cost_z": cost_z,
        "x": x,
        "y": y,
        "z": z
    }


def extract_positive_flows(results):
    flows = []

    for route, var in results["x"].items():
        amount = var.varValue or 0
        if amount > 0:
            flows.append({
                "route_type": "Hub to Focus",
                "origin": route[0],
                "destination": route[1],
                "amount": amount,
                "unit_cost": results["cost_x"][route],
                "route_cost": amount * results["cost_x"][route]
            })

    for route, var in results["y"].items():
        amount = var.varValue or 0
        if amount > 0:
            flows.append({
                "route_type": "Hub to Center",
                "origin": route[0],
                "destination": route[1],
                "amount": amount,
                "unit_cost": results["cost_y"][route],
                "route_cost": amount * results["cost_y"][route]
            })

    for route, var in results["z"].items():
        amount = var.varValue or 0
        if amount > 0:
            flows.append({
                "route_type": "Focus to Center",
                "origin": route[0],
                "destination": route[1],
                "amount": amount,
                "unit_cost": results["cost_z"][route],
                "route_cost": amount * results["cost_z"][route]
            })

    return flows


def print_results(results, flows):
    model = results["model"]

    print("=" * 70)
    print("AMAZON AIR OPTIMIZATION RESULTS")
    print("=" * 70)
    print(f"Solver Status: {LpStatus[model.status]}")
    print(f"Objective Value (Total Cost): {value(model.objective):,.2f}")
    print()

    print("NONZERO DECISION VARIABLES")
    print("-" * 70)
    for flow in flows:
        print(
            f"{flow['route_type']}: {flow['origin']} -> {flow['destination']} | "
            f"Shipment = {flow['amount']:,.2f} | "
            f"Unit Cost = {flow['unit_cost']:.2f} | "
            f"Route Cost = {flow['route_cost']:,.2f}"
        )
    print()

def print_capacity_summary(results):
    print("\nCAPACITY UTILIZATION")
    print("-" * 70)

    # Hub usage
    for hub in results["hubs"]:
        used = sum(
            (results["x"][(i, j)].varValue or 0)
            for (i, j) in results["cost_x"] if i == hub
        ) + sum(
            (results["y"][(i, k)].varValue or 0)
            for (i, k) in results["cost_y"] if i == hub
        )

        capacity = results["hub_capacity"][hub]
        print(f"{hub}: used = {used:,.2f} / capacity = {capacity:,.2f}")

    # Focus usage
    for fc in results["focus_cities"]:
        used = sum(
            (results["x"][(i, j)].varValue or 0)
            for (i, j) in results["cost_x"] if j == fc
        )

        capacity = results["focus_capacity"][fc]
        print(f"{fc}: used = {used:,.2f} / capacity = {capacity:,.2f}")


def ensure_output_folder():
    output_dir = Path("output")
    output_dir.mkdir(exist_ok=True)
    return output_dir


def plot_route_shipments(flows, output_dir):
    labels = [f"{f['origin']}→{f['destination']}" for f in flows]
    values = [f["amount"] for f in flows]

    plt.figure(figsize=(12, 6))
    plt.bar(labels, values)
    plt.title("Shipment Quantity by Active Route")
    plt.xlabel("Route")
    plt.ylabel("Shipment Quantity")
    plt.xticks(rotation=45, ha="right")
    plt.tight_layout()
    plt.savefig(output_dir / "route_shipments.png", dpi=200)



def plot_route_costs(flows, output_dir):
    labels = [f"{f['origin']}→{f['destination']}" for f in flows]
    values = [f["route_cost"] for f in flows]

    plt.figure(figsize=(12, 6))
    plt.bar(labels, values)
    plt.title("Cost Contribution by Active Route")
    plt.xlabel("Route")
    plt.ylabel("Total Route Cost")
    plt.xticks(rotation=45, ha="right")
    plt.tight_layout()
    plt.savefig(output_dir / "route_costs.png", dpi=200)



def plot_cost_by_route_type(flows, output_dir):
    totals = defaultdict(float)
    for flow in flows:
        totals[flow["route_type"]] += flow["route_cost"]

    labels = list(totals.keys())
    values = list(totals.values())

    plt.figure(figsize=(8, 5))
    plt.bar(labels, values)
    plt.title("Total Cost by Route Category")
    plt.xlabel("Route Category")
    plt.ylabel("Total Cost")
    plt.tight_layout()
    plt.savefig(output_dir / "cost_by_route_type.png", dpi=200)



def plot_center_demand_vs_received(results, output_dir):
    centers = results["centers"]
    demand_values = []
    received_values = []

    for center in centers:
        direct = sum(
            (results["y"][(i, k)].varValue or 0)
            for (i, k) in results["cost_y"] if k == center
        )
        via_focus = sum(
            (results["z"][(j, k)].varValue or 0)
            for (j, k) in results["cost_z"] if k == center
        )
        received = direct + via_focus

        demand_values.append(results["demand"][center])
        received_values.append(received)

    x_positions = range(len(centers))
    width = 0.4

    plt.figure(figsize=(10, 6))
    plt.bar([x - width / 2 for x in x_positions], demand_values, width=width, label="Demand")
    plt.bar([x + width / 2 for x in x_positions], received_values, width=width, label="Received")
    plt.title("Demand Versus Received Shipments by Center")
    plt.xlabel("Center")
    plt.ylabel("Shipment Quantity")
    plt.xticks(list(x_positions), centers)
    plt.legend()
    plt.tight_layout()
    plt.savefig(output_dir / "demand_vs_received.png", dpi=200)



def plot_node_throughput(results, flows, output_dir):
    throughput = defaultdict(float)

    for flow in flows:
        throughput[flow["origin"]] += flow["amount"]
        throughput[flow["destination"]] += flow["amount"]

    labels = list(throughput.keys())
    values = list(throughput.values())

    plt.figure(figsize=(12, 6))
    plt.bar(labels, values)
    plt.title("Total Throughput by Node")
    plt.xlabel("Node")
    plt.ylabel("Total Shipment Volume")
    plt.xticks(rotation=45, ha="right")
    plt.tight_layout()
    plt.savefig(output_dir / "node_throughput.png", dpi=200)
    plt.show()


def main():
    results = build_and_solve_model()
    flows = extract_positive_flows(results)

    print_results(results, flows)

    print_capacity_summary(results)

    output_dir = ensure_output_folder()

    plot_route_shipments(flows, output_dir)
    plot_route_costs(flows, output_dir)
    plot_cost_by_route_type(flows, output_dir)
    plot_center_demand_vs_received(results, output_dir)
    plot_node_throughput(results, flows, output_dir)

    print()
    print(f"Charts saved to: {output_dir.resolve()}")


if __name__ == "__main__":
    main()