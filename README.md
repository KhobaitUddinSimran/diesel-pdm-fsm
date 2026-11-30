# Predictive Maintenance for Heavy Diesel Machinery

Official code repository for the published chapter:

> Khobait Uddin Simran, Liyana Adilla Burhanuddin, Tanjim Shadman Saad, Muhammad Hisyam Rosle, and Nazirul Nazrin Shahrol Nidzam. “Predictive Maintenance for Heavy Diesel Machinery Using Machine Learning Model and Debouncing Finite State Machines.” *Frontiers in Artificial Intelligence and Applications*, Vol. 430, SOMET 2026, IOS Press. [DOI: 10.3233/FAIA260763](https://doi.org/10.3233/FAIA260763) · [CC BY-NC 4.0](https://creativecommons.org/licenses/by-nc/4.0/)

## What is implemented

- A six-state (`IDLE`, `WARMUP`, `NORMAL`, `WARNING`, `CRITICAL`, `SHUTDOWN`) temporal debouncing FSM. Its input dataclass names physical units explicitly: coolant temperature in °C, oil pressure in kPa, RMS vibration velocity in mm/s, electrical voltage in V, engine speed in RPM, and monotonic elapsed time in seconds.
- A NASA C-MAPSS remaining-useful-life baseline using linear regression. The evaluation split holds out complete engine IDs with `GroupShuffleSplit`, so cycles from one engine cannot appear in both train and test.
- Strict input validation and tests. Evaluation requires an actual dataset path and fails explicitly when the file is absent; there is no generated/synthetic-data fallback.

The FSM defaults are example configuration values, not universal maintenance limits or a safety-rated shutdown controller. Calibrate them against the specific engine, sensor installation, units, and applicable maintenance guidance before interpreting results.

## Current research scope

This repository consolidates the reusable six-state/debounce concept from the account owner's YSMAI prototype in [AI-submissions-2025](https://github.com/KhobaitUddinSimran/AI-submissions-2025). The source prototype is HVAC-oriented and uses simulated temperatures; its HVAC simulator, generated data, Firebase/frontend code, and pre-trained binary models are intentionally not presented as diesel benchmarks here. No files in the source repository were changed.

The paper discusses a hybrid ensemble involving Random Forest, Isolation Forest, and Linear Regression. This checkout currently implements the FSM and a grouped-split C-MAPSS linear-regression baseline only. Scania APS and CWRU-specific training/evaluation pipelines and a full reproduction of the published ensemble are not yet implemented. No accuracy or benchmark results are claimed here.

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
