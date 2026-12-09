"""Performance and financial measurement responsibilities."""

from car_dealer.distributions import (
    DEMAND_VALUES,
    DEMAND_PROBABILITIES,
    LEAD_TIME_VALUES,
    LEAD_TIME_PROBABILITIES,
    theoretical_average
)

def calculate_statistics(
    records, inventory_system, order_manager
):

    days = len(records)

    if days == 0:
        return {}

    average_showroom = sum(
        row["Ending Showroom"] for row in records
    ) / days

    average_inventory = sum(
        row["Ending Inventory"] for row in records
    ) / days

    experimental_demand = sum(
        row["Demand"] for row in records
    ) / days

    total_profit = sum(
        row["Daily Net Profit"] for row in records
    )

    experimental_lead = (
        sum(order_manager.lead_times)
        / len(order_manager.lead_times)
        if order_manager.lead_times else 0
    )

    total_received = sum(
        row["Cars Received"] for row in records
    )

    total_not_stored = sum(
        row["Cars Not Stored"] for row in records
    )

    results = {

        "Simulation Days": days,

        "Average Ending Showroom": average_showroom,

        "Average Ending Inventory": average_inventory,

        "Shortage Days": inventory_system.shortage_days,

        "Average Net Profit": total_profit / days,

        "Total Net Profit": total_profit,

        "Theoretical Average Demand": theoretical_average(
            DEMAND_VALUES,
            DEMAND_PROBABILITIES
        ),

        "Experimental Average Demand": experimental_demand,

        "Theoretical Average Lead Time": theoretical_average(
            LEAD_TIME_VALUES,
            LEAD_TIME_PROBABILITIES
        ),

        "Experimental Average Lead Time": experimental_lead,

        "Total Holding Cost": inventory_system.total_holding_cost,

        "Total Ordering Cost": order_manager.total_ordering_cost,

        "Total Cars Received": total_received,

        "Total Cars Not Stored": total_not_stored,

        "Total Lost Sales": inventory_system.total_lost_sales,

        "Total Orders": order_manager.total_orders,

        "Total Cars Ordered": order_manager.total_cars_ordered,

        "Total Cars Sold": inventory_system.total_sold
    }

    return results
