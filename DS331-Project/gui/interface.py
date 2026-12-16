"""Tkinter main menu and problem windows."""

import csv
import secrets
import queue
import threading
import tkinter as tk
from tkinter import ttk, messagebox, filedialog
from pathlib import Path
from typing import Dict, List, Optional

from problem_i.bank_controller import BankSimulationController
from problem_i.bank_experiments import BankExperiments, run_bank_replications
from problem_i.distributions import BankDistributions
from problem_i.service_process import BankServiceProcess
from problem_ii.dealer_controller import (
    run_simulation,
    run_car_replications,
    run_experiments,
    get_first_10_days,
)
from problem_ii.distributions import get_distribution_tables
from gui.graphs import draw_canvas_chart


def _inside_95_ci(mean: float, margin: float, target: float) -> bool:
    return mean - margin <= target <= mean + margin


def _resolve_seed(value: str, *, first_run: bool) -> int:
    """Use the selected initial seed once, then generate fresh seeds."""
    if first_run:
        return int(value.strip())
    return secrets.randbits(32)


class TableTab(ttk.Frame):
    """Reusable scrollable table tab."""

    def __init__(self, parent: tk.Widget) -> None:
        super().__init__(parent)
        self.tree = ttk.Treeview(self, show="headings")
        self.tree.tag_configure("best", background="#d9ead3")
        yscroll = ttk.Scrollbar(self, orient="vertical", command=self.tree.yview)
        xscroll = ttk.Scrollbar(self, orient="horizontal", command=self.tree.xview)
        self.tree.configure(yscrollcommand=yscroll.set, xscrollcommand=xscroll.set)
        self.tree.grid(row=0, column=0, sticky="nsew")
        yscroll.grid(row=0, column=1, sticky="ns")
        xscroll.grid(row=1, column=0, sticky="ew")
        self.columnconfigure(0, weight=1)
        self.rowconfigure(0, weight=1)

    def set_rows(self, rows: List[Dict], columns: Optional[List[str]] = None) -> None:
        """Replace table contents."""
        for item in self.tree.get_children():
            self.tree.delete(item)
        # Rows may come from multiple distributions with different value columns.
        # Preserve every field so the lead-time values are not silently dropped.
        headers = columns or list(dict.fromkeys(
            key for row in rows for key in row.keys()
        ))
        self.tree["columns"] = headers
        for header in headers:
            self.tree.heading(header, text=header)
            longest = max([len(str(header))] + [
                len(str(row.get(header, ""))) for row in rows
            ])
            # Keep distribution names readable without forcing all tables wide.
            width = min(280, max(90, (longest + 2) * 9))
            self.tree.column(header, width=width, minwidth=80, anchor="w")
        for row in rows:
            tag = ("best",) if row.get("Recommendation") == "BEST" else ()
            self.tree.insert("", "end", values=[row.get(header, "") for header in headers], tags=tag)


class ProblemWindow(tk.Toplevel):
    """Base window for a problem with tabs and export support."""

    def __init__(self, parent: tk.Widget, title: str, problem: str) -> None:
        super().__init__(parent)
        self.title(title)
        self.geometry("1100x760")
        self.problem = problem
        self.result = None
        self.has_run = False

        controls = ttk.Frame(self)
        controls.pack(fill="x", padx=8, pady=6)

        ttk.Label(controls, text="Run length").grid(row=0, column=0)
        self.run_length = ttk.Entry(controls, width=10)
        self.run_length.insert(0, "1000")
        self.run_length.grid(row=0, column=1, padx=4)

        ttk.Label(controls, text="Replications").grid(row=0, column=2)
        self.replications = ttk.Entry(controls, width=10)
        self.replications.insert(0, "100")
        self.replications.grid(row=0, column=3, padx=4)

        ttk.Label(controls, text="Seed").grid(row=0, column=4)
        self.seed = ttk.Entry(controls, width=10)
        self.seed.insert(0, "42")
        self.seed.grid(row=0, column=5, padx=4)

        if problem == "bank":
            ttk.Label(controls, text="Queue capacity").grid(row=0, column=6)
            self.capacity = ttk.Entry(controls, width=8)
            self.capacity.insert(0, "2")
            self.capacity.grid(row=0, column=7, padx=4)
            self.extra_control = None
        else:
            ttk.Label(controls, text="Review N").grid(row=0, column=6)
            self.review_n = ttk.Entry(controls, width=8)
            self.review_n.insert(0, "3")
            self.review_n.grid(row=0, column=7, padx=4)
            ttk.Label(controls, text="N range").grid(row=0, column=8)
            self.n_range = ttk.Entry(controls, width=10)
            self.n_range.insert(0, "1-20")
            self.n_range.grid(row=0, column=9, padx=4)

        ttk.Button(controls, text="Run", command=self.start_run).grid(row=0, column=10, padx=6)
        ttk.Button(controls, text="Export", command=self.export).grid(row=0, column=11, padx=6)

        self.progress = ttk.Progressbar(controls, mode="indeterminate")
        self.progress.grid(row=1, column=0, columnspan=12, sticky="ew", pady=4)

        self.notebook = ttk.Notebook(self)
        self.notebook.pack(fill="both", expand=True)
        tab_names = (
            ["Distributions", "Calendar", "Performance", "Validation",
             "Extra Employee" if problem == "bank" else "Review-Period Search",
             "Charts", "Full Log"]
            if problem == "bank"
            else ["Distributions", "Calendar", "Performance", "Validation",
                  "Review-Period Search", "Charts", "Full Log"]
        )
        self.tabs = {name: ttk.Frame(self.notebook) for name in tab_names}
        for name, tab in self.tabs.items():
            self.notebook.add(tab, text=name)

        self.table_tabs = {}
        for name in tab_names:
            if name not in ("Charts",):
                table = TableTab(self.tabs[name])
                table.pack(fill="both", expand=True)
                self.table_tabs[name] = table

        self.status = tk.StringVar(value="Ready")
        ttk.Label(self, textvariable=self.status, anchor="w").pack(fill="x", padx=8, pady=4)
        self.worker_queue = queue.Queue()
        self.after(100, self._check_worker)

    def start_run(self) -> None:
        try:
            run_length = int(self.run_length.get())
            replications = int(self.replications.get())
            if run_length <= 0 or replications <= 0:
                raise ValueError("Run length and replications must be positive.")
            config = {"queue_capacity": 2, "review_n": 3, "n_values": list(range(1, 21))}
            if self.problem == "bank":
                config["queue_capacity"] = int(self.capacity.get())
                if config["queue_capacity"] < 0:
                    raise ValueError("Queue capacity cannot be negative.")
            else:
                config["review_n"] = int(self.review_n.get())
                start, end = (int(part) for part in self.n_range.get().split("-", 1))
                if config["review_n"] <= 0:
                    raise ValueError("Review N must be positive.")
                if start <= 0 or end < start:
                    raise ValueError("N range must be positive and ordered.")
                config["n_values"] = list(range(start, end + 1))
        except ValueError as exc:
            messagebox.showerror("Invalid input", str(exc))
            return
        try:
            seed = _resolve_seed(self.seed.get(), first_run=not self.has_run)
        except ValueError:
            messagebox.showerror("Invalid input", "Enter an integer seed for the first run.")
            return
        self.has_run = True
        self.seed.delete(0, "end")
        self.seed.insert(0, str(seed))
        self.progress.start(10)
        self.status.set("Running simulation...")
        threading.Thread(
            target=self._run_worker,
            args=(run_length, replications, seed, config),
            daemon=True,
        ).start()

    def _run_worker(self, run_length: int, replications: int, seed: int,
                    config: dict) -> None:
        try:
            if self.problem == "bank":
                queue_capacity = config["queue_capacity"]
                single = BankSimulationController(
                    num_customers=run_length, seed=seed,
                    queue_capacity=queue_capacity,
                ).run()
                rep = run_bank_replications(
                    num_customers=run_length,
                    replications=replications,
                    seed=seed,
                    queue_capacity=queue_capacity,
                )
                extra = BankExperiments(
                    num_customers=run_length, seed=seed,
                    replications=replications,
                    queue_capacity=queue_capacity,
                ).run_additional_employee_comparison()
                payload = {"single": single, "rep": rep, "extra": extra, "seed": seed}
            else:
                review_n = config["review_n"]
                single_result = run_simulation(
                    days=run_length, review_period=review_n, seed=seed
                )
                rep = run_car_replications(
                    days=run_length,
                    review_period=review_n,
                    replications=replications,
                    seed=seed,
                )
                sweep, best = run_experiments(
                    days=run_length,
                    review_periods=config["n_values"],
                    repetitions=replications,
                    seed=seed,
                )
                payload = {
                    "single": single_result,
                    "rep": rep,
                    "sweep": sweep,
                    "best": best,
                    "first10": get_first_10_days(single_result),
                    "seed": seed,
                }
            self.worker_queue.put(("ok", payload))
        except Exception as exc:
            self.worker_queue.put(("error", str(exc)))

    def _check_worker(self) -> None:
        try:
            status, payload = self.worker_queue.get_nowait()
        except queue.Empty:
            self.after(100, self._check_worker)
            return
        self.progress.stop()
        if status == "error":
            self.status.set("Error")
            messagebox.showerror("Simulation error", str(payload))
        else:
            self.result = payload
            self.status.set(f"Completed (seed {payload['seed']})")
            self._populate(payload)
        self.after(100, self._check_worker)

    def _populate(self, payload: dict) -> None:
        if self.problem == "bank":
            self._populate_bank(payload)
        else:
            self._populate_car(payload)

    def _populate_bank(self, payload: dict) -> None:
        single = payload["single"]
        dist_rows = []
        dist = BankDistributions(seed=42)
        for row in dist.inter_arrival_cdf:
            dist_rows.append({"Distribution": "Inter-arrival", "Value": row["value"],
                              "Probability": row["prob"], "CDF": row["cdf"],
                              "Low": row["low"], "High": row["high"]})
        dist_rows += [{"Distribution": "Customer type", "Value": row["value"],
                       "Probability": row["prob"], "CDF": row["cdf"],
                       "Low": row["low"], "High": row["high"]}
                      for row in dist.customer_type_cdf]
        for station in ("drive_in", "inside_teller", "customer_service"):
            for row in BankServiceProcess(seed=42).get_cdf_table(station):
                dist_rows.append({"Distribution": station, "Value": row["value"],
                                  "Probability": row["prob"], "CDF": row["cdf"],
                                  "Low": row["low"], "High": row["high"]})
        dist_rows.extend([
            {"Distribution": "Theoretical mean", "Value": "Inter-arrival (min)", "Mean": 1.8},
            {"Distribution": "Theoretical mean", "Value": "Teller service (min)", "Mean": 3.3},
            {"Distribution": "Theoretical mean", "Value": "CSE service (min)", "Mean": 6.2},
        ])
        self.table_tabs["Distributions"].set_rows(
            dist_rows, ["Distribution", "Value", "Probability", "CDF", "Low", "High", "Mean"]
        )
        self.table_tabs["Calendar"].set_rows(single["first_10_customers"])
        rep_metrics = payload["rep"]["aggregated"]
        perf_rows = []
        perf_rows.append({"Measure": "Seed used", "Single Run": payload["seed"]})
        measures = [
            ("Average waiting time, all customers", single["avg_waiting_time_all"]),
            ("Average wait, drive-in", single["avg_waiting_time_per_queue"]["drive_in"]),
            ("Average wait, inside teller", single["avg_waiting_time_per_queue"]["inside_teller"]),
            ("Average wait, customer service", single["avg_waiting_time_per_queue"]["customer_service"]),
            ("P(wait), drive-in", single["prob_wait_per_queue"]["drive_in"]),
            ("P(wait), inside teller", single["prob_wait_per_queue"]["inside_teller"]),
            ("P(wait), customer service", single["prob_wait_per_queue"]["customer_service"]),
            ("Maximum queue, drive-in", single["max_queue_length"]["drive_in"]),
            ("Maximum queue, inside teller", single["max_queue_length"]["inside_teller"]),
            ("Maximum queue, customer service", single["max_queue_length"]["customer_service"]),
            ("Average teller service time", single["average_service_time_by_customer_type"]["cash_teller"]),
            ("Average account service time", single["average_service_time_by_customer_type"]["account_customer_service"]),
            ("Experimental inter-arrival time", single["inter_arrival_comparison"]["experimental_avg_iat"]),
        ]
        for station in ("drive_in", "inside_teller", "customer_service"):
            measures.append((f"Idle portion, {station}", single["employee_performance"][station]["idle_portion"]))
        for label, value in measures:
            aggregate = rep_metrics[label]
            perf_rows.append({"Measure": label, "Single Run": value,
                              "Replication Mean": aggregate["mean"],
                              "95% CI": aggregate["ci95"]})
        for station in ("drive_in", "inside_teller", "customer_service"):
            employee = single["employee_performance"][station]
            perf_rows.extend([
                {"Measure": f"Maximum waiting time, {station}", "Seed 42 run": single["bonus_max_waiting_time"][station]},
                {"Measure": f"Average time-weighted queue length, {station}", "Seed 42 run": single["bonus_avg_queue_length"][station]},
                {"Measure": f"Employee utilization, {station}", "Seed 42 run": employee["utilization_percentage"]},
            ])
        for station, value in single["average_service_time_per_station"].items():
            comparison = single["service_time_comparison"][station]
            perf_rows.append({"Measure": f"Service {station}", "Single Run": value,
                              "Theoretical": comparison["theoretical_average"],
                              "Experimental": comparison["experimental_average"]})
        self.table_tabs["Performance"].set_rows(perf_rows)
        iat = single["inter_arrival_comparison"]
        iat_agg = rep_metrics["Experimental inter-arrival time"]
        val_rows = [
            {"Question": "IAT mean matches?", "Theoretical": iat["theoretical_avg_iat"],
             "Replication Mean": iat_agg["mean"], "95% CI": iat_agg["ci95"],
             "Verdict": "YES" if _inside_95_ci(iat_agg["mean"], iat_agg["ci95"], iat["theoretical_avg_iat"]) else "NO"},
        ]
        station_metric_names = {
            "drive_in": "drive-in",
            "inside_teller": "inside teller",
            "customer_service": "customer service",
        }
        for station in ("drive_in", "inside_teller", "customer_service"):
            comparison = single["service_time_comparison"][station]
            aggregate = rep_metrics[f"Average service time, {station_metric_names[station]}"]
            val_rows.append({"Question": f"{station} service matches",
                             "Theoretical": comparison["theoretical_average"],
                             "Replication Mean": aggregate["mean"], "95% CI": aggregate["ci95"],
                             "Verdict": "YES" if _inside_95_ci(aggregate["mean"], aggregate["ci95"], comparison["theoretical_average"]) else "NO"})
        self.table_tabs["Validation"].set_rows(val_rows)
        extra = payload["extra"]
        best_employee = extra["best_employee_to_add"]
        extra_rows = [{"Scenario": name, "Average Waiting (min)": data["avg_waiting_time_all"],
                       "95% CI": data.get("wait_ci95", 0),
                       "Reduction": data.get("waiting_time_reduction", 0),
                       "Recommendation": "BEST" if name == best_employee else ""}
                      for name, data in extra.items() if isinstance(data, dict)]
        self.table_tabs["Extra Employee"].set_rows(extra_rows)
        self.table_tabs["Full Log"].set_rows(single["customer_log"])
        self._draw_bank_charts(single, extra)

    def _draw_bank_charts(self, single: dict, extra: dict) -> None:
        chart_tab = self.tabs["Charts"]
        for widget in chart_tab.winfo_children():
            widget.destroy()
        waits = single["avg_waiting_time_per_queue"]
        idle = single["employee_performance"]
        names = ["Baseline", "+ Drive-in", "+ Inside", "+ CSE"]
        scenario_keys = ["baseline", "extra_drive_in_teller", "extra_inside_teller",
                         "extra_customer_service"]
        service = single["service_time_comparison"]
        charts = [
            {"title": "Average waiting time", "type": "bar", "labels": ["Drive-in", "Inside", "CSE", "All"],
             "series": [{"name": "Minutes", "values": [waits["drive_in"], waits["inside_teller"], waits["customer_service"], single["avg_waiting_time_all"]]}], "ylabel": "Minutes"},
            {"title": "Maximum waiting queue", "type": "bar", "labels": ["Drive-in", "Inside", "CSE"],
             "series": [{"name": "Customers", "values": list(single["max_queue_length"].values())}], "ylabel": "Customers"},
            {"title": "Probability of waiting", "type": "bar", "labels": ["Drive-in", "Inside", "CSE"],
             "series": [{"name": "Probability", "values": list(single["prob_wait_per_queue"].values())}], "ylabel": "Probability"},
            {"title": "Employee idle portion", "type": "bar", "labels": ["Drive-in", "Inside", "CSE"],
             "series": [{"name": "Idle portion", "values": [idle[s]["idle_portion"] for s in ("drive_in", "inside_teller", "customer_service")]}], "ylabel": "Share of run"},
            {"title": "Added employee comparison", "type": "bar", "labels": names,
             "series": [{"name": "Average wait (min)", "values": [extra[k]["avg_waiting_time_all"] for k in scenario_keys]}], "ylabel": "Minutes"},
            {"title": "Theoretical and experimental service means", "type": "bar", "labels": ["Teller", "CSE"],
             "series": [{"name": "Theoretical", "values": [service["drive_in"]["theoretical_average"], service["customer_service"]["theoretical_average"]]},
                        {"name": "Experimental", "values": [service["all_tellers_combined"]["experimental_average"], service["customer_service"]["experimental_average"]]}], "ylabel": "Minutes"},
        ]
        for index, chart in enumerate(charts):
            canvas = tk.Canvas(chart_tab, background="white", highlightthickness=0)
            canvas.grid(row=index // 2, column=index % 2, sticky="nsew", padx=4, pady=4)
            chart_tab.rowconfigure(index // 2, weight=1)
            chart_tab.columnconfigure(index % 2, weight=1)
            canvas.bind("<Configure>", lambda _event, target=canvas, spec=chart: draw_canvas_chart(target, spec))
            draw_canvas_chart(canvas, chart)

    def _populate_car(self, payload: dict) -> None:
        demand, lead = get_distribution_tables()
        dist_rows = [{"Distribution": "Demand", **row} for row in demand]
        dist_rows += [{"Distribution": "Lead Time", **row} for row in lead]
        dist_rows.extend([
            {"Distribution": "Theoretical mean", "Demand": "Cars per day", "Mean": 1.36},
            {"Distribution": "Theoretical mean", "Lead Time": "Days", "Mean": 1.85},
        ])
        self.table_tabs["Distributions"].set_rows(
            dist_rows, ["Distribution", "Demand", "Lead Time", "Probability", "CDF", "Mean"]
        )
        result = payload["single"]
        self.table_tabs["Calendar"].set_rows(payload["first10"])
        stats = result["statistics"]
        perf_rows = [{"Measure": name, "Single Run": stats[name],
                      "Rep Mean": payload["rep"]["aggregated"].get(name, {}).get("mean", "") ,
                      "95% CI": payload["rep"]["aggregated"].get(name, {}).get("ci95", "")}
                     for name in ("Average Ending Showroom", "Average Ending Inventory",
                                  "Shortage Days", "Average Net Profit")]
        perf_rows.insert(0, {"Measure": "Seed used", "Single Run": payload["seed"]})
        bonus_metrics = ("Total Lost Sales", "Total Cars Sold", "Total Orders",
                         "Total Cars Ordered", "Total Holding Cost", "Total Ordering Cost")
        perf_rows.extend({"Measure": name, "Single Run": stats[name]} for name in bonus_metrics)
        self.table_tabs["Performance"].set_rows(perf_rows)
        car_agg = payload["rep"]["aggregated"]
        demand_agg = car_agg["Experimental Average Demand"]
        lead_agg = car_agg["Experimental Average Lead Time"]
        val_rows = [
            {"Question": "Demand mean matches?", "Theoretical": stats["Theoretical Average Demand"],
             "Replication Mean": demand_agg["mean"], "95% CI": demand_agg["ci95"],
             "Verdict": "YES" if _inside_95_ci(demand_agg["mean"], demand_agg["ci95"], stats["Theoretical Average Demand"]) else "NO"},
            {"Question": "Lead-time mean matches?", "Theoretical": stats["Theoretical Average Lead Time"],
             "Replication Mean": lead_agg["mean"], "95% CI": lead_agg["ci95"],
             "Verdict": "YES" if _inside_95_ci(lead_agg["mean"], lead_agg["ci95"], stats["Theoretical Average Lead Time"]) else "NO"},
        ]
        self.table_tabs["Validation"].set_rows(val_rows)
        best_n = payload["best"]["Review Period N"]
        sweep_rows = [{
            "Review Period N": row["Review Period N"],
            "Average Net Profit (LE/day)": round(row["Average Net Profit"], 2),
            "95% CI": round(row["Profit 95% CI"], 2),
            "Average Shortage Days": round(row["Average Shortage Days"], 2),
            "Recommendation": "BEST" if row["Review Period N"] == best_n else "",
        } for row in payload["sweep"]]
        self.table_tabs["Review-Period Search"].set_rows(sweep_rows)
        self.table_tabs["Full Log"].set_rows(result["records"])
        self._draw_car_charts(result, payload["sweep"])

    def _draw_car_charts(self, result: dict, sweep: List[Dict]) -> None:
        chart_tab = self.tabs["Charts"]
        for widget in chart_tab.winfo_children():
            widget.destroy()
        records = result["records"]
        stats = result["statistics"]
        stock = records[:min(100, len(records))]
        ns = [row["Review Period N"] for row in sweep]
        charts = [
            {"title": "Ending stock (first 100 days)", "type": "line", "labels": [r["Day"] for r in stock],
             "series": [{"name": "Showroom", "values": [r["Ending Showroom"] for r in stock]},
                        {"name": "Inventory", "values": [r["Ending Inventory"] for r in stock]}], "ylabel": "Cars", "xlabel": "Day"},
            {"title": "Average ending stock", "type": "bar", "labels": ["Showroom", "Inventory"],
             "series": [{"name": "Cars/day", "values": [stats["Average Ending Showroom"], stats["Average Ending Inventory"]]}], "ylabel": "Cars"},
            {"title": "Demand mean validation", "type": "bar", "labels": ["Demand/day"],
             "series": [{"name": "Theoretical", "values": [stats["Theoretical Average Demand"]]},
                        {"name": "Experimental", "values": [stats["Experimental Average Demand"]]}], "ylabel": "Cars/day"},
            {"title": "Lead-time mean validation", "type": "bar", "labels": ["Lead time"],
             "series": [{"name": "Theoretical", "values": [stats["Theoretical Average Lead Time"]]},
                        {"name": "Experimental", "values": [stats["Experimental Average Lead Time"]]}], "ylabel": "Days"},
            {"title": "Net profit by review period", "type": "line", "labels": ns,
             "series": [{"name": "LE/day", "values": [r["Average Net Profit"] for r in sweep]}], "ylabel": "LE/day", "xlabel": "Review N"},
            {"title": "Shortage days by review period", "type": "line", "labels": ns,
             "series": [{"name": "Days/run", "values": [r["Average Shortage Days"] for r in sweep]}], "ylabel": "Days", "xlabel": "Review N"},
        ]
        for index, chart in enumerate(charts):
            canvas = tk.Canvas(chart_tab, background="white", highlightthickness=0)
            canvas.grid(row=index // 2, column=index % 2, sticky="nsew", padx=4, pady=4)
            chart_tab.rowconfigure(index // 2, weight=1)
            chart_tab.columnconfigure(index % 2, weight=1)
            canvas.bind("<Configure>", lambda _event, target=canvas, spec=chart: draw_canvas_chart(target, spec))
            draw_canvas_chart(canvas, chart)

    def export(self) -> None:
        if self.result is None:
            messagebox.showinfo("Export", "Run the simulation before exporting.")
            return
        folder = filedialog.askdirectory(title="Choose export folder")
        if not folder:
            return
        target = Path(folder)
        target.mkdir(parents=True, exist_ok=True)
        for name, table in self.table_tabs.items():
            headers = table.tree["columns"]
            if not headers:
                continue
            with (target / f"{self.problem}_{name.lower().replace(' ', '_')}.csv").open(
                "w", newline="", encoding="utf-8"
            ) as handle:
                writer = csv.writer(handle)
                writer.writerow(headers)
                writer.writerows(
                    table.tree.item(item)["values"] for item in table.tree.get_children()
                )
        self.status.set(f"Exported CSV tables to {target}")


def launch_app() -> None:
    """Launch the main menu."""
    root = tk.Tk()
    root.title("DS331 System Modeling and Simulation")
    root.geometry("520x320")
    frame = ttk.Frame(root, padding=30)
    frame.pack(fill="both", expand=True)
    ttk.Label(frame, text="DS331 Term Project", font=("Segoe UI", 18)).pack(pady=12)
    ttk.Button(frame, text="Problem I – Bank Multi-Channel Queue",
               command=lambda: ProblemWindow(root, "Problem I – Bank", "bank")).pack(fill="x", pady=8)
    ttk.Button(frame, text="Problem II – Car Dealer",
               command=lambda: ProblemWindow(root, "Problem II – Car Dealer", "car")).pack(fill="x", pady=8)
    ttk.Button(frame, text="Exit", command=root.destroy).pack(fill="x", pady=8)
    root.mainloop()

if __name__ == "__main__":
    launch_app()
