from copy import deepcopy

from .bank_controller import BankSimulationController
from .service_process import BankServiceProcess


class BankExperiments:
    """Compare baseline staffing with adding one employee to each station."""

    def __init__(self, num_customers=1000, seed=42, service_provider=None):
        self.num_customers = num_customers
        self.seed = seed
        # Keep an untouched template so each scenario starts with the same RNG state.
        self.service_provider_template = deepcopy(service_provider)

    def run_additional_employee_comparison(self):
        scenarios = {
            "baseline": (1, 1, 1),
            "extra_drive_in_teller": (2, 1, 1),
            "extra_inside_teller": (1, 2, 1),
            "extra_customer_service": (1, 1, 2),
        }
        results = {}
        for name, (d_count, i_count, cs_count) in scenarios.items():
            provider = (deepcopy(self.service_provider_template)
                        if self.service_provider_template is not None
                        else BankServiceProcess(seed=self.seed))
            sim = BankSimulationController(
                num_customers=self.num_customers,
                num_drive_in=d_count,
                num_inside_teller=i_count,
                num_customer_service=cs_count,
                seed=self.seed,
                service_provider=provider,
            )
            summary = sim.run()
            results[name] = {
                "avg_waiting_time_all": round(summary["avg_waiting_time_all"], 4),
                "avg_waiting_time_per_queue": {
                    k: round(v, 4) for k, v in summary["avg_waiting_time_per_queue"].items()
                },
                "employee_performance": summary["employee_performance"],
            }

        baseline_wait = results["baseline"]["avg_waiting_time_all"]
        for name in ("extra_drive_in_teller", "extra_inside_teller", "extra_customer_service"):
            results[name]["waiting_time_reduction"] = round(
                baseline_wait - results[name]["avg_waiting_time_all"], 4
            )
        candidates = ["extra_drive_in_teller", "extra_inside_teller", "extra_customer_service"]
        results["best_employee_to_add"] = min(
            candidates, key=lambda key: results[key]["avg_waiting_time_all"]
        )
        return results

