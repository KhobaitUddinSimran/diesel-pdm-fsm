from __future__ import annotations

from pathlib import Path

import numpy as np
import pandas as pd
from sklearn.model_selection import GroupShuffleSplit


COLUMNS = [
    "engine_id",
    "cycle",
    "setting_1",
    "setting_2",
    "setting_3",
    *(f"sensor_{number}" for number in range(1, 22)),
]
FEATURE_COLUMNS = [column for column in COLUMNS if column not in {"engine_id"}]


def read_cmapss_training_data(path: str | Path, rul_cap: int = 125) -> pd.DataFrame:
    """Load an official whitespace-delimited NASA C-MAPSS train file."""
    data_path = Path(path)
    if not data_path.is_file():
        raise FileNotFoundError(f"C-MAPSS training file not found: {data_path}")
    if rul_cap <= 0:
        raise ValueError("rul_cap must be positive")

    frame = pd.read_csv(data_path, sep=r"\s+", header=None, names=COLUMNS)
    if frame.shape[1] != len(COLUMNS) or frame.empty:
        raise ValueError(f"expected a non-empty C-MAPSS file with {len(COLUMNS)} columns")
    if frame.isna().any().any():
        raise ValueError("C-MAPSS data contains missing or non-numeric values")
    if not np.isfinite(frame.to_numpy(dtype=float)).all():
        raise ValueError("C-MAPSS data contains non-finite values")
    if (frame["engine_id"] < 1).any() or (frame["cycle"] < 1).any():
        raise ValueError("engine IDs and cycles must be positive")
    if frame.duplicated(["engine_id", "cycle"]).any():
        raise ValueError("C-MAPSS data contains duplicate engine/cycle rows")

    frame["engine_id"] = frame["engine_id"].astype(int)
    frame["cycle"] = frame["cycle"].astype(int)
    last_cycle = frame.groupby("engine_id")["cycle"].transform("max")
    frame["rul"] = (last_cycle - frame["cycle"]).clip(upper=rul_cap)
    return frame


def grouped_engine_split(
    frame: pd.DataFrame,
    test_size: float = 0.25,
    random_state: int = 42,
) -> tuple[pd.DataFrame, pd.DataFrame]:
    """Split complete engines, preventing cycles from one engine crossing sets."""
    if "engine_id" not in frame or "rul" not in frame:
        raise ValueError("frame must contain engine_id and rul columns")
    if not 0 < test_size < 1:
        raise ValueError("test_size must be between zero and one")
    engine_ids = frame["engine_id"].unique()
    if len(engine_ids) < 2:
        raise ValueError("at least two engines are required for a grouped split")

    splitter = GroupShuffleSplit(n_splits=1, test_size=test_size, random_state=random_state)
    train_indices, test_indices = next(
        splitter.split(frame, frame["rul"], groups=frame["engine_id"])
    )
    train = frame.iloc[train_indices].copy()
    test = frame.iloc[test_indices].copy()
    if set(train["engine_id"]).intersection(test["engine_id"]):
        raise RuntimeError("grouped split leaked engine IDs across train and test")
    return train, test
