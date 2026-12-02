# DS331 – System Modeling and Simulation – Term Project 2026

This repository contains the initial, modular structure for the DS331 term
project. It separates the bank and car dealer models so team members can
develop and test their responsibilities independently. Simulation algorithms
have not yet been implemented.

## Project objectives

- Organize the bank and car dealer simulation work into focused Python modules.
- Provide clear ownership for probability generation, simulation logic,
  statistics, experiments, integration, and the graphical interface.
- Prepare an importable package structure that the team can extend and test.

## Project structure

```text
DS331-Project/
├── bank/
│   ├── __init__.py
│   ├── distributions.py
│   ├── queue_system.py
│   ├── bank_statistics.py
│   ├── bank_experiments.py
│   └── bank_controller.py
├── car_dealer/
│   ├── __init__.py
│   ├── distributions.py
│   ├── inventory.py
│   ├── orders.py
│   ├── dealer_statistics.py
│   └── dealer_controller.py
├── gui/
│   ├── __init__.py
│   ├── interface.py
│   └── graphs.py
├── tests/
│   ├── test_bank.py
│   └── test_car_dealer.py
├── docs/
│   └── .gitkeep
├── main.py
├── requirements.txt
├── README.md
└── .gitignore
```

### Module responsibilities

- `bank/distributions.py`: bank probability distributions, CDF tables,
  random-number mapping, and theoretical expected values.
- `bank/queue_system.py`: bank FCFS queues, service and waiting logic, and
  Drive-in overflow.
- `bank/bank_statistics.py`: bank performance measurements.
- `bank/bank_experiments.py`: additional-employee experiments and related
  analysis.
- `bank/bank_controller.py`: bank simulation controller and calendar-table
  integration.
- `car_dealer/distributions.py`: car dealer probability distributions, CDF
  tables, random-number mapping, and theoretical expected values.
- `car_dealer/inventory.py`: inventory, showroom, sales, and shortage logic.
- `car_dealer/orders.py`: order management, lead time, and replenishment.
- `car_dealer/dealer_statistics.py`: car dealer performance and financial
  calculations, including review-period optimization.
- `car_dealer/dealer_controller.py`: car dealer simulation controller and
  calendar-table integration.
- `gui/interface.py`: Tkinter main menu and interface.
- `gui/graphs.py`: result visualization and graphs.
- `tests/`: module-specific tests, to be expanded alongside implementation.
- `main.py`: project entry point.

## Team members and responsibilities

Members should test their own modules and document their contributions as
implementation begins.

1. **Member 1 – Probability & Random Generation:** Bank and car dealer
   probability distributions, CDF tables, random-number mapping, and
   theoretical expected values.
2. **Member 2 – Core Simulation Logic:** Bank FCFS queues, service and waiting
   logic, and Drive-in overflow; car dealer inventory, showroom, sales, and
   shortage logic.
3. **Member 3 – Statistics & Order Management:** Bank performance
   measurements; car dealer order management, lead time, and replenishment.
4. **Member 4 – Experiments & Financial Analysis:** Bank additional-employee
   experiments; car dealer financial calculations and review-period
   optimization; results analysis and graphs.
5. **Member 5 – Integration & GUI:** Simulation controllers, calendar tables,
   main menu, Tkinter interface, integration, and visualization.

## Technologies

- Python 3
- `random` for random-number generation when implemented (standard library)
- `tkinter` for the graphical interface when implemented (standard library;
  availability depends on the Python installation)
- `pandas` and `matplotlib` for data handling and visualization when needed

## Installation

Use Python 3. From the project root, install the third-party dependencies:

```bash
python -m pip install -r requirements.txt
```

The `tkinter` module is included with many Python distributions and is not
installed through `requirements.txt`.

## Running the project

From the project root:

```bash
python main.py
```

The entry point currently reports that the structure is ready. It does not run
a simulation. To run tests as they are added, use:

```bash
python -m unittest discover -s tests
```

## Current implementation status

- Project packages, module placeholders, and initial documentation are in
  place.
- Placeholder modules contain responsibility descriptions only; simulation
  algorithms, GUI behavior, and experiment calculations are not implemented.
- Tests are placeholders and will be developed with the corresponding
  functionality.
