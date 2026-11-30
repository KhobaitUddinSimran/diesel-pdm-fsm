import math
import unittest

from diesel_pdm_fsm.maintenance import maintenance_priority


class MaintenancePriorityTests(unittest.TestCase):
    def test_calculates_paper_priority_formula(self):
        self.assertAlmostEqual(maintenance_priority(2.5, 0.4, 10), 0.1)

    def test_rejects_values_outside_paper_ranges(self):
        invalid_inputs = (
            (0, 0.5, 10),
            (6, 0.5, 10),
            (2, -0.1, 10),
            (2, 1.1, 10),
            (2, 0.5, 0),
        )
        for inputs in invalid_inputs:
            with self.subTest(inputs=inputs), self.assertRaises(ValueError):
                maintenance_priority(*inputs)

    def test_rejects_non_finite_inputs(self):
        with self.assertRaisesRegex(ValueError, "finite"):
            maintenance_priority(2, 0.5, math.inf)


if __name__ == "__main__":
    unittest.main()
