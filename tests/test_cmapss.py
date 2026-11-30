import tempfile
import unittest
from pathlib import Path

from diesel_pdm_fsm.cmapss import (
    COLUMNS,
    grouped_engine_split,
    read_cmapss_training_data,
)


def write_cmapss_fixture(path, engine_count=4, cycles=3):
    lines = []
    for engine_id in range(1, engine_count + 1):
        for cycle in range(1, cycles + 1):
            values = [engine_id, cycle, 0.1, 0.2, 0.3]
            values.extend(float(engine_id * 10 + cycle + sensor) for sensor in range(21))
            lines.append(" ".join(map(str, values)))
    path.write_text("\n".join(lines) + "\n")


class CMapssTests(unittest.TestCase):
    def test_loader_adds_remaining_life_per_engine(self):
        with tempfile.TemporaryDirectory() as directory:
            path = Path(directory) / "train_FD001.txt"
            write_cmapss_fixture(path)

            frame = read_cmapss_training_data(path)

        self.assertEqual(len(frame), 12)
        first_engine = frame[frame["engine_id"] == 1]
        self.assertEqual(first_engine["rul"].tolist(), [2, 1, 0])
        self.assertEqual(len(COLUMNS), 26)

    def test_group_split_has_no_engine_overlap(self):
        with tempfile.TemporaryDirectory() as directory:
            path = Path(directory) / "train_FD001.txt"
            write_cmapss_fixture(path)
            frame = read_cmapss_training_data(path)

        train, test = grouped_engine_split(
            frame, test_size=0.5, random_state=17
        )

        self.assertTrue(set(train["engine_id"]).isdisjoint(set(test["engine_id"])))
        self.assertEqual(set(train["engine_id"]) | set(test["engine_id"]), {1, 2, 3, 4})

    def test_missing_dataset_fails_instead_of_generating_synthetic_rows(self):
        with self.assertRaises(FileNotFoundError):
            read_cmapss_training_data("/does/not/exist/train_FD001.txt")

    def test_duplicate_engine_cycle_rows_are_rejected(self):
        with tempfile.TemporaryDirectory() as directory:
            path = Path(directory) / "train_FD001.txt"
            write_cmapss_fixture(path, engine_count=2, cycles=2)
            with path.open("a") as stream:
                stream.write(path.read_text().splitlines()[0] + "\n")

            with self.assertRaisesRegex(ValueError, "duplicate"):
                read_cmapss_training_data(path)


if __name__ == "__main__":
    unittest.main()
