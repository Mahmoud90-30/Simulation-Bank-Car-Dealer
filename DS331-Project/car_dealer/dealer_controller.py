"""Controller responsibilities for running the car dealer simulation."""

import random

from car_dealer.distributions import generate_demand
from car_dealer.inventory import InventorySystem
from car_dealer.orders import OrderManager
from car_dealer.dealer_statistics import calculate_statistics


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

        demand = generate_demand(demand_rng)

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
    days=1000, review_periods=None, repetitions=30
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

        profit_sum = 0

        for run in range(repetitions):

            simulation = run_simulation(
                days=days,
                review_period=n,
                seed=run + 1
            )

            profit_sum += simulation["statistics"][
                "Average Net Profit"
            ]

        average_profit = profit_sum / repetitions

        results.append({
            "Review Period N": n,
            "Average Net Profit": average_profit
        })

    best = max(
        results,
        key=lambda row: row["Average Net Profit"]
    )

    return results, best


def get_first_10_days(result):
    return result["records"][:10]
