from __future__ import annotations

import argparse
import json

from sklearn.linear_model import LinearRegression
from sklearn.metrics import mean_absolute_error, mean_squared_error, r2_score

from diesel_pdm_fsm.cmapss import FEATURE_COLUMNS, grouped_engine_split, read_cmapss_training_data


def evaluate(path: str, test_size: float = 0.25, random_state: int = 42, rul_cap: int = 125) -> dict:
    frame = read_cmapss_training_data(path, rul_cap=rul_cap)
    train, test = grouped_engine_split(
        frame,
        test_size=test_size,
        random_state=random_state,
    )

    model = LinearRegression()
    model.fit(train[FEATURE_COLUMNS], train["rul"])
    predictions = model.predict(test[FEATURE_COLUMNS])

    return {
        "dataset": "NASA C-MAPSS training data",
        "split": "GroupShuffleSplit by engine_id",
        "train_engines": int(train["engine_id"].nunique()),
        "test_engines": int(test["engine_id"].nunique()),
        "train_rows": int(len(train)),
        "test_rows": int(len(test)),
        "rul_cap_cycles": rul_cap,
        "mae_cycles": float(mean_absolute_error(test["rul"], predictions)),
        "rmse_cycles": float(mean_squared_error(test["rul"], predictions) ** 0.5),
        "r2": float(r2_score(test["rul"], predictions)),
    }


def main() -> None:
    parser = argparse.ArgumentParser(description="Evaluate a linear RUL baseline on NASA C-MAPSS.")
    parser.add_argument("train_file", help="Path to an official train_FD001.txt-style C-MAPSS file")
    parser.add_argument("--test-size", type=float, default=0.25)
    parser.add_argument("--random-state", type=int, default=42)
    parser.add_argument("--rul-cap", type=int, default=125)
    args = parser.parse_args()
    print(json.dumps(evaluate(args.train_file, args.test_size, args.random_state, args.rul_cap), indent=2))


if __name__ == "__main__":
    main()
