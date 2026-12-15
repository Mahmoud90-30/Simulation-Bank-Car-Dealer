import unittest

from problem_i.bank_controller import BankSimulationController
from problem_i.bank_experiments import BankExperiments
from problem_i.queue_system import Customer
from problem_i.service_process import BankServiceProcess


class TestBankServiceProcess(unittest.TestCase):
    def setUp(self):
        self.service = BankServiceProcess(seed=7)

    def test_teller_cdf(self):
        cdf = self.service.get_cdf_table("drive_in")
        self.assertEqual([(r["low"], r["high"]) for r in cdf],
                         [(0.0, 0.2), (0.2, 0.5), (0.5, 1.0)])
        self.assertEqual([self.service.generate_service_time("drive_in", x)
                          for x in (0.0, 0.2, 0.5, 0.9999)], [2, 3, 4, 4])

    def test_customer_service_cdf_and_expectations(self):
        self.assertEqual([self.service.generate_service_time("customer_service", x)
                          for x in (0.0, 0.2, 0.7, 0.9999)], [4, 6, 8, 8])
        self.assertAlmostEqual(self.service.get_theoretical_average("drive_in"), 3.3)
        self.assertAlmostEqual(self.service.get_theoretical_average("inside_teller"), 3.3)
        self.assertAlmostEqual(self.service.get_theoretical_average("customer_service"), 6.2)

    def test_invalid_station(self):
        with self.assertRaises(ValueError):
            self.service.generate_service_time("unknown")


class TestBankServiceIntegration(unittest.TestCase):
    def test_queued_service_starts_when_server_frees_not_when_event_is_processed(self):
        sim = BankSimulationController(num_customers=1, seed=42)
        customer = Customer(
            customer_id=3,
            arrival_time=2.0,
            inter_arrival_time=2.0,
            customer_type="account",
            rand_iat=0.5,
            rand_type=0.1,
        )
        sim.queue_system.enqueue_at("customer_service", customer, 2.0)
        sim.servers_free_at["customer_service"][0] = 8.0

        sim._start_available("customer_service", current_time=10.0)

        self.assertEqual(customer.service_start_time, 8.0)
        self.assertEqual(customer.waiting_time, 6.0)

    def test_average_queue_length_integrates_before_dequeue(self):
        sim = BankSimulationController(num_customers=1, seed=42)
        first = Customer(1, 2.0, 0, "account", None, 0.1)
        second = Customer(2, 3.0, 1, "account", 0.5, 0.2)
        sim.queue_system.enqueue_at("customer_service", first, 2.0)
        sim.queue_system.enqueue_at("customer_service", second, 3.0)
        sim.servers_free_at["customer_service"][0] = 8.0

        sim._start_available("customer_service", current_time=10.0)

        self.assertAlmostEqual(sim.queue_system.area_under_queue["customer_service"], 13.0)
        self.assertAlmostEqual(
            sim.queue_system.area_under_queue["customer_service"] / 10.0, 1.3
        )

    def test_fixed_seed_first_customer_routes_and_experimental_iat(self):
        sim = BankSimulationController(num_customers=10, seed=42)
        summary = sim.run()
        first = summary["first_10_customers"][0]
        self.assertEqual(first["Arrival Time"], 0)
        self.assertEqual(first["IAT"], 0)
        self.assertIn(first["Routed Station"], ("drive_in", "inside_teller", "customer_service"))
        iats = [c.inter_arrival_time for c in sim.customers[1:]]
        self.assertAlmostEqual(summary["inter_arrival_comparison"]["experimental_avg_iat"],
                               sum(iats) / len(iats), places=3)
    def test_all_customers_receive_service_and_depart(self):
        sim = BankSimulationController(num_customers=150, seed=12)
        summary = sim.run()
        self.assertEqual(len(sim.customers), 150)
        self.assertTrue(all(c.service_time is not None for c in sim.customers))
        self.assertTrue(all(c.completion_time == c.departure_time for c in sim.customers))
        self.assertTrue(all(c.completion_time >= c.service_start_time for c in sim.customers))
        self.assertTrue(all(c.service_start_time >= c.arrival_time for c in sim.customers))
        self.assertTrue(all(c.waiting_time >= 0 for c in sim.customers))
        self.assertIn("service_time_comparison", summary)
        self.assertIn("employee_performance", summary)
        for station_data in summary["employee_performance"].values():
            self.assertGreaterEqual(station_data["utilization_percentage"], 0)
            self.assertLessEqual(station_data["utilization_percentage"], 100)

    def test_busy_plus_idle_equals_available_time(self):
        sim = BankSimulationController(num_customers=80, seed=3)
        summary = sim.run()
        for station_data in summary["employee_performance"].values():
            expected = station_data["employee_count"] * sim.total_sim_time
            actual = station_data["total_busy_time"] + station_data["total_idle_time"]
            self.assertAlmostEqual(actual, expected, places=3)

    def test_experiments_run_all_staffing_scenarios(self):
        results = BankExperiments(num_customers=100, seed=9).run_additional_employee_comparison()
        self.assertIn("baseline", results)
        self.assertIn("extra_drive_in_teller", results)
        self.assertIn("extra_inside_teller", results)
        self.assertIn("extra_customer_service", results)
        self.assertIn(results["best_employee_to_add"],
                      ("extra_drive_in_teller", "extra_inside_teller", "extra_customer_service"))

    def test_drive_in_queue_capacity_counts_waiting_cars_only(self):
        sim = BankSimulationController(num_customers=40, seed=5, queue_capacity=0)
        summary = sim.run()
        cash_customers = [c for c in sim.customers if c.customer_type == "cash"]
        self.assertTrue(all(
            c.assigned_station == "drive_in" or c.overflowed_to_inside
            for c in cash_customers
        ))
        self.assertEqual(summary["max_queue_length"]["drive_in"], 0)


if __name__ == "__main__":
    unittest.main()
