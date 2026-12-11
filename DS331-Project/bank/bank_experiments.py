from .bank_controller import BankSimulationController


class BankExperiments:
    """
    Runs additional-employee experiments (Question 8) to compare the effect
    of adding one employee to each station on overall average waiting time.
    """

    def __init__(self, num_customers=1000, seed=42, service_provider=None):
        self.num_customers = num_customers
        self.seed = seed
        self.service_provider = service_provider

    def run_additional_employee_comparison(self):
        """
        Tests 4 scenarios using the same random seed for fair comparison:
        1. Baseline (1 Drive-in, 1 Inside Teller, 1 Customer Service)
        2. +1 Drive-in Teller (2 Drive-in, 1 Inside, 1 CS)
        3. +1 Inside Teller (1 Drive-in, 2 Inside, 1 CS)
        4. +1 Customer Service (1 Drive-in, 1 Inside, 2 CS)
        """
        scenarios = {
            "baseline": (1, 1, 1),
            "extra_drive_in_teller": (2, 1, 1),
            "extra_inside_teller": (1, 2, 1),
            "extra_customer_service": (1, 1, 2),
        }

        results = {}
        for name, (d_count, i_count, cs_count) in scenarios.items():
            sim = BankSimulationController(
                num_customers=self.num_customers,
                num_drive_in=d_count,
                num_inside_teller=i_count,
                num_customer_service=cs_count,
                seed=self.seed,
                service_provider=self.service_provider,
            )
            summary = sim.run()
            results[name] = {
                "avg_waiting_time_all": round(summary["avg_waiting_time_all"], 4),
                "avg_waiting_time_per_queue": {
                    k: round(v, 4) for k, v in summary["avg_waiting_time_per_queue"].items()
                },
            }

        baseline_wait = results["baseline"]["avg_waiting_time_all"]
        for name in ("extra_drive_in_teller", "extra_inside_teller", "extra_customer_service"):
            reduction = baseline_wait - results[name]["avg_waiting_time_all"]
            results[name]["waiting_time_reduction"] = round(reduction, 4)

        # Identify which single employee addition gives the lowest overall waiting time
        candidates = ["extra_drive_in_teller", "extra_inside_teller", "extra_customer_service"]
        best_option = min(candidates, key=lambda k: results[k]["avg_waiting_time_all"])
        results["best_employee_to_add"] = best_option

        return results
