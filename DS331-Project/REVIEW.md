# DS331 Project Review and Completion Record

## Project structure

- Runtime: Python 3, Tkinter, standard-library simulation engines.
- Problem I: `problem_i/` contains random-variable generation, customer routing and queues, service, performance statistics, and replications.
- Problem II: `problem_ii/` contains distributions, inventory, orders, financial measures, and review-period experiments.
- Integration and visualization: `main.py` and `gui/` provide the main menu, problem windows, CSV export, tables, and chart drawing.
- Reproducible outputs: `tools/export_results.py` exports CSV tables and PNG dashboards; `tools/build_report.py` creates the Word and PDF reports; `tools/package_submission.py` creates the hand-in ZIP.

## Audit findings and fixes

| Area | Finding | Change made |
|---|---|---|
| Bank arrival/type distributions | Correct probabilities and half-open CDF intervals; customer 1 starts at time zero and is excluded from the experimental IAT average. | Retained the seeded independent random streams and included random values in the first-10 and full customer logs. |
| Bank drive-in routing | Controller routing used a hard-coded capacity of two and did not allow a zero-capacity lane to serve a car immediately when its teller was free. | Routing now uses the configured waiting capacity and checks whether the drive-in teller can start service immediately. Overflow is only triggered when the teller is busy and all waiting spaces are occupied. |
| Bank service calendar | Customer records did not show the random number used for service-time sampling. | Each customer record now includes its service random number, sampled service time, start, completion, and wait. |
| Bank queued service start | Queued customers were assigned `max(current_time, queue_enter_time)`, delaying service if the loop noticed a free server after it became available. | A queued customer starts at `max(queue_enter_time, server_free_at)`, and the earliest available server is selected. Added a regression asserting the minute-2 arrival starts at minute 8 and waits 6 minutes even when the event is processed at minute 10. |
| Bank service-time validation | Q6 combined the two teller employees in one row, and the pass rule used a fixed 0.20-unit tolerance. | Replication results now report drive-in, inside-teller, and CSE means separately; the verdict checks whether theory lies inside the 95% replication confidence interval. Q1 explicitly labels its displayed values as seed-42 single-run means. |
| Report discussion and figures | A CSE paragraph incorrectly said the CSE queue had limited capacity; the bank conclusion was generic and detached from its discussion. | Corrected the capacity statement, moved the conclusion to its own page with the measured wait reduction and recommendation, and named each question's chart panel in the analysis. Dashboard charts now show 95% confidence intervals where replication estimates are available. |
| Bonus features | Bonus measures existed in simulation outputs but were not all visible in the GUI/report; the bank average queue-length timing was incorrect. | Queue areas are now integrated before dequeue at each service-start time. The GUI Performance tables and a dedicated report section display the seven bonus measures, including queue maxima/averages/utilization and car lost sales/inventory/order totals. |
| Bank statistics | Replication helper retained every full customer log in memory and only aggregated overall waiting. | It now releases each run after collecting relevant measures, and aggregates queue waits, queue maxima, wait probabilities, service means, IAT, and idle portions with 95% confidence intervals. |
| Bank staffing experiment | Q8 used one run and compared single-run averages. | Staffing scenarios now run over paired seed sets and report mean waits, confidence intervals, and paired wait reductions. |
| Car lead-time validation | The supplied initial two-day order was included in the experimental mean for the random lead-time distribution. | The fixed initial order is excluded; only randomly sampled later orders contribute to the experimental lead-time mean. The report states this convention. |
| Car calendar | Daily records omitted the random numbers for demand and lead time and opening stock. | Records now include demand random numbers, opening/ending stock, order receipt/placement, random lead-time number, costs, revenue, and profit. |
| Car review-period experiment | The search returned averages without interval or shortage information. | N=1–20 is evaluated with 100 independent replications, the same seed set for each N, a 95% confidence-interval margin, and average shortage days. Peak is N=10 in the current run. |
| GUI charts | Matplotlib was absent in the supplied runtime, and the GUI had a Matplotlib dependency despite the project specifying Tkinter. | Replaced GUI charts with Tkinter Canvas drawing; report dashboards use Pillow. This removes Matplotlib as a runtime dependency. |
| GUI worker | The background worker read Tkinter input fields directly from its worker thread. | Inputs are read and validated on the UI thread, then passed as plain values to the worker. |
| GUI full log | Bank full-log tab only displayed the first ten customers. | The tab now receives all customer records; the calendar tab remains the first ten. |
| Report and deliverable | Existing README described an unimplemented skeleton; the report did not use current code results and contained stale simulation parameters. | Replaced README and integration contract; regenerated Word/PDF from current fixed-seed results; added both supplied logos and team names/IDs; generated CSV/PNG assets and a package script. |

## Experiment configuration and result

- Bank: 1,000 customers per run, 100 replications, seed 42 and successive seeds, drive-in waiting capacity 2.
- Car dealer: 1,000 days per run, 100 replications, seed 42 and successive seeds, N=1–20.
- The current car-dealer sweep selects N=10. In the generated sweep, N=10 averages approximately 3,936 LE/day versus approximately -2,767 LE/day at N=3; the report includes the confidence intervals and shortage trade-off.
- The bank staffing experiment recommends one additional customer service employee.
- After the queued-start correction and chronological service-time sampling, the seed-42 bank run averages 16.237 minutes of overall waiting; across 100 replications, overall waiting averages 23.549 +/- 2.413 minutes and CSE waiting averages 68.695 +/- 7.325 minutes. Customer 3 arrives at minute 2 and starts at minute 8 with a 6-minute wait.
- The re-run Q8 comparison recommends one additional CSE: mean overall wait is 2.756 +/- 0.025 minutes, a paired reduction of 20.794 +/- 2.416 minutes. The other additions average 20.942 minutes (+ drive-in) and 23.353 minutes (+ inside teller).
- Car orders placed at the close of day d arrive at the beginning of day d+L+1; the initial order arrives at the beginning of day 3.
- Holding cost is assessed at end-of-day stock. The initial order cost is charged on Day 1. A no-op review places no order and incurs no ordering cost.
- A mean match is defined as an absolute difference below 0.20 units. Bank idle portions use the final customer departure as the common horizon.

## Verification performed

- `python -m unittest discover -s tests -v`: 21 tests pass, including queued-start and pre-dequeue time-weighted queue-length regressions.
- Python syntax compilation passes for simulation, GUI, export, report, and package modules.
- `import tkinter; import gui.interface` succeeds.
- `tools/build_report.py` regenerated CSV/PNG assets, the Word report, and PDF report. The PDF includes page-numbered contents; the Word contents field updates when opened in Word. Calendar pages use landscape orientation.
- The submission packager excludes the obsolete `Final_Report.pdf` by filename as well as the superseded car-dealer draft, so only the regenerated `report/DS331_Report.pdf` is included.
- The PDF viewer reported font warnings for optional Symbol/ArialUnicode fonts; the report uses ASCII-compatible text for tables and was readable in the rendered pages.
- The GUI was opened previously and screenshots confirmed both problem windows and the corrected distribution tables. Every tab and the Export button were not manually exercised in this review; GUI imports, controller integration tests, and chart rendering code pass their available checks.
- The report's Results Analysis sections include question-specific numerical interpretations, in addition to the result tables and dashboard figures.
