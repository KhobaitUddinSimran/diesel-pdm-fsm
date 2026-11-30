# Predictive Maintenance for Heavy Diesel Machinery

Official code repository for the published chapter:

> Khobait Uddin Simran, Liyana Adilla Burhanuddin, Tanjim Shadman Saad, Muhammad Hisyam Rosle, and Nazirul Nazrin Shahrol Nidzam. “Predictive Maintenance for Heavy Diesel Machinery Using Machine Learning Model and Debouncing Finite State Machines.” *Frontiers in Artificial Intelligence and Applications*, Vol. 430, SOMET 2026, IOS Press. [DOI: 10.3233/FAIA260763](https://doi.org/10.3233/FAIA260763) · [CC BY-NC 4.0](https://creativecommons.org/licenses/by-nc/4.0/)

## What is implemented

- A six-state (`IDLE`, `WARMUP`, `NORMAL`, `WARNING`, `CRITICAL`, `SHUTDOWN`) FSM with sensor inputs in the units listed by the paper: temperature in °F, oil pressure in PSI, vibration RMS velocity in mm/s, engine speed in RPM, and elapsed time in seconds. The caller supplies a normalized anomaly score; this repository does not yet include a model that generates it.
- The FSM requires 30 seconds with engine RPM above zero and the anomaly score below threshold before leaving WARMUP. It escalates WARNING to CRITICAL after 1.5 seconds of persistent anomaly, keeps CRITICAL latched until acknowledgement, and returns to WARNING if the anomaly remains active when acknowledged. Shutdown is an explicit input and remains latched until an external reset.
- A NASA C-MAPSS remaining-useful-life baseline using linear regression. The evaluation split holds out complete engine IDs with `GroupShuffleSplit`, so cycles from one engine cannot appear in both train and test.
- Strict input validation and tests. Evaluation requires an actual dataset path and fails explicitly when the file is absent; there is no generated/synthetic-data fallback.

The FSM's default anomaly threshold is 0.3 of a configured maximum score of 1.0, following the paper's stated ratio. The paper does not fully specify how `s_max` is obtained or provide a deployable anomaly model here; calibrate this input and all timing for the target system. This is not a safety-rated shutdown controller.

## Current research scope

This repository consolidates the reusable six-state/debounce concept from the account owner's YSMAI prototype in [AI-submissions-2025](https://github.com/KhobaitUddinSimran/AI-submissions-2025). The source prototype is HVAC-oriented and uses simulated temperatures; its HVAC simulator, generated data, Firebase/frontend code, and pre-trained binary models are intentionally not presented as diesel benchmarks here. No files in the source repository were changed.

The paper discusses a hybrid ensemble involving Random Forest, Isolation Forest, and Linear Regression. This checkout currently implements the FSM and a grouped-split C-MAPSS linear-regression baseline only. Scania APS and CWRU-specific training/evaluation pipelines and a full reproduction of the published ensemble are not yet implemented. No accuracy or benchmark results are claimed here.

## Paper alignment and reproduction limits

The published paper reports results for Random Forest classification, Isolation Forest anomaly detection, and Linear Regression oil-pressure forecasting. The repository's current linear-regression evaluator predicts capped RUL from C-MAPSS training trajectories; it is not the paper's oil-pressure model. It uses a random engine-grouped split of the provided training file and does not evaluate the official C-MAPSS test trajectories with their separate RUL labels.

The paper describes Scania APS as air-pressure failure data, while also describing vibration-derived features for its Scania results. Those modalities are not reconciled in the paper's implementation details. This repository does not infer a vibration mapping from APS columns or claim to reproduce those results. The paper cites ISO 10816-6 but does not provide enough machine/sensor-specific threshold values here to implement validated ISO limits; the FSM therefore consumes an externally supplied anomaly score instead of applying invented physical vibration cutoffs.

The current checkout does not implement the Random Forest or Isolation Forest models, Scania APS/CWRU evaluation, SMOTE training pipeline, oil-pressure forecasting, DTC generation, maintenance scheduling, dashboard/cloud persistence, or the paper's reported accuracy, false-positive rate, or latency results. Those results are paper-reported and have not been independently reproduced by this repository.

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
src/diesel_pdm_fsm/  Unit-labelled sensor model, FSM, C-MAPSS loader/split
eval/                Dataset evaluation entrypoints
tests/               Focused unit and split-leakage tests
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
