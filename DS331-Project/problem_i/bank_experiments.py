from copy import deepcopy
from common.statistics import mean_ci

from .bank_controller import BankSimulationController
from .service_process import BankServiceProcess


class BankExperiments:
    """Compare baseline staffing with adding one employee to each station."""

    def __init__(self, num_customers=1000, seed=42, service_provider=None,
                 replications=100, queue_capacity=2):
        if num_customers <= 0 or replications <= 0 or queue_capacity < 0:
            raise ValueError("Customers and replications must be positive; queue capacity cannot be negative")
        self.num_customers = num_customers
        self.seed = seed
        self.replications = replications
        self.queue_capacity = queue_capacity
        # Keep an untouched template so each scenario starts with the same RNG state.
        self.service_provider_template = deepcopy(service_provider)

    def run_additional_employee_comparison(self):
        """Compare staffing alternatives over paired, independent replications."""
        scenarios = {
            "baseline": (1, 1, 1),
            "extra_drive_in_teller": (2, 1, 1),
            "extra_inside_teller": (1, 2, 1),
            "extra_customer_service": (1, 1, 2),
        }
        results = {}
        for name, (d_count, i_count, cs_count) in scenarios.items():
            first_summary = None
            waits = []
            queue_waits = {"drive_in": [], "inside_teller": [], "customer_service": []}
            for replication in range(self.replications):
                replication_seed = self.seed + replication
                provider = (deepcopy(self.service_provider_template)
                            if self.service_provider_template is not None
                            else BankServiceProcess(seed=replication_seed + 200000))
                sim = BankSimulationController(
                    num_customers=self.num_customers,
                    num_drive_in=d_count,
                    num_inside_teller=i_count,
                    num_customer_service=cs_count,
                    seed=replication_seed,
                    service_provider=provider,
                    queue_capacity=self.queue_capacity,
                )
                summary = sim.run()
                if first_summary is None:
                    first_summary = summary
                waits.append(summary["avg_waiting_time_all"])
                for station in queue_waits:
                    queue_waits[station].append(summary["avg_waiting_time_per_queue"][station])
            mean_wait, wait_ci, wait_std = mean_ci(waits)
            single = first_summary
            results[name] = {
                "avg_waiting_time_all": round(mean_wait, 4),
                "wait_ci95": round(wait_ci, 4),
                "wait_std": round(wait_std, 4),
                "replications": self.replications,
                "replication_waits": waits,
                "avg_waiting_time_per_queue": {
                    k: round(sum(queue_waits[k]) / self.replications, 4)
                    for k in queue_waits
                },
                "employee_performance": single["employee_performance"],
            }

        baseline_runs = results["baseline"]["replication_waits"]
        for name in ("extra_drive_in_teller", "extra_inside_teller", "extra_customer_service"):
            reductions = [base - added for base, added in zip(
                baseline_runs, results[name]["replication_waits"]
            )]
            mean_reduction, reduction_ci, _ = mean_ci(reductions)
            results[name]["waiting_time_reduction"] = round(mean_reduction, 4)
            results[name]["reduction_ci95"] = round(reduction_ci, 4)
        for result in results.values():
            if isinstance(result, dict):
                result.pop("replication_waits", None)
        candidates = ["extra_drive_in_teller", "extra_inside_teller", "extra_customer_service"]
        results["best_employee_to_add"] = min(
            candidates, key=lambda key: results[key]["avg_waiting_time_all"]
        )
        return results


def run_bank_replications(num_customers=1000, replications=100, seed=42,
                          num_drive_in=1, num_inside_teller=1,
                          num_customer_service=1, queue_capacity=2):
    """Run independent seed streams and aggregate key bank metrics."""
    if num_customers <= 0 or replications <= 0:
        raise ValueError("Customer count and replications must be positive")
    first = None
    metrics = {
        key: [] for key in (
            "Average waiting time, all customers", "Average wait, drive-in",
            "Average wait, inside teller", "Average wait, customer service",
            "P(wait), drive-in", "P(wait), inside teller", "P(wait), customer service",
            "Maximum queue, drive-in", "Maximum queue, inside teller",
            "Maximum queue, customer service", "Average teller service time",
            "Average account service time", "Experimental inter-arrival time",
            "Average service time, drive-in", "Average service time, inside teller",
            "Average service time, customer service",
        )
    }
    for station in ("drive_in", "inside_teller", "customer_service"):
        metrics[f"Idle portion, {station}"] = []
    for replication in range(replications):
        summary = BankSimulationController(
            num_customers=num_customers,
            num_drive_in=num_drive_in,
            num_inside_teller=num_inside_teller,
            num_customer_service=num_customer_service,
            seed=seed + replication,
            queue_capacity=queue_capacity,
        ).run()
        if first is None:
            first = summary
        values = {
            "Average waiting time, all customers": summary["avg_waiting_time_all"],
            "Average wait, drive-in": summary["avg_waiting_time_per_queue"]["drive_in"],
            "Average wait, inside teller": summary["avg_waiting_time_per_queue"]["inside_teller"],
            "Average wait, customer service": summary["avg_waiting_time_per_queue"]["customer_service"],
            "P(wait), drive-in": summary["prob_wait_per_queue"]["drive_in"],
            "P(wait), inside teller": summary["prob_wait_per_queue"]["inside_teller"],
            "P(wait), customer service": summary["prob_wait_per_queue"]["customer_service"],
            "Maximum queue, drive-in": summary["max_queue_length"]["drive_in"],
            "Maximum queue, inside teller": summary["max_queue_length"]["inside_teller"],
            "Maximum queue, customer service": summary["max_queue_length"]["customer_service"],
            "Average teller service time": summary["average_service_time_by_customer_type"]["cash_teller"],
            "Average account service time": summary["average_service_time_by_customer_type"]["account_customer_service"],
            "Experimental inter-arrival time": summary["inter_arrival_comparison"]["experimental_avg_iat"],
            "Average service time, drive-in": summary["average_service_time_per_station"]["drive_in"],
            "Average service time, inside teller": summary["average_service_time_per_station"]["inside_teller"],
            "Average service time, customer service": summary["average_service_time_per_station"]["customer_service"],
        }
        for station in ("drive_in", "inside_teller", "customer_service"):
            values[f"Idle portion, {station}"] = summary["employee_performance"][station]["idle_portion"]
        for key, value in values.items():
            metrics[key].append(value)
    aggregate = {}
    for key, values in metrics.items():
        mean, margin, deviation = mean_ci(values)
        aggregate[key] = {"mean": mean, "ci95": margin, "std": deviation}
    mean_wait = aggregate["Average waiting time, all customers"]["mean"]
    return {
        "single_run": first,
        "replications": replications,
        "single_run_wait": first["avg_waiting_time_all"],
        "mean_wait": mean_wait,
        "wait_ci": aggregate["Average waiting time, all customers"]["ci95"],
        "wait_std": aggregate["Average waiting time, all customers"]["std"],
        "aggregated": aggregate,
    }

