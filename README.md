# Predictive Maintenance for Heavy Diesel Machinery Using Machine Learning Model and Debouncing Finite State Machines

**Authors:** Khobait Uddin Simran, Liyana Adilla Burhanuddin, Tanjim Shadman Saad, Muhammad Hisyam Rosle, Nazirul Nazrin Shahrol Nidzam

> **Published paper:** [Read the open-access chapter (DOI: 10.3233/FAIA260763)](https://doi.org/10.3233/FAIA260763) — *Frontiers in Artificial Intelligence and Applications*, Vol. 430, SOMET 2026, IOS Press. The paper is published under [CC BY-NC 4.0](https://creativecommons.org/licenses/by-nc/4.0/).

## Overview

This work presents a hybrid predictive-maintenance approach for heavy diesel machinery. It integrates a multi-model machine-learning ensemble—Random Forest, Isolation Forest, and Linear Regression—with a 6-state temporal debouncing Finite State Machine (FSM). Vibration evaluation uses thresholds based on ISO 10816-6.

## Benchmark datasets

The study references these third-party benchmark datasets:

- [UCI Scania APS Failure dataset](https://archive.ics.uci.edu/dataset/421/aps+failure+at+scania+trucks)
- [NASA C-MAPSS aircraft engine simulator data](https://data.nasa.gov/dataset/cmapss-jet-engine-simulated-data)
- [Case Western Reserve University (CWRU) Bearing Data Center](https://engineering.case.edu/bearingdatacenter/download-data-file)

**Dataset notice:** Third-party datasets are not redistributed in this repository. Please obtain each dataset from its official source and follow its respective terms of use.

## Planned repository structure

The following layout is planned; these directories may not exist yet:

```text
diesel-pdm-fsm/
├── src/       # Model and FSM implementation
├── configs/   # Experiment and model configuration
├── eval/      # Evaluation and benchmark results
└── scripts/   # Reproducible benchmark utilities
```

## Code & Reproduction

*Code cleanup and reproducible benchmark scripts are being uploaded—do not fabricate file paths or unverified commands.*

No reproduction commands or implementation file paths are documented until the corresponding code is available and verified.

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

The repository's software is licensed under the MIT License; see [LICENSE](LICENSE). The published paper has its own CC BY-NC 4.0 license, as noted above.
