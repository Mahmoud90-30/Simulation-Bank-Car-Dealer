"""Controller responsibilities for running the car dealer simulation."""

import random
from common.statistics import mean_ci

from problem_ii.distributions import generate_demand_sample
from problem_ii.inventory import InventorySystem
from problem_ii.orders import OrderManager
from problem_ii.dealer_statistics import calculate_statistics


def run_simulation(days=1000, review_period=3, seed=None):

    if days <= 0:
        raise ValueError("days must be greater than zero")

    if review_period <= 0:
        raise ValueError("review_period must be greater than zero")

    demand_rng = random.Random(seed)

    lead_seed = None if seed is None else seed + 100000
    lead_rng = random.Random(lead_seed)

    inventory = InventorySystem()
    order_manager = OrderManager(lead_rng)

    records = []

    for day in range(1, days + 1):

        received = order_manager.receive_orders(
            day, inventory
        )

        opening_showroom = inventory.showroom
        opening_inventory = inventory.inventory
        demand, demand_random_number = generate_demand_sample(demand_rng)

        sold, lost = inventory.sell_cars(demand)

        holding_cost = inventory.calculate_holding_cost()

        ordering_cost_today = 20000 if day == 1 else 0

        placed_order = None

        if day % review_period == 0:

            placed_order = order_manager.place_order(
                day, inventory
            )

            if placed_order is not None:
                ordering_cost_today += 20000

        revenue = sold * 10000

        daily_profit = (
            revenue - holding_cost - ordering_cost_today
        )

        record = inventory.record_day(
            day, demand, sold, lost, holding_cost
        )

        received_details = []

        for order in received:
            received_details.append(
                "Order placed on Day "
                + str(order["placed_day"])
                + ", Quantity: "
                + str(order["quantity"])
                + ", Lead Time: "
                + str(order["lead_time"])
                + ", Cars Stored: "
                + str(order["cars_stored"])
            )

        pending_details = []

        for order in order_manager.get_pending_orders():
            pending_details.append(
                "Placed Day "
                + str(order["placed_day"])
                + ", Quantity: "
                + str(order["quantity"])
                + ", Arrival Day: "
                + str(order["arrival_day"])
                + ", Lead Time: "
                + str(order["lead_time"])
            )

        record.update({

            "Daily Revenue": revenue,

            "Random Demand Number": round(demand_random_number, 6),

            "Opening Showroom": opening_showroom,

            "Opening Inventory": opening_inventory,

            "Ordering Cost": ordering_cost_today,

            "Daily Net Profit": daily_profit,

            "Orders Received": len(received),

            "Received Order Details": received_details,

            "Cars Received": sum(
                order["cars_stored"] for order in received
            ),

            "Cars Not Stored": sum(
                order["cars_not_stored"] for order in received
            ),

            "Order Placed": placed_order is not None,

            "Cars Ordered": (
                placed_order["quantity"]
                if placed_order else 0
            ),

            "Lead Time": (
                placed_order["lead_time"]
                if placed_order else 0
            ),

            "Random Lead Time Number": (
                placed_order["rand_lead_time"]
                if placed_order else ""
            ),

            "Expected Arrival Day": (
                placed_order["arrival_day"]
                if placed_order else 0
            ),

            "Pending Orders": pending_details
        })

        records.append(record.copy())

    stats = calculate_statistics(
        records, inventory, order_manager
    )

    return {
        "records": records,
        "statistics": stats,
        "inventory": inventory,
        "orders": order_manager
    }


def run_experiments(
    days=1000, review_periods=None, repetitions=100, seed=42
):

    if days <= 0:
        raise ValueError("days must be greater than zero")

    if review_periods is None:
        review_periods = list(range(1, 21))

    if repetitions <= 0:
        raise ValueError(
            "repetitions must be greater than zero"
        )

    if not review_periods or any(
        n <= 0 for n in review_periods
    ):
        raise ValueError(
            "review_periods must contain positive values"
        )

    results = []

    for n in review_periods:
        # FIX (review): pair each N with the same independent seed set, then
        # retain replication-level variation for confidence intervals.
        summaries = [
            run_simulation(
                days=days,
                review_period=n,
                seed=seed + run,
            )["statistics"]
            for run in range(repetitions)
        ]
        average_profit, profit_ci, profit_std = mean_ci(
            row["Average Net Profit"] for row in summaries
        )
        shortage_days, shortage_ci, shortage_std = mean_ci(
            row["Shortage Days"] for row in summaries
        )

        results.append({
            "Review Period N": n,
            "Average Net Profit": average_profit,
            "Profit 95% CI": profit_ci,
            "Profit Std Dev": profit_std,
            "Average Shortage Days": shortage_days,
            "Shortage Days 95% CI": shortage_ci,
            "Replications": repetitions,
        })

    best = max(
        results,
        key=lambda row: row["Average Net Profit"]
    )

    return results, best


def get_first_10_days(result):
    return result["records"][:10]


def run_car_replications(days=1000, review_period=3, replications=100, seed=42):
    """Run independent seed streams and aggregate dealer metrics."""
    if days <= 0 or replications <= 0:
        raise ValueError("Days and replications must be positive")
    keys = (
        "Average Ending Showroom",
        "Average Ending Inventory",
        "Shortage Days",
        "Average Net Profit",
        "Experimental Average Demand",
        "Experimental Average Lead Time",
    )
    observations = {key: [] for key in keys}
    first_run = None
    for replication in range(replications):
        simulation = run_simulation(
            days=days, review_period=review_period, seed=seed + replication
        )
        if first_run is None:
            first_run = simulation
        for key in keys:
            observations[key].append(simulation["statistics"][key])
    aggregated = {}
    for key, values in observations.items():
        mean, margin, deviation = mean_ci(values)
        aggregated[key] = {
            "mean": mean,
            "ci95": margin,
            "std": deviation,
        }
    return {
        "single_run": first_run,
        "aggregated": aggregated,
        "replications": replications,
    }
