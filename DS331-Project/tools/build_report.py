"""Build the final DS331 Word and PDF reports from exported simulation results."""

import sys
import hashlib
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))
sys.path.insert(0, str(ROOT / "tools"))

from docx import Document
from docx.enum.section import WD_ORIENT, WD_SECTION
from docx.enum.text import WD_ALIGN_PARAGRAPH
from docx.shared import Inches, Pt, RGBColor
from docx.oxml import OxmlElement
from docx.oxml.ns import qn
# This runtime's OpenSSL-backed md5 wrapper rejects ReportLab's optional
# `usedforsecurity` keyword. PDF hashes here are metadata identifiers only.
_original_md5 = hashlib.md5
hashlib.md5 = lambda data=b"", **kwargs: _original_md5(data)
from reportlab.lib import colors
from reportlab.lib.enums import TA_CENTER
from reportlab.lib.pagesizes import A4, landscape
from reportlab.lib.styles import ParagraphStyle, getSampleStyleSheet
from reportlab.lib.units import inch
from reportlab.platypus import (BaseDocTemplate, Frame, Image, PageBreak,
                                PageTemplate, Paragraph, Spacer, Table,
                                TableStyle, NextPageTemplate, KeepTogether)
from reportlab.platypus.tableofcontents import TableOfContents

from export_results import main as export_results

REPORT_DIR = ROOT / "report"
ASSETS = REPORT_DIR / "assets"
OUTPUT_DOCX = REPORT_DIR / "DS331_Report.docx"
OUTPUT_PDF = REPORT_DIR / "DS331_Report.pdf"
MEMBERS = [
    ("Nada Essam Hamed Hamed", "20242371", "Member 1"),
    ("Sama Nabil Abd Elsamed", "20240249", "Member 2"),
    ("Tasneem Hesham Ibrahim", "20240130", "Member 3"),
    ("Salma Mohammed Zakria", "20240239", "Member 4"),
    ("Mahmoud Ahmed Mohamed", "20240547", "Member 5"),
]


def fmt(value, digits=3):
    """Format numeric results without changing the stored simulation values."""
    if isinstance(value, float):
        return f"{value:,.{digits}f}"
    if isinstance(value, int) and not isinstance(value, bool):
        return f"{value:,}"
    return str(value)


def ci_cell(aggregate):
    """Format a replication mean with its 95 percent margin."""
    return f"{fmt(aggregate['mean'])} +/- {fmt(aggregate['ci95'])}"


def within_ci(aggregate, theoretical):
    """Whether the replication 95% confidence interval contains the theory."""
    return abs(aggregate["mean"] - theoretical) <= aggregate["ci95"]


def row(label, single, aggregate=None, unit=""):
    return [label, f"{fmt(single)}{unit}", ci_cell(aggregate) if aggregate else ""]


def add_heading(blocks, text, level=1):
    blocks.append(("heading", level, text))


def add_table(blocks, headers, rows):
    blocks.append(("table", headers, [[str(value) for value in item] for item in rows]))


def build_content(results):
    """Create one shared, data-backed content sequence for DOCX and PDF."""
    bank, bank_rep = results["bank"], results["bank_rep"]
    extra, car, car_rep = results["bank_extra"], results["car"], results["car_rep"]
    sweep, best = results["car_sweep"], results["car_best"]
    bstats, cstats = bank["statistics"] if "statistics" in bank else bank, car["statistics"]
    blocks = []

    add_heading(blocks, "Problem I – Bank Multi-Channel Queue", 1)
    add_heading(blocks, "Part 1 – Problem Formulation and Objectives", 2)
    blocks.append(("paragraph", "The model represents customers arriving for account-related service or cash deposit/withdrawal service. Account customers join the customer service employee (CSE) queue. Cash customers use the drive-in teller while its two waiting spaces are available; otherwise, they go inside to the teller. The objectives are to estimate service, waiting, queue, waiting-probability, and idle-time measures, validate the input means, and select the most effective one-employee addition."))
    add_heading(blocks, "Part 2 – System Components and Analysis", 2)
    blocks.append(("paragraph", "Entities are customers. Resources are one drive-in teller, one inside teller, and one CSE. The drive-in waiting queue holds at most two cars; inside-teller and CSE queues have unlimited capacity. Events are arrival, service start, and service completion. State variables include queue contents, server availability, and each customer's arrival, service, and departure times. Customers are handled FCFS within their assigned queue."))
    blocks.append(("paragraph", "Event logic: on each arrival, first start any waiting customer whose server has become free. A queued customer's start time is max(queue-entry time, that server's free time); the time at which the simulation loop notices the event does not postpone it. Then route the arriving customer, start service immediately if a server is free, or enqueue them. After all arrivals, drain each queue in FCFS order at the earliest available server. Service time is sampled when service is scheduled, and completion time is start time plus service time."))
    add_heading(blocks, "Cumulative Distribution Tables", 3)
    dist_rows = []
    from problem_i.distributions import BankDistributions
    from problem_i.service_process import BankServiceProcess
    bank_dist = BankDistributions(seed=42)
    for name, table in (("Inter-arrival (min)", bank_dist.inter_arrival_cdf),
                        ("Customer type", bank_dist.customer_type_cdf)):
        for item in table:
            dist_rows.append([name, item["value"], fmt(item["prob"], 2), fmt(item["cdf"], 2),
                              f"{item['low']:.2f} <= R < {item['high']:.2f}"])
    service = BankServiceProcess(seed=42)
    for title, station in (("Teller (min)", "drive_in"), ("CSE (min)", "customer_service")):
        for item in service.get_cdf_table(station):
            dist_rows.append([title, item["value"], fmt(item["prob"], 2), fmt(item["cdf"], 2),
                              f"{item['low']:.2f} <= R < {item['high']:.2f}"])
    add_table(blocks, ["Distribution", "Value", "Probability", "CDF", "Random-number interval"], dist_rows)
    blocks.append(("paragraph", "Theoretical means: inter-arrival time = 1.80 minutes; teller service = 3.30 minutes; CSE service = 6.20 minutes."))
    blocks.append(("orientation", "landscape"))
    add_heading(blocks, "Calendar Table – First 10 Customers", 3)
    bank_calendar = bank["first_10_customers"]
    bank_columns = ["Customer ID", "Rand (IAT)", "IAT", "Arrival Time", "Rand (Type)",
                    "Service Type", "Routed Station", "Rand (Service)", "Service Time",
                    "Service Start", "Completion Time", "Waiting Time"]
    add_table(blocks, bank_columns, [["" if r.get(col) is None else r.get(col, "")
                                     for col in bank_columns] for r in bank_calendar])
    customer3 = next((r for r in bank_calendar if r.get("Customer ID") == 3), None)
    if customer3:
        blocks.append(("paragraph", f"Manual timing check: customer 3 arrives at {fmt(customer3['Arrival Time'])} minutes and joins the {customer3['Routed Station']} queue. That server becomes free at minute 8, so service begins at max(2, 8) = 8 and the customer's wait is 8 - 2 = 6 minutes. The event may be processed later in the arrival loop, but service still starts at minute 8."))
    blocks.append(("orientation", "portrait"))

    add_heading(blocks, "Part 3 – Experimental Design Parameters", 2)
    add_table(blocks, ["Parameter", "Value", "Justification"], [
        ["Customers per run", "1,000", "Long enough for input and performance averages while remaining fast to run."],
        ["Independent replications", "100", "Provides replication means and approximate 95% confidence intervals."],
        ["Seed", "42; replication i uses 42+i", "Makes the runs reproducible."],
        ["Drive-in waiting capacity", "2 cars", "Matches the assignment; the car being served is not counted as waiting."],
        ["Scenario comparison", "Common seed set", "Pairs baseline and staffing alternatives on the same arrival/type streams."],
    ])
    blocks.append(("paragraph", "The account-service arrival rate is 0.30 / 1.80 = 0.1667 customers per minute. With mean CSE service time 6.20 minutes, offered load is 0.1667 × 6.20 = 1.03, above one employee's capacity. The CSE queue is therefore overloaded and its waiting time depends on the finite run length."))

    add_heading(blocks, "Part 4 – Results Analysis", 2)
    add_heading(blocks, "Q1 – Average Service Time by Customer Type", 3)
    by_type = bank["average_service_time_by_customer_type"]
    add_table(blocks, ["Customer type", "Theoretical mean (min)", "Seed 42 run mean (min)"], [
        ["Cash / teller", "3.300", fmt(by_type["cash_teller"])],
        ["Account / CSE", "6.200", fmt(by_type["account_customer_service"])],
    ])
    blocks.append(("paragraph", f"In the seed-42 run, cash customers averaged {fmt(by_type['cash_teller'])} minutes and account customers {fmt(by_type['account_customer_service'])} minutes. These single-run estimates are distinct from the 100-replication validation in Q6. The bank dashboard's ‘Average service time by customer type’ panel compares observed and theoretical means."))
    add_heading(blocks, "Q2 – Average Waiting Time", 3)
    wait_rows = []
    for label, key in (("Drive-in queue", "Average wait, drive-in"),
                       ("Inside-teller queue", "Average wait, inside teller"),
                       ("CSE queue", "Average wait, customer service"),
                       ("All customers", "Average waiting time, all customers")):
        aggregate = bank_rep["aggregated"][key]
        single_value = (bank["avg_waiting_time_all"] if label == "All customers"
                        else bank["avg_waiting_time_per_queue"][{"Drive-in queue":"drive_in", "Inside-teller queue":"inside_teller", "CSE queue":"customer_service"}[label]])
        wait_rows.append([label, fmt(single_value), ci_cell(aggregate)])
    add_table(blocks, ["Queue", "Seed 42 run (min)", "Replication mean +/- 95% CI (min)"], wait_rows)
    largest_wait = max(((label, bank_rep["aggregated"][key]["mean"])
                        for label, key in (("drive-in", "Average wait, drive-in"),
                                           ("inside-teller", "Average wait, inside teller"),
                                           ("CSE", "Average wait, customer service"))),
                       key=lambda item: item[1])
    blocks.append(("paragraph", f"The replication-average wait is highest at the {largest_wait[0]} queue ({fmt(largest_wait[1])} minutes). Overall waiting averages {fmt(bank_rep['mean_wait'])} minutes per customer, largely reflecting congestion at the overloaded CSE. The ‘Average waiting time by queue’ panel plots these replication means and 95% confidence intervals."))
    add_heading(blocks, "Q3 – Maximum Queue Length", 3)
    add_table(blocks, ["Queue", "Seed 42 run", "Replication mean +/- 95% CI"], [
        [label, bank["max_queue_length"][key], ci_cell(bank_rep["aggregated"][metric])]
        for label, key, metric in (("Drive-in", "drive_in", "Maximum queue, drive-in"),
                                   ("Inside teller", "inside_teller", "Maximum queue, inside teller"),
                                   ("CSE", "customer_service", "Maximum queue, customer service"))
    ])
    blocks.append(("paragraph", f"The drive-in maximum is bounded by its two waiting spaces. The inside-teller maximum averages {fmt(bank_rep['aggregated']['Maximum queue, inside teller']['mean'])} customers and the CSE maximum averages {fmt(bank_rep['aggregated']['Maximum queue, customer service']['mean'])}; the CSE queue builds because its offered load exceeds one. The ‘Maximum queue length’ panel compares the three queues."))
    add_heading(blocks, "Q4 – Probability That a Customer Waits", 3)
    add_table(blocks, ["Queue", "Seed 42 run", "Replication mean +/- 95% CI"], [
        [label, fmt(bank["prob_wait_per_queue"][key], 4), ci_cell(bank_rep["aggregated"][metric])]
        for label, key, metric in (("Drive-in", "drive_in", "P(wait), drive-in"),
                                   ("Inside teller", "inside_teller", "P(wait), inside teller"),
                                   ("CSE", "customer_service", "P(wait), customer service"))
    ])
    blocks.append(("paragraph", f"The probability of waiting is highest at the CSE ({fmt(bank_rep['aggregated']['P(wait), customer service']['mean'], 3)} across replications). The ‘Probability of waiting’ panel shows this pattern. CSE waiting reflects a single employee serving the account-customer stream; the CSE queue itself has unlimited capacity."))
    add_heading(blocks, "Q5 – Employee Idle-Time Portion", 3)
    add_table(blocks, ["Employee", "Seed 42 run", "Replication mean +/- 95% CI"], [
        [label, fmt(bank["employee_performance"][key]["idle_portion"], 4), ci_cell(bank_rep["aggregated"][metric])]
        for label, key, metric in (("Drive-in teller", "drive_in", "Idle portion, drive_in"),
                                   ("Inside teller", "inside_teller", "Idle portion, inside_teller"),
                                   ("CSE", "customer_service", "Idle portion, customer_service"))
    ])
    blocks.append(("paragraph", f"The inside teller has the largest idle portion ({fmt(bank_rep['aggregated']['Idle portion, inside_teller']['mean'], 3)}), while the CSE is busiest with an idle portion of {fmt(bank_rep['aggregated']['Idle portion, customer_service']['mean'], 3)}. The ‘Employee idle portions’ panel compares these staff workloads."))
    add_heading(blocks, "Q6 and Q7 – Service-Time and Inter-arrival Validation", 3)
    station_checks = [
        ("Drive-in teller service (min)", 3.3, bank_rep["aggregated"]["Average service time, drive-in"]),
        ("Inside teller service (min)", 3.3, bank_rep["aggregated"]["Average service time, inside teller"]),
        ("CSE service (min)", 6.2, bank_rep["aggregated"]["Average service time, customer service"]),
    ]
    teller_mean = bank_rep["aggregated"]["Average teller service time"]["mean"]
    account_mean = bank_rep["aggregated"]["Average account service time"]["mean"]
    iat_mean = bank_rep["aggregated"]["Experimental inter-arrival time"]["mean"]
    validation_rows = [[label, fmt(theory), ci_cell(result),
                        "YES" if within_ci(result, theory) else "NO"]
                       for label, theory, result in station_checks]
    validation_rows.append(["Inter-arrival time (min)", "1.800",
                            ci_cell(bank_rep["aggregated"]["Experimental inter-arrival time"]),
                            "YES" if within_ci(bank_rep["aggregated"]["Experimental inter-arrival time"], 1.8) else "NO"])
    add_table(blocks, ["Measure", "Theoretical", "Replication experimental mean +/- 95% CI", "Theory inside CI?"], validation_rows)
    blocks.append(("paragraph", f"The replication averages are {fmt(teller_mean)} minutes for cash/teller service, {fmt(account_mean)} minutes for account/CSE service, and {fmt(iat_mean)} minutes between arrivals. Q6 separates the drive-in and inside teller estimates because each has its own employee. A YES verdict means the theoretical mean falls inside that measure's 95% replication confidence interval. The ‘Service-time validation by employee’ panel shows the three station estimates and intervals."))
    add_heading(blocks, "Q8 – Effect of Adding One Employee", 3)
    comparison_rows = []
    baseline = extra["baseline"]["avg_waiting_time_all"]
    for name, label in (("baseline", "Current system"),
                        ("extra_drive_in_teller", "Add drive-in teller"),
                        ("extra_inside_teller", "Add inside teller"),
                        ("extra_customer_service", "Add CSE")):
        item = extra[name]
        reduction = item.get("waiting_time_reduction", 0)
        comparison_rows.append([label, ci_cell({"mean": item["avg_waiting_time_all"], "ci95": item["wait_ci95"]}),
                                fmt(reduction), fmt(item.get("reduction_ci95", 0)),
                                "BEST" if name == extra["best_employee_to_add"] else ""])
    add_table(blocks, ["Scenario", "Mean all-customer wait +/- 95% CI (min)", "Reduction (min)",
                       "Reduction 95% CI", "Best"], comparison_rows)
    best_label = extra["best_employee_to_add"].replace("extra_", "").replace("_", " ")
    blocks.append(("paragraph", f"Recommendation: {best_label}. Adding a CSE reduces the replication-average overall wait from {fmt(extra['baseline']['avg_waiting_time_all'])} to {fmt(extra['extra_customer_service']['avg_waiting_time_all'])} minutes, a paired reduction of {fmt(extra['extra_customer_service']['waiting_time_reduction'])} minutes. The ‘Additional employee comparison’ panel shows staffing alternatives with 95% confidence intervals. The CSE is the bottleneck because its offered load exceeds one."))
    blocks.append(("image", ASSETS / "bank_results.png", "Bank results dashboard: queues, waiting probabilities, idle portions, staffing, and service means."))
    blocks.append(("pagebreak",))
    add_heading(blocks, "Bank Conclusion", 2)
    blocks.append(("paragraph", f"Across 100 replications, the current system averages {fmt(extra['baseline']['avg_waiting_time_all'])} minutes of waiting per customer. Adding one CSE reduces this to {fmt(extra['extra_customer_service']['avg_waiting_time_all'])} minutes, the largest reduction among the tested additions. This follows from the account stream's offered load above one CSE's capacity. The recommendation is to add a CSE, subject to the modeled arrival rates, service distributions, and finite run horizon."))

    add_heading(blocks, "Problem II – Car Dealer Inventory", 1)
    add_heading(blocks, "Part 1 – Problem Formulation and Objectives", 2)
    blocks.append(("paragraph", "The dealer holds up to five cars in the showroom and ten in back inventory. Daily demand is random; sales are taken from inventory first and then from the showroom, and unmet demand is lost. At each review close, an order is placed to refill total stock after accounting for pending orders. Arrivals occur at the beginning of the specified business day, with the showroom filled first."))
    blocks.append(("paragraph", "The required measures are average ending showroom and inventory, shortage days, average net profit, validation of demand and lead-time means, and the review period N that maximizes average net profit."))
    add_heading(blocks, "Part 2 – System Components and Analysis", 2)
    blocks.append(("paragraph", "Entities are customer demand and purchase orders. State variables are showroom stock, back inventory, pending orders, and day. Events occur in this order: receive due orders, observe daily demand, sell available cars, charge end-of-day holding cost, then place an order at the review close. Demand continues during lead time."))
    add_heading(blocks, "Cumulative Distribution Tables", 3)
    from problem_ii.distributions import get_distribution_tables
    demand_table, lead_table = get_distribution_tables()
    car_dist_rows = []
    for title, table in (("Demand (cars/day)", demand_table), ("Lead time (days)", lead_table)):
        value_col = "Demand" if "Demand" in table[0] else "Lead Time"
        total = 0.0
        for item in table:
            total += item["Probability"]
            car_dist_rows.append([title, item[value_col], fmt(item["Probability"], 2), fmt(total, 2),
                                  f"{total-item['Probability']:.2f} <= R < {total:.2f}" if total < 1 else f"{total-item['Probability']:.2f} <= R < 1.00"])
    add_table(blocks, ["Distribution", "Value", "Probability", "CDF", "Random-number interval"], car_dist_rows)
    blocks.append(("paragraph", "Theoretical means: demand = 1.36 cars per day; random lead time = 1.85 days."))
    blocks.append(("orientation", "landscape"))
    add_heading(blocks, "Calendar Table – First 10 Days", 3)
    operational_columns = ["Day", "Random Demand Number", "Demand", "Opening Showroom",
                           "Opening Inventory", "Sold", "Lost Sales", "Ending Showroom",
                           "Ending Inventory", "Holding Cost"]
    order_columns = ["Day", "Cars Received", "Order Placed", "Cars Ordered", "Random Lead Time Number",
                     "Lead Time", "Expected Arrival Day", "Daily Revenue", "Ordering Cost", "Daily Net Profit"]
    add_table(blocks, operational_columns,
              [["" if r.get(col) is None else r.get(col, "") for col in operational_columns]
               for r in car["records"][:10]])
    add_table(blocks, order_columns,
              [["" if r.get(col) is None else r.get(col, "") for col in order_columns]
               for r in car["records"][:10]])
    blocks.append(("orientation", "portrait"))

    add_heading(blocks, "Part 3 – Experimental Design Parameters", 2)
    add_table(blocks, ["Parameter", "Value", "Justification"], [
        ["Days per run", "1,000", "Captures long-run operation and reduces the initial-state effect."],
        ["Independent replications", "100", "Provides replication means and approximate 95% confidence intervals."],
        ["Seed", "42; replication i uses 42+i", "Reproducible demand and lead-time streams."],
        ["Review-period search", "N = 1 to 20", "Includes the required N=3 and places the observed optimum away from the search boundaries."],
        ["Scenario comparison", "Common random numbers", "The same replication seeds are used at each N."],
    ])
    add_heading(blocks, "Part 4 – Results Analysis", 2)
    add_heading(blocks, "Q1 – Average Ending Units", 3)
    add_table(blocks, ["Measure", "Seed 42 run", "Replication mean +/- 95% CI"], [
        ["Showroom cars", fmt(cstats["Average Ending Showroom"]), ci_cell(car_rep["aggregated"]["Average Ending Showroom"])],
        ["Inventory cars", fmt(cstats["Average Ending Inventory"]), ci_cell(car_rep["aggregated"]["Average Ending Inventory"])],
    ])
    blocks.append(("paragraph", f"Average ending stock is {fmt(car_rep['aggregated']['Average Ending Showroom']['mean'])} cars in the showroom and {fmt(car_rep['aggregated']['Average Ending Inventory']['mean'])} in back inventory. The car-dealer dashboard's ‘Average ending stock’ panel displays replicated stock means with 95% confidence intervals."))
    add_heading(blocks, "Q2 – Shortage Days", 3)
    add_table(blocks, ["Measure", "Seed 42 run", "Replication mean +/- 95% CI"], [[
        "Days with unmet demand", cstats["Shortage Days"], ci_cell(car_rep["aggregated"]["Shortage Days"])
    ]])
    blocks.append(("paragraph", f"The model averages {fmt(car_rep['aggregated']['Shortage Days']['mean'])} shortage days per 1,000-day replication at N=3. Shortage days count days on which some demand cannot be met; the remaining demand is recorded as lost sales. The ‘Shortage days by review period’ panel shows how shortages grow as review becomes less frequent."))
    add_heading(blocks, "Q3 – Average Net Profit", 3)
    add_table(blocks, ["Measure", "Seed 42 run", "Replication mean +/- 95% CI"], [
        ["Net profit per day (LE/day)", fmt(cstats["Average Net Profit"]), ci_cell(car_rep["aggregated"]["Average Net Profit"])],
        ["Total net profit (LE/run)", fmt(cstats["Total Net Profit"]), ""],
        ["Profit from Cars Sold (LE/run)", fmt(sum(r["Daily Revenue"] for r in car["records"])), ""],
        ["Holding cost (LE/run)", fmt(cstats["Total Holding Cost"]), ""],
        ["Ordering cost (LE/run)", fmt(cstats["Total Ordering Cost"]), ""],
    ])
    blocks.append(("paragraph", f"At N=3, average net profit is {fmt(car_rep['aggregated']['Average Net Profit']['mean'])} LE per day across replications. In the seed-42 run, holding expense is {fmt(cstats['Total Holding Cost'])} LE and ordering expense is {fmt(cstats['Total Ordering Cost'])} LE; these costs can outweigh sales revenue under the supplied cost assumptions. The ‘Average net profit by review period’ panel visualizes the trade-off with confidence intervals."))
    add_heading(blocks, "Q4 and Q5 – Demand and Lead-Time Validation", 3)
    demand_exp = car_rep["aggregated"]["Experimental Average Demand"]
    lead_exp = car_rep["aggregated"]["Experimental Average Lead Time"]
    demand_verdict = "inside" if within_ci(demand_exp, cstats["Theoretical Average Demand"]) else "outside"
    lead_verdict = "inside" if within_ci(lead_exp, cstats["Theoretical Average Lead Time"]) else "outside"
    add_table(blocks, ["Measure", "Theoretical", "Replication experimental mean +/- 95% CI", "Verdict"], [
        ["Daily demand (cars)", fmt(cstats["Theoretical Average Demand"]), ci_cell(demand_exp),
         "YES" if within_ci(demand_exp, cstats["Theoretical Average Demand"]) else "NO"],
        ["Random lead time (days)", fmt(cstats["Theoretical Average Lead Time"]), ci_cell(lead_exp),
         "YES" if within_ci(lead_exp, cstats["Theoretical Average Lead Time"]) else "NO"],
    ])
    blocks.append(("paragraph", f"Mean daily demand is {fmt(demand_exp['mean'])} cars versus 1.36 theoretical; its replication 95% CI is {demand_verdict} the theoretical mean, as shown in the ‘Demand mean validation’ panel. Sampled lead time averages {fmt(lead_exp['mean'])} days versus 1.85 theoretical; its 95% CI is {lead_verdict} that mean, as shown in the ‘Lead-time mean validation’ panel. The initial order's fixed two-day delay is excluded because it was not sampled from the random lead-time distribution."))
    add_heading(blocks, "Q6 – Review-Period Search", 3)
    add_table(blocks, ["N", "Mean net profit (LE/day)", "95% CI margin", "Shortage days/run"], [
        [r["Review Period N"], fmt(r["Average Net Profit"]), fmt(r["Profit 95% CI"]), fmt(r["Average Shortage Days"])]
        for r in sweep
    ])
    n3 = next(r for r in sweep if r["Review Period N"] == 3)
    blocks.append(("paragraph", f"The best tested value is N={best['Review Period N']}, with {fmt(best['Average Net Profit'])} LE/day average net profit. At N=3 the corresponding mean is {fmt(n3['Average Net Profit'])} LE/day. The profit and shortage panels show the trade-off across N. N={best['Review Period N']} is inside the tested 1–20 range, and therefore improves the result under this model and search range."))
    blocks.append(("image", ASSETS / "car_results.png", "Car-dealer dashboard: stock, demand and lead-time means, net profit, and shortage days by N."))
    add_heading(blocks, "Car Dealer Conclusion", 2)
    blocks.append(("paragraph", f"Under the specified selling, holding, and ordering costs, the best tested review period is N={best['Review Period N']}. Less frequent ordering reduces ordering costs but increases the risk of shortages; the profit and shortage curves show this trade-off. The recommendation is conditional on the tested horizon, values of N, and stated order-timing assumptions."))
    add_heading(blocks, "Bonus Features and Results", 1)
    add_table(blocks, ["Feature", "Simulation", "Seed 42 result / evidence"], [
        ["Maximum waiting time", "Bank", "; ".join(f"{station}: {fmt(value)} min" for station, value in bstats["bonus_max_waiting_time"].items())],
        ["Average time-weighted queue length", "Bank", "; ".join(f"{station}: {fmt(value)} customers" for station, value in bstats["bonus_avg_queue_length"].items())],
        ["Employee utilization", "Bank", "; ".join(f"{station}: {fmt(data['utilization_percentage'], 2)}%" for station, data in bstats["employee_performance"].items())],
        ["Total lost sales", "Car dealer", fmt(cstats["Total Lost Sales"]) + " cars"],
        ["Daily inventory tracking", "Car dealer", "Recorded for all 1,000 days; see car_full_log_seed42.csv and the first-10-day calendar."],
        ["Total orders placed", "Car dealer", fmt(cstats["Total Orders"]) + " orders at N=3"],
        ["Total cars ordered", "Car dealer", fmt(cstats["Total Cars Ordered"]) + " cars at N=3"],
    ])
    add_heading(blocks, "Work Distribution Appendix", 1)
    add_table(blocks, ["Member", "Name", "ID", "Assigned responsibilities"], [
        [role, name, identifier, task] for (name, identifier, role), task in zip(MEMBERS, [
            "Bank arrival and inter-arrival sampling, customer type, routing, FCFS queues, overflow, and waiting measures.",
            "Bank service-time distributions, service starts/completions, employee idle time, and staffing experiments.",
            "Car demand and lead-time distributions, stock capacities, inventory-first sales, shortages, and holding cost.",
            "Car order scheduling, review-period decisions, ordering costs, financial analysis, and N optimization.",
            "GUI and main menu, integration, charts, exports, testing, and report preparation.",
        ])
    ])
    add_heading(blocks, "Modeling Assumptions", 2)
    for assumption in [
        "A new order placed at the close of day d with lead time L arrives at the beginning of day d+L+1; the supplied initial order arrives at the beginning of day 3.",
        "Order quantity equals 15 minus on-hand stock and cars already pending. If this value is zero or negative, no order is placed and no cost is charged.",
        "Cars are added to the showroom first, then back inventory; cars that exceed both capacities are counted as not stored.",
        "Holding expense is charged on all cars remaining at the end of each business day.",
        "The supplied initial order's 20,000 LE cost is included on Day 1 of the simulated horizon.",
        "The initial order's fixed lead time is excluded when estimating the experimental mean of the random lead-time distribution.",
        "Input-mean validation reports whether the theoretical mean falls inside the 95% confidence interval across independent replications.",
        "Bank utilization and idle portions use the run's last customer departure as the observation horizon; the CSE is overloaded under the specified rates.",
    ]:
        blocks.append(("bullet", assumption))
    add_heading(blocks, "References", 1)
    blocks.append(("paragraph", "DS331 course project specification, ‘System Modeling and Simulation: Problem I – Bank Multi-Channel Queue and Problem II – Car Dealer Inventory,’ supplied assignment handout, 2026."))
    return blocks


def set_cell_shading(cell, fill):
    """Apply a light blue fill to a Word table header cell."""
    properties = cell._tc.get_or_add_tcPr()
    shade = OxmlElement("w:shd")
    shade.set(qn("w:fill"), fill)
    properties.append(shade)


def set_repeat_table_header(row):
    """Repeat a table heading when Word splits a long table across pages."""
    properties = row._tr.get_or_add_trPr()
    repeat = OxmlElement("w:tblHeader")
    repeat.set(qn("w:val"), "true")
    properties.append(repeat)


def add_docx_table(document, headers, rows):
    """Add a compact, styled Word table with repeated headers."""
    table = document.add_table(rows=1, cols=len(headers))
    table.style = "Table Grid"
    set_repeat_table_header(table.rows[0])
    for index, value in enumerate(headers):
        cell = table.rows[0].cells[index]
        cell.text = str(value)
        set_cell_shading(cell, "D9EAF7")
        for run in cell.paragraphs[0].runs:
            run.bold = True
            run.font.size = Pt(8)
    for data in rows:
        cells = table.add_row().cells
        for index, value in enumerate(data):
            cells[index].text = str(value)
            for paragraph in cells[index].paragraphs:
                for run in paragraph.runs:
                    run.font.size = Pt(7)
    return table


def set_page_number(paragraph):
    """Append a Word page-number field."""
    field = OxmlElement("w:fldSimple")
    field.set(qn("w:instr"), "PAGE")
    paragraph._p.append(field)


def build_docx(blocks, results):
    """Write the formatted Word report, cover page and table of contents."""
    document = Document()
    update_fields = OxmlElement("w:updateFields")
    update_fields.set(qn("w:val"), "true")
    document.settings._element.append(update_fields)
    section = document.sections[0]
    section.top_margin = Inches(0.65)
    section.bottom_margin = Inches(0.65)
    section.left_margin = Inches(0.7)
    section.right_margin = Inches(0.7)
    normal = document.styles["Normal"]
    normal.font.name = "Times New Roman"
    normal.font.size = Pt(10)
    normal.paragraph_format.space_after = Pt(5)
    for style_name in ("Heading 1", "Heading 2", "Heading 3"):
        document.styles[style_name].font.name = "Times New Roman"
        document.styles[style_name].font.color.rgb = RGBColor(31, 78, 121)

    logos = [ASSETS / "cu_logo.png", ASSETS / "fcai_logo.png"]
    logo_par = document.add_paragraph()
    logo_par.alignment = WD_ALIGN_PARAGRAPH.CENTER
    for logo in logos:
        if logo.exists():
            logo_par.add_run().add_picture(str(logo), width=Inches(1.1))
            logo_par.add_run("   ")
    for text, size, bold in (("Cairo University", 16, True),
                             ("Faculty of Computers and Artificial Intelligence", 13, True),
                             ("Course Code: DS331/DS241", 12, True),
                             ("Course Name: System Modeling and Simulation", 12, True),
                             ("Term Project Report", 16, True),
                             ("Problem I: Bank Multi-Channel Queue", 12, False),
                             ("Problem II: Car Dealer Inventory", 12, False)):
        paragraph = document.add_paragraph()
        paragraph.alignment = WD_ALIGN_PARAGRAPH.CENTER
        run = paragraph.add_run(text)
        run.font.name = "Times New Roman"
        run.font.size = Pt(size)
        run.bold = bold
    document.add_paragraph("Instructor: Assoc. Prof. Ayman Ghoneim").alignment = WD_ALIGN_PARAGRAPH.CENTER
    document.add_paragraph("Group Members").alignment = WD_ALIGN_PARAGRAPH.CENTER
    add_docx_table(document, ["Member", "Name", "ID"], [[role, name, identifier] for name, identifier, role in MEMBERS])
    document.add_page_break()
    document.add_heading("Table of Contents", level=1)
    toc = OxmlElement("w:fldSimple")
    toc.set(qn("w:instr"), 'TOC \\o "1-3" \\h \\z \\u')
    toc_paragraph = document.add_paragraph()
    toc_paragraph._p.append(toc)
    hint = document.add_paragraph("If page numbers are not visible, select the table and choose Update Field in Word.")
    hint.alignment = WD_ALIGN_PARAGRAPH.CENTER
    document.add_page_break()

    for block in blocks:
        kind = block[0]
        if kind == "heading":
            document.add_heading(block[2], level=block[1])
        elif kind == "paragraph":
            document.add_paragraph(block[1])
        elif kind == "bullet":
            document.add_paragraph(block[1], style="List Bullet")
        elif kind == "table":
            add_docx_table(document, block[1], block[2])
        elif kind == "image":
            image_path, caption = block[1], block[2]
            if image_path.exists():
                document.add_picture(str(image_path), width=Inches(6.9))
                paragraph = document.add_paragraph(caption)
                paragraph.alignment = WD_ALIGN_PARAGRAPH.CENTER
        elif kind == "orientation":
            section = document.add_section(WD_SECTION.NEW_PAGE)
            if block[1] == "landscape":
                section.orientation = WD_ORIENT.LANDSCAPE
                section.page_width, section.page_height = Inches(11.7), Inches(8.3)
                section.left_margin = section.right_margin = Inches(0.35)
            else:
                section.orientation = WD_ORIENT.PORTRAIT
                section.page_width, section.page_height = Inches(8.3), Inches(11.7)
                section.left_margin = section.right_margin = Inches(0.65)
        elif kind == "pagebreak":
            document.add_page_break()
    for section_index, section in enumerate(document.sections):
        if section_index and section.footer.is_linked_to_previous:
            section.footer.is_linked_to_previous = False
        footer = section.footer.paragraphs[0]
        footer.clear()
        footer.alignment = WD_ALIGN_PARAGRAPH.CENTER
        footer.add_run("DS331 Term Project  |  ")
        set_page_number(footer)
    document.save(OUTPUT_DOCX)


def build_pdf(blocks):
    """Write a matching PDF using ReportLab when office conversion is unavailable."""
    styles = getSampleStyleSheet()
    styles.add(ParagraphStyle(name="ReportTitle", parent=styles["Title"], alignment=TA_CENTER,
                              fontName="Helvetica-Bold", fontSize=18, leading=23, spaceAfter=10))
    styles.add(ParagraphStyle(name="Section1", parent=styles["Heading1"], fontSize=15,
                              leading=18, textColor=colors.HexColor("#1F4E79"), spaceBefore=9, spaceAfter=5))
    styles.add(ParagraphStyle(name="Section2", parent=styles["Heading2"], fontSize=12,
                              leading=15, textColor=colors.HexColor("#1F4E79"), spaceBefore=6, spaceAfter=4))
    styles.add(ParagraphStyle(name="Section3", parent=styles["Heading3"], fontSize=10,
                              leading=12, textColor=colors.HexColor("#1F4E79"), spaceBefore=5, spaceAfter=3))
    styles.add(ParagraphStyle(name="Small", parent=styles["BodyText"], fontSize=7.2, leading=8.6))
    portrait_frame = Frame(0.55 * inch, 0.55 * inch, A4[0] - 1.1 * inch,
                           A4[1] - 1.1 * inch, id="portrait")
    landscape_size = landscape(A4)
    landscape_frame = Frame(0.38 * inch, 0.45 * inch, landscape_size[0] - 0.76 * inch,
                            landscape_size[1] - 0.9 * inch, id="landscape")
    template_portrait = PageTemplate(id="Portrait", frames=[portrait_frame], pagesize=A4,
                                     onPage=draw_pdf_footer)
    template_landscape = PageTemplate(id="Landscape", frames=[landscape_frame], pagesize=landscape_size,
                                      onPage=draw_pdf_footer)
    class ReportDocTemplate(BaseDocTemplate):
        def beforeDocument(self):
            self._heading_count = 0

        def afterFlowable(self, flowable):
            level = getattr(flowable, "_toc_level", None)
            if level is not None:
                text = flowable.getPlainText()
                self._heading_count += 1
                key = f"heading-{self._heading_count}"
                self.canv.bookmarkPage(key)
                self.canv.addOutlineEntry(text, key, level=min(level, 2), closed=False)
                self.notify("TOCEntry", (min(level, 2), text, self.page, key))

    pdf = ReportDocTemplate(str(OUTPUT_PDF), pagesize=A4, pageTemplates=[template_portrait, template_landscape],
                            title="DS331 System Modeling and Simulation Term Project")
    story = []
    for logo in (ASSETS / "cu_logo.png", ASSETS / "fcai_logo.png"):
        if logo.exists():
            story.append(Image(str(logo), width=0.9 * inch, height=0.9 * inch, kind="proportional"))
    story.append(Spacer(1, 8))
    for text in ("Cairo University", "Faculty of Computers and Artificial Intelligence",
                 "Course Code: DS331/DS241", "Course Name: System Modeling and Simulation", "Term Project Report",
                 "Problem I: Bank Multi-Channel Queue", "Problem II: Car Dealer Inventory"):
        story.append(Paragraph(text, styles["ReportTitle"] if "Report" in text else styles["Heading2"]))
    story.append(Spacer(1, 8))
    story.append(Paragraph("Group Members", styles["Heading2"]))
    story.append(make_pdf_table(["Member", "Name", "ID"], [[role, name, identifier] for name, identifier, role in MEMBERS], styles, A4[0] - 1.1 * inch))
    story.append(PageBreak())
    story.append(Paragraph("Table of Contents", styles["Section1"]))
    toc = TableOfContents()
    toc.dotsMinLevel = 0
    toc.levelStyles = [
        ParagraphStyle(name="TOCLevel1", parent=styles["BodyText"], fontSize=9, leading=12,
                       leftIndent=0, spaceBefore=2),
        ParagraphStyle(name="TOCLevel2", parent=styles["BodyText"], fontSize=8.5, leading=11,
                       leftIndent=16),
        ParagraphStyle(name="TOCLevel3", parent=styles["BodyText"], fontSize=8, leading=10,
                       leftIndent=32),
    ]
    story.append(toc)
    story.append(PageBreak())
    table_width = A4[0] - 1.1 * inch
    for block in blocks:
        kind = block[0]
        if kind == "heading":
            style = {1: styles["Section1"], 2: styles["Section2"], 3: styles["Section3"]}[block[1]]
            heading = Paragraph(block[2], style)
            heading._toc_level = block[1] - 1
            story.append(heading)
        elif kind == "paragraph":
            story.append(Paragraph(block[1], styles["BodyText"]))
        elif kind == "bullet":
            story.append(Paragraph("- " + block[1], styles["BodyText"]))
        elif kind == "table":
            story.append(make_pdf_table(block[1], block[2], styles, table_width))
            story.append(Spacer(1, 5))
        elif kind == "image" and block[1].exists():
            story.append(Spacer(1, 4))
            story.append(Image(str(block[1]), width=7.1 * inch, height=5.6 * inch, kind="proportional"))
            story.append(Paragraph(block[2], styles["Small"]))
        elif kind == "orientation":
            table_width = (landscape_size[0] - 0.76 * inch if block[1] == "landscape"
                           else A4[0] - 1.1 * inch)
            story.append(NextPageTemplate("Landscape" if block[1] == "landscape" else "Portrait"))
            story.append(PageBreak())
        elif kind == "pagebreak":
            story.append(PageBreak())
    pdf.multiBuild(story)


def make_pdf_table(headers, rows, styles, available_width):
    """Create a report table that fits portrait or landscape text width."""
    data = [[Paragraph(str(value), styles["Small"]) for value in headers]]
    data.extend([[Paragraph(str(value).replace("&", "&amp;"), styles["Small"]) for value in item] for item in rows])
    table = Table(data, colWidths=[available_width / len(headers)] * len(headers),
                  repeatRows=1, hAlign="LEFT")
    table.setStyle(TableStyle([
        ("BACKGROUND", (0, 0), (-1, 0), colors.HexColor("#D9EAF7")),
        ("TEXTCOLOR", (0, 0), (-1, 0), colors.HexColor("#183B5B")),
        ("GRID", (0, 0), (-1, -1), 0.35, colors.HexColor("#AAB5C0")),
        ("VALIGN", (0, 0), (-1, -1), "TOP"),
        ("LEFTPADDING", (0, 0), (-1, -1), 3),
        ("RIGHTPADDING", (0, 0), (-1, -1), 3),
        ("TOPPADDING", (0, 0), (-1, -1), 3),
        ("BOTTOMPADDING", (0, 0), (-1, -1), 3),
    ]))
    return table


def draw_pdf_footer(canvas, document):
    """Add a centered report title and page number to PDF pages."""
    canvas.saveState()
    canvas.setFont("Helvetica", 8)
    canvas.setFillColor(colors.HexColor("#566070"))
    canvas.drawCentredString(document.pagesize[0] / 2, 0.28 * inch,
                             f"DS331 Term Project  |  Page {document.page}")
    canvas.restoreState()


def main():
    """Regenerate tables, graphs, DOCX and PDF from the same fixed-seed runs."""
    REPORT_DIR.mkdir(parents=True, exist_ok=True)
    results = export_results()
    content = build_content(results)
    build_docx(content, results)
    build_pdf(content)
    print(f"Created {OUTPUT_DOCX} and {OUTPUT_PDF}")


if __name__ == "__main__":
    main()
