# DS331 System Modeling and Simulation Term Project

This project implements both assigned simulations and a Tkinter application for running them, viewing results, and exporting tables. It is organized by assignment part: `problem_i/` contains Problem I, `problem_ii/` contains Problem II, `gui/` contains the shared application and visualizations, and `common/` contains statistical helpers.

## Requirements

- Python 3.10 or later
- Tkinter (included with most Windows Python installations)
- Pillow, python-docx, and ReportLab for chart and report generation

Install the report-generation packages from the project root:

```bash
python -m pip install -r requirements.txt
```

The simulation engines and GUI use only the Python standard library. Pillow is used to draw report charts, python-docx creates the Word report, and ReportLab creates the PDF report.

## Run the application

```bash
python main.py
```

The main menu opens Problem I (Bank Multi-Channel Queue) and Problem II (Car Dealer Inventory). Each window supports a reproducible seed, run length, replication count, result tables, validation, charts, a full log, and CSV export. The bank window also accepts a drive-in waiting-capacity value. The car-dealer window accepts the review period and a range of N values.

## Verify and build the deliverables

```bash
python -m unittest discover -s tests -v
python tools/export_results.py
python tools/build_report.py
python tools/package_submission.py
```

The exporter writes CSV result tables and PNG dashboards to `report/assets/`. The report builder regenerates `report/DS331_Report.docx` and `report/DS331_Report.pdf` using 1,000 customers/days, seed 42, 100 independent replications, and a common seed set for comparisons. The package script creates `DS331_Term_Project_Submission.zip` containing the code, tests, documentation, CSV/PNG assets, and final reports; local environments and caches are excluded.

## Project layout

```text
problem_i/        Problem I: distributions, queues, service, statistics, experiments
problem_ii/       Problem II: distributions, inventory, orders, finance, experiments
gui/              Main menu, simulation windows, chart drawing helpers
common/           Confidence intervals and shared calculations
tests/            Bank and car-dealer regression tests
tools/            Result export, report generation, submission packaging
docs/             Integration contract and project notes
report/           Generated Word/PDF report, tables, and charts
main.py           Application entry point
```

## Main outputs

- Bank: service and inter-arrival means, queue waits and maxima, probability of waiting, employee idle portions, and an added-employee comparison.
- Car dealer: average ending stock, shortage days, daily and total net profit, demand/lead-time validation, and a review-period sweep.
- Reports: assignment-ordered problem formulation, components, CDF tables, first-10 calendars, experiment design, question-by-question analysis, conclusions, team responsibilities, and modeling assumptions.

The team names and IDs on the report cover are taken from the supplied report document. The original document is treated as a source for cover details and assignment content; results are recalculated from the code in this project.
