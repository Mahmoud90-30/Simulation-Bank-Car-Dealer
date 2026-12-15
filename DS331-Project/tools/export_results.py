"""Export reproducible simulation tables and chart dashboards."""

import csv
import sys
from pathlib import Path
from typing import Dict, List

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))

from problem_i.bank_controller import BankSimulationController
from problem_i.bank_experiments import BankExperiments, run_bank_replications
from problem_i.distributions import BankDistributions
from problem_i.service_process import BankServiceProcess
from problem_ii.dealer_controller import run_simulation, run_car_replications, run_experiments
from problem_ii.distributions import get_distribution_tables
from gui.graphs import save_dashboard

ASSET_DIR = ROOT / "report" / "assets"
RUN_LENGTH = 1000
REPLICATIONS = 100
SEED = 42


def write_csv(filename: str, rows: List[Dict]) -> None:
    """Write display-ready rows as UTF-8 CSV."""
    if rows:
        with (ASSET_DIR / filename).open("w", newline="", encoding="utf-8-sig") as handle:
            fieldnames = list(dict.fromkeys(key for row in rows for key in row))
            writer = csv.DictWriter(handle, fieldnames=fieldnames)
            writer.writeheader()
            writer.writerows(rows)


def bank_charts(single: dict, extra: dict, rep: dict) -> list:
    """Build report chart specifications for the bank model."""
    waits = single["avg_waiting_time_per_queue"]
    idle = single["employee_performance"]
    scenarios = ["baseline", "extra_drive_in_teller", "extra_inside_teller", "extra_customer_service"]
    metrics = rep["aggregated"]
    service_metrics = [metrics[f"Average service time, {station}"] for station in
                       ("drive-in", "inside teller", "customer service")]
    return [
        {"title": "Average service time by customer type (seed 42)", "type": "bar",
         "labels": ["Cash / teller", "Account / CSE"],
         "series": [{"name": "Theoretical", "values": [3.3, 6.2]},
                    {"name": "Seed 42 observed", "values": [
                        single["average_service_time_by_customer_type"]["cash_teller"],
                        single["average_service_time_by_customer_type"]["account_customer_service"]]}],
         "ylabel": "Minutes"},
        {"title": "Average waiting time by queue", "type": "bar",
         "labels": ["Drive-in", "Inside", "CSE", "All customers"],
         "series": [{"name": "Replication mean", "values": [
             metrics["Average wait, drive-in"]["mean"], metrics["Average wait, inside teller"]["mean"],
             metrics["Average wait, customer service"]["mean"], metrics["Average waiting time, all customers"]["mean"]],
             "errors": [metrics["Average wait, drive-in"]["ci95"],
                       metrics["Average wait, inside teller"]["ci95"],
                       metrics["Average wait, customer service"]["ci95"],
                       metrics["Average waiting time, all customers"]["ci95"]]}], "ylabel": "Minutes"},
        {"title": "Maximum queue length", "type": "bar", "labels": ["Drive-in", "Inside", "CSE"],
         "series": [{"name": "Replication mean", "values": [metrics[f"Maximum queue, {station}"]["mean"] for station in ("drive-in", "inside teller", "customer service")],
                     "errors": [metrics[f"Maximum queue, {station}"]["ci95"] for station in ("drive-in", "inside teller", "customer service")]}], "ylabel": "Customers"},
        {"title": "Probability of waiting", "type": "bar", "labels": ["Drive-in", "Inside", "CSE"],
         "series": [{"name": "Replication mean", "values": [metrics[f"P(wait), {station}"]["mean"] for station in ("drive-in", "inside teller", "customer service")],
                     "errors": [metrics[f"P(wait), {station}"]["ci95"] for station in ("drive-in", "inside teller", "customer service")]}], "ylabel": "Probability"},
        {"title": "Employee idle portions", "type": "bar", "labels": ["Drive-in", "Inside", "CSE"],
         "series": [{"name": "Replication mean", "values": [metrics[f"Idle portion, {station}"]["mean"] for station in ("drive_in", "inside_teller", "customer_service")],
                     "errors": [metrics[f"Idle portion, {station}"]["ci95"] for station in ("drive_in", "inside_teller", "customer_service")]}], "ylabel": "Share of run"},
        {"title": "Additional employee comparison", "type": "bar",
         "labels": ["Baseline", "+ Drive-in", "+ Inside", "+ CSE"],
         "series": [{"name": "Replicated mean wait", "values": [extra[s]["avg_waiting_time_all"] for s in scenarios],
                     "errors": [extra[s]["wait_ci95"] for s in scenarios]}],
         "ylabel": "Minutes"},
        {"title": "Service-time validation by employee (100 replications)", "type": "bar",
         "labels": ["Drive-in", "Inside teller", "CSE"],
         "series": [{"name": "Theoretical", "values": [3.3, 3.3, 6.2]},
                    {"name": "Replication mean", "values": [m["mean"] for m in service_metrics],
                     "errors": [m["ci95"] for m in service_metrics]}],
         "ylabel": "Minutes"},
    ]


def car_charts(single: dict, sweep: list, rep: dict) -> list:
    """Build report chart specifications for the dealer model."""
    stats = single["statistics"]
    metrics = rep["aggregated"]
    records = single["records"][:100]
    ns = [row["Review Period N"] for row in sweep]
    return [
        {"title": "Ending stock over the first 100 days", "type": "line",
         "labels": [row["Day"] for row in records],
         "series": [{"name": "Showroom", "values": [row["Ending Showroom"] for row in records]},
                    {"name": "Inventory", "values": [row["Ending Inventory"] for row in records]}],
         "ylabel": "Cars", "xlabel": "Day"},
        {"title": "Average ending stock", "type": "bar", "labels": ["Showroom", "Inventory"],
         "series": [{"name": "Replication mean", "values": [metrics["Average Ending Showroom"]["mean"], metrics["Average Ending Inventory"]["mean"]],
                     "errors": [metrics["Average Ending Showroom"]["ci95"], metrics["Average Ending Inventory"]["ci95"]]}],
         "ylabel": "Cars"},
        {"title": "Demand mean validation", "type": "bar", "labels": ["Cars per day"],
         "series": [{"name": "Theoretical", "values": [stats["Theoretical Average Demand"]]},
                    {"name": "100-replication mean", "values": [metrics["Experimental Average Demand"]["mean"]],
                     "errors": [metrics["Experimental Average Demand"]["ci95"]]}], "ylabel": "Cars/day"},
        {"title": "Lead-time mean validation", "type": "bar", "labels": ["Days"],
         "series": [{"name": "Theoretical", "values": [stats["Theoretical Average Lead Time"]]},
                    {"name": "100-replication mean", "values": [metrics["Experimental Average Lead Time"]["mean"]],
                     "errors": [metrics["Experimental Average Lead Time"]["ci95"]]}], "ylabel": "Days"},
        {"title": "Average net profit by review period", "type": "line", "labels": ns,
         "series": [{"name": "LE per day", "values": [row["Average Net Profit"] for row in sweep],
                     "errors": [row["Profit 95% CI"] for row in sweep]}],
         "ylabel": "LE/day", "xlabel": "Review period N"},
        {"title": "Shortage days by review period", "type": "line", "labels": ns,
         "series": [{"name": "Shortage days/run", "values": [row["Average Shortage Days"] for row in sweep],
                     "errors": [row["Shortage Days 95% CI"] for row in sweep]}],
         "ylabel": "Days", "xlabel": "Review period N"},
    ]


def main() -> None:
    """Run fixed-seed simulations and export all report source assets."""
    ASSET_DIR.mkdir(parents=True, exist_ok=True)
    bank = BankSimulationController(num_customers=RUN_LENGTH, seed=SEED).run()
    bank_rep = run_bank_replications(num_customers=RUN_LENGTH, replications=REPLICATIONS, seed=SEED)
    bank_extra = BankExperiments(num_customers=RUN_LENGTH, seed=SEED,
                                 replications=REPLICATIONS).run_additional_employee_comparison()
    write_csv("bank_calendar_first10.csv", bank["first_10_customers"])
    write_csv("bank_full_log_seed42.csv", bank["customer_log"])
    write_csv("bank_idle.csv", [
        {"Station": station, "Idle Portion": data["idle_portion"],
         "Idle Percentage": data["idle_percentage"]}
        for station, data in bank["employee_performance"].items()
    ])
    write_csv("bank_distributions.csv", [
        {"Distribution": "Inter-arrival", **row} for row in BankDistributions(seed=SEED).inter_arrival_cdf
    ] + [
        {"Distribution": "Customer type", **row} for row in BankDistributions(seed=SEED).customer_type_cdf
    ] + [
        {"Distribution": distribution_name, **row}
        for distribution_name, station in (("Teller service", "drive_in"),
                                           ("CSE service", "customer_service"))
        for row in BankServiceProcess(seed=SEED).get_cdf_table(station)
    ])
    write_csv("bank_performance.csv", [
        {"Measure": name, "Single Run": value,
         "Replication Mean": bank_rep["aggregated"].get(name, {}).get("mean", ""),
         "95% CI Margin": bank_rep["aggregated"].get(name, {}).get("ci95", "")}
        for name, value in [
            ("Average waiting time, all customers", bank["avg_waiting_time_all"]),
            ("Average wait, drive-in", bank["avg_waiting_time_per_queue"]["drive_in"]),
            ("Average wait, inside teller", bank["avg_waiting_time_per_queue"]["inside_teller"]),
            ("Average wait, customer service", bank["avg_waiting_time_per_queue"]["customer_service"]),
            ("P(wait), drive-in", bank["prob_wait_per_queue"]["drive_in"]),
            ("P(wait), inside teller", bank["prob_wait_per_queue"]["inside_teller"]),
            ("P(wait), customer service", bank["prob_wait_per_queue"]["customer_service"]),
        ]
    ])
    write_csv("bank_employee_comparison.csv", [
        {"Scenario": name,
         "Average Wait (min)": data["avg_waiting_time_all"],
         "Wait 95% CI (min)": data.get("wait_ci95", ""),
         "Reduction (min)": data.get("waiting_time_reduction", 0),
         "Reduction 95% CI (min)": data.get("reduction_ci95", ""),
         "Drive-in Wait (min)": data["avg_waiting_time_per_queue"]["drive_in"],
         "Inside Wait (min)": data["avg_waiting_time_per_queue"]["inside_teller"],
         "CSE Wait (min)": data["avg_waiting_time_per_queue"]["customer_service"]}
        for name, data in bank_extra.items() if isinstance(data, dict)
    ])
    save_dashboard(bank_charts(bank, bank_extra, bank_rep), ASSET_DIR / "bank_results.png")

    car = run_simulation(days=RUN_LENGTH, review_period=3, seed=SEED)
    car_rep = run_car_replications(days=RUN_LENGTH, review_period=3,
                                   replications=REPLICATIONS, seed=SEED)
    sweep, best = run_experiments(days=RUN_LENGTH, review_periods=list(range(1, 21)),
                                  repetitions=REPLICATIONS, seed=SEED)
    write_csv("car_calendar_first10.csv", car["records"][:10])
    write_csv("car_full_log_seed42.csv", car["records"])
    demand, lead = get_distribution_tables()
    write_csv("car_distributions.csv", [
        {"Distribution": "Demand", **row} for row in demand
    ] + [{"Distribution": "Lead time", **row} for row in lead])
    write_csv("car_n_sweep.csv", sweep)
    write_csv("car_performance_seed42.csv", [
        {"Measure": name, "Value": value}
        for name, value in car["statistics"].items()
    ])
    save_dashboard(car_charts(car, sweep, car_rep), ASSET_DIR / "car_results.png")
    print(f"Exported report assets to {ASSET_DIR}; best N={best['Review Period N']}.")
    return {"bank": bank, "bank_rep": bank_rep, "bank_extra": bank_extra,
            "car": car, "car_rep": car_rep, "car_sweep": sweep, "car_best": best}


if __name__ == "__main__":
    main()
