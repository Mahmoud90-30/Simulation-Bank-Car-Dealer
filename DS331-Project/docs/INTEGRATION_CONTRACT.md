# Simulation Integration Contract

## Problem I — Bank

`BankSimulationController(num_customers, num_drive_in, num_inside_teller, num_customer_service, seed, service_provider, queue_capacity).run()` returns a display-ready result containing the first ten customers, the full customer log, queue waits and maxima, probabilities of waiting, service-time comparisons, idle portions, and distribution tables.

`run_bank_replications(...)` runs independent seeded replications and returns means, standard deviations, and approximate 95% confidence-interval margins for the primary bank measures. `BankExperiments(..., replications=100).run_additional_employee_comparison()` compares the baseline with one additional drive-in teller, inside teller, or CSE using paired seed sets and reports wait reductions and confidence intervals.

## Problem II — Car Dealer

`run_simulation(days, review_period, seed)` returns per-day records, summary measures, inventory state, and order state. A record includes the demand random number, opening and ending stocks, sales, lost demand, holding cost, order details, and daily net profit.

`run_car_replications(...)` returns means and approximate 95% confidence-interval margins while retaining only the first full run for the calendar and log. `run_experiments(days, review_periods, repetitions, seed)` uses the same independent seed set for each N and returns mean profit, a 95% confidence-interval margin, and mean shortage days for each review period, plus the best tested N.

## GUI boundary

`gui/interface.py` calls controller APIs; it contains no simulation calculations. Runs execute on worker threads, and results are returned to Tkinter through a thread-safe queue. The chart specification helpers in `gui/graphs.py` draw charts in the GUI and export PNG dashboards for the report.

## Reproducibility and interpretation

- The report uses 1,000 customers/days, 100 replications, and seed 42. Replication i uses seed 42+i.
- The N and bank staffing comparisons reuse each replication's seed across scenarios.
- A reported mean match uses an absolute difference below 0.20 in the relevant units.
- The fixed initial car order is not included in the experimental random lead-time mean.
- Confidence intervals are approximate normal 95% intervals using 1.96 times the standard error.
