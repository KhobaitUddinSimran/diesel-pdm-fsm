# Predictive Maintenance for Heavy Diesel Machinery

Companion implementation for the published chapter:

> Khobait Uddin Simran, Liyana Adilla Burhanuddin, Tanjim Shadman Saad, Muhammad Hisyam Rosle, and Nazirul Nazrin Shahrol Nidzam. “Predictive Maintenance for Heavy Diesel Machinery Using Machine Learning Model and Debouncing Finite State Machines.” *Frontiers in Artificial Intelligence and Applications*, Vol. 430, SOMET 2026, IOS Press. [DOI: 10.3233/FAIA260763](https://doi.org/10.3233/FAIA260763) · [CC BY-NC 4.0](https://creativecommons.org/licenses/by-nc/4.0/)

> **Reproduction status:** This repository is a partial implementation, not a full reproduction of the paper's experiments. The reported benchmark metrics and latency have not been independently reproduced.

## What is implemented

- A six-state (`IDLE`, `WARMUP`, `NORMAL`, `WARNING`, `CRITICAL`, `SHUTDOWN`) FSM with sensor inputs in the units listed by the paper: temperature in °F, oil pressure in PSI, vibration RMS velocity in mm/s, engine speed in RPM, and elapsed time in seconds. The caller supplies a normalized anomaly score; this repository does not yet include a model that generates it.
- The FSM requires 30 seconds with engine RPM above zero and the anomaly score below threshold before leaving WARMUP. It escalates WARNING to CRITICAL after 1.5 seconds of persistent anomaly, keeps CRITICAL latched until acknowledgement, and returns to WARNING if the anomaly remains active when acknowledged. Shutdown is an explicit input and remains latched until an external reset.
- A NASA C-MAPSS remaining-useful-life baseline using linear regression. The evaluation split holds out complete engine IDs with `GroupShuffleSplit`, so cycles from one engine cannot appear in both train and test.
- The paper's maintenance-priority formula, `severity_weight × normalized_asset_cost / remaining_useful_life`, with input validation. The paper does not define the RUL unit or how zero-RUL cases should be scheduled; the helper requires a positive RUL.
- Strict input validation and tests. Evaluation requires an actual dataset path and fails explicitly when the file is absent; there is no generated/synthetic-data fallback.

The FSM's default anomaly threshold is 0.3 of a configured maximum score of 1.0, following the paper's stated ratio. The paper does not fully specify how `s_max` is obtained or provide a deployable anomaly model here; calibrate this input and all timing for the target system. This is not a safety-rated shutdown controller.

## Current research scope

This repository consolidates the reusable six-state/debounce concept from the account owner's YSMAI prototype in [AI-submissions-2025](https://github.com/KhobaitUddinSimran/AI-submissions-2025). The source prototype is HVAC-oriented and uses simulated temperatures; its HVAC simulator, generated data, Firebase/frontend code, and pre-trained binary models are intentionally not presented as diesel benchmarks here. No files in the source repository were changed.

## Paper-to-code status

| Paper component or result | Repository status |
| --- | --- |
| Six-state FSM and 1.5-second WARNING-to-CRITICAL debounce | Implemented; see the transition notes above. The paper does not fully specify the warmup stability predicate or the post-acknowledgement transition. |
| Random Forest fault classification (`n_estimators=100`, `max_depth=10`) and training-only SMOTE | Not implemented. |
| Isolation Forest (`n_estimators=100`, `contamination=0.01`) and normalized anomaly score | Not implemented. The FSM accepts an externally supplied score. |
| Linear Regression oil-pressure virtual sensor | Not implemented. The paper does not specify the training data schema, feature columns, or target units needed to reproduce it. |
| NASA C-MAPSS result reported as 96.2% accuracy | Not reproduced. The current C-MAPSS code is a separate RUL regression baseline; the paper does not define the accuracy label, decision threshold, or evaluation procedure. |
| Scania APS results reported as 99.3% accuracy and 0.2% FPR | Not reproduced. The paper describes APS as air-pressure diagnostic data but says the model uses vibration features; it does not explain how those features are obtained from APS. Its stated 70% training and 20% held-out test partitions also leave 10% unexplained. |
| CWRU result reported as 98.4% accuracy | Not reproduced. The paper does not specify window length/overlap, feature definitions, class mapping, or the five-fold grouping procedure. |
| ISO 10816-6 vibration thresholds, DTC generation, and reported 75 ms latency | Not implemented or independently validated. The paper does not provide deployable threshold values, DTC mappings, or enough benchmark details to reproduce its latency measurement. |
| Maintenance priority formula | Formula implemented; see `maintenance_priority`. It is not connected to a multi-machine scheduler. |

These gaps are documented rather than filled with guessed preprocessing, labels, thresholds, or performance claims. No reported accuracy, false-positive rate, or latency is claimed by this repository.

## Paper alignment and reproduction limits

The current C-MAPSS evaluator predicts capped RUL from the provided training trajectories using a random engine-grouped split; it does not evaluate the official C-MAPSS test trajectories with their separate RUL labels. It is not the paper's 96.2%-accuracy experiment or its oil-pressure virtual sensor.

The paper cites ISO 10816-6 but does not provide enough machine/sensor-specific threshold values here to implement validated ISO limits. The FSM therefore consumes an externally supplied anomaly score instead of applying invented physical vibration cutoffs.

## Datasets

Download benchmark data from the official sources and follow their terms:

- [UCI Scania APS Failure](https://archive.ics.uci.edu/dataset/421/aps+failure+at+scania+trucks)
- [NASA C-MAPSS](https://data.nasa.gov/dataset/cmapss-jet-engine-simulated-data)
- [CWRU Bearing Data Center](https://engineering.case.edu/bearingdatacenter/download-data-file)

Third-party datasets are not redistributed. Place local data under `data/raw/`; that directory, CSV files, and MAT files are ignored by Git.

## Setup and reproduction

Python 3.10 or later is required.

```sh
python3 -m venv .venv
source .venv/bin/activate
python -m pip install -r requirements.txt
PYTHONPATH=src python -m unittest discover -s tests -v
```

After obtaining an official C-MAPSS training file (for example `train_FD001.txt`), run:

```sh
PYTHONPATH=src python -m eval.cmapss_rul data/raw/cmapss/train_FD001.txt
```

The command reports the engine-level split sizes and regression metrics as JSON. It does not download data, substitute synthetic samples, or claim results for Scania APS/CWRU.

## Layout

```text
src/diesel_pdm_fsm/  Unit-labelled sensor model, FSM, maintenance priority, C-MAPSS loader/split
eval/                Dataset evaluation entrypoints
tests/               Focused FSM, priority, and split-leakage tests
data/raw/            Local datasets (ignored; not committed)
```

## Citation

```bibtex
@incollection{simran2026predictive,
  author    = {Simran, Khobait Uddin and Burhanuddin, Liyana Adilla and Saad, Tanjim Shadman and Rosle, Muhammad Hisyam and Nidzam, Nazirul Nazrin Shahrol},
  title     = {Predictive Maintenance for Heavy Diesel Machinery Using Machine Learning Model and Debouncing Finite State Machines},
  booktitle = {Frontiers in Artificial Intelligence and Applications},
  volume    = {430},
  year      = {2026},
  publisher = {IOS Press},
  doi       = {10.3233/FAIA260763},
  url       = {https://doi.org/10.3233/FAIA260763}
}
```

## License

Software in this repository is licensed under MIT; see [LICENSE](LICENSE). The published chapter is separately licensed under CC BY-NC 4.0.
