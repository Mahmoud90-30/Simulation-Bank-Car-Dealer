"""Tests and result display for the car dealer simulation."""

import unittest

from problem_ii.dealer_controller import (
    run_simulation,
    run_experiments,
    get_first_10_days
)

from problem_ii.distributions import (
    get_distribution_tables
)

from problem_ii.inventory import InventorySystem


class TestCarDealer(unittest.TestCase):
    def test_fixed_seed_initial_order_arrival_and_fixed_first_day(self):
        result = run_simulation(days=10, review_period=3, seed=42)
        first = get_first_10_days(result)
        self.assertEqual(first[0]["Day"], 1)
        initial = [order for order in result["orders"].completed_orders
                   if order.get("initial")]
        self.assertEqual(initial[0]["arrival_day"], 3)
        self.assertEqual(len(result["orders"].lead_times), result["orders"].total_orders - 1)
        self.assertAlmostEqual(
            result["statistics"]["Experimental Average Lead Time"],
            sum(result["orders"].lead_times) / len(result["orders"].lead_times),
        )

    def test_initial_conditions(self):

        inventory = InventorySystem()

        self.assertEqual(inventory.showroom, 4)
        self.assertEqual(inventory.inventory, 3)

    def test_inventory_capacities(self):

        inventory = InventorySystem()

        inventory.receive_cars(100)

        self.assertLessEqual(
            inventory.showroom,
            inventory.showroom_capacity
        )

        self.assertLessEqual(
            inventory.inventory,
            inventory.inventory_capacity
        )

    def test_initial_order(self):

        result = run_simulation(
            days=10,
            review_period=3,
            seed=42
        )

        orders = result["orders"]

        self.assertGreaterEqual(orders.total_orders, 1)
        self.assertEqual(orders.total_cars_ordered >= 5, True)

        first_order = orders.completed_orders[0]

        self.assertEqual(first_order["quantity"], 5)
        self.assertEqual(first_order["arrival_day"], 3)

    def test_daily_stock_limits(self):

        result = run_simulation(
            days=100,
            review_period=3,
            seed=42
        )

        for row in result["records"]:

            self.assertGreaterEqual(
                row["Ending Showroom"], 0
            )

            self.assertGreaterEqual(
                row["Ending Inventory"], 0
            )

            self.assertLessEqual(
                row["Ending Showroom"], 5
            )

            self.assertLessEqual(
                row["Ending Inventory"], 10
            )

    def test_sales_and_lost_sales(self):

        result = run_simulation(
            days=100,
            review_period=3,
            seed=42
        )

        stats = result["statistics"]

        self.assertEqual(
            stats["Total Cars Sold"]
            + stats["Total Lost Sales"],
            sum(row["Demand"] for row in result["records"])
        )

    def test_ordering_cost(self):

        result = run_simulation(
            days=100,
            review_period=3,
            seed=42
        )

        orders = result["orders"]

        self.assertEqual(
            orders.total_ordering_cost,
            orders.total_orders * 20000
        )

    def test_profit_calculation(self):

        result = run_simulation(
            days=100,
            review_period=3,
            seed=42
        )

        for row in result["records"]:

            expected_profit = (
                row["Sold"] * 10000
                - row["Holding Cost"]
                - row["Ordering Cost"]
            )

            self.assertEqual(
                row["Daily Net Profit"],
                expected_profit
            )

    def test_first_10_days(self):

        result = run_simulation(
            days=20,
            review_period=3,
            seed=42
        )

        first_days = get_first_10_days(result)

        self.assertEqual(len(first_days), 10)

        self.assertEqual(first_days[0]["Day"], 1)
        self.assertEqual(first_days[-1]["Day"], 10)

    def test_experiments(self):

        results, best = run_experiments(
            days=100,
            review_periods=[1, 2, 3],
            repetitions=3
        )

        self.assertEqual(len(results), 3)

        self.assertIn(
            best["Review Period N"],
            [1, 2, 3]
        )
        self.assertIn("Profit 95% CI", results[0])
        self.assertIn("Average Shortage Days", results[0])

    def test_distribution_tables(self):

        demand_table, lead_table = get_distribution_tables()

        self.assertEqual(len(demand_table), 4)
        self.assertEqual(len(lead_table), 3)

        self.assertEqual(demand_table[-1]["CDF"], 1.0)
        self.assertEqual(lead_table[-1]["CDF"], 1.0)


def print_table(title, rows):

    print("\n" + title)

    if not rows:
        print("No data")
        return

    headers = list(rows[0].keys())

    print(" | ".join(headers))
    print("-" * 100)

    for row in rows:
        print(
            " | ".join(str(row[header]) for header in headers)
        )


def display_results():

    result = run_simulation(
        days=1000,
        review_period=3,
        seed=42
    )

    print("\nCAR DEALER SIMULATION")

    demand_table, lead_table = get_distribution_tables()

    print_table(
        "Demand Distribution (with CDF)",
        demand_table
    )

    print_table(
        "Lead Time Distribution (with CDF)",
        lead_table
    )

    print("\nSIMULATION RESULTS")

    for name, value in result["statistics"].items():

        if isinstance(value, float):
            print(name, ":", round(value, 2))
        else:
            print(name, ":", value)

    print_table(
        "First 10 Days",
        get_first_10_days(result)
    )

    experiments, best = run_experiments(
        days=1000,
        review_periods=list(range(1, 21)),
        repetitions=30
    )

    print_table(
        "Review Period Experiments",
        experiments
    )

    print("\nBest Review Period")
    print(best)


if __name__ == "__main__":

    print("RUNNING CAR DEALER TESTS")

    unittest.main(
        argv=["first-arg-is-ignored"],
        exit=False
    )

    print("\nDISPLAYING SIMULATION RESULTS")

    display_results()
