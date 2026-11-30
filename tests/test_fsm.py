import math
import unittest

from diesel_pdm_fsm.fsm import MachineState, SensorReading, SixStateFSM, Thresholds


class SixStateFSMTests(unittest.TestCase):
    def setUp(self):
        self.fsm = SixStateFSM(Thresholds(debounce_seconds=1.5))

    def reading(
        self,
        timestamp,
        *,
        coolant_temp_c=80.0,
        oil_pressure_kpa=300.0,
        vibration_rms_mm_s=5.0,
        system_voltage_v=13.0,
        engine_rpm=1500.0,
    ):
        return SensorReading(
            timestamp_s=timestamp,
            coolant_temp_c=coolant_temp_c,
            oil_pressure_kpa=oil_pressure_kpa,
            vibration_rms_mm_s=vibration_rms_mm_s,
            system_voltage_v=system_voltage_v,
            engine_rpm=engine_rpm,
        )

    def test_temperature_and_vibration_are_independent_channels(self):
        hot = self.fsm.update(self.reading(0, coolant_temp_c=110.0))
        self.assertEqual(hot.desired_state, MachineState.CRITICAL)
        self.assertIn("coolant_temperature_c", hot.triggered_conditions)
        self.assertNotIn("vibration_rms_mm_s", hot.triggered_conditions)

        vibrating = self.fsm.update(
            self.reading(1, coolant_temp_c=80.0, vibration_rms_mm_s=29.0)
        )
        self.assertEqual(vibrating.desired_state, MachineState.CRITICAL)
        self.assertIn("vibration_rms_mm_s", vibrating.triggered_conditions)
        self.assertNotIn("coolant_temperature_c", vibrating.triggered_conditions)

    def test_state_change_waits_for_debounce_interval(self):
        first = self.fsm.update(self.reading(0))
        second = self.fsm.update(self.reading(1.49))
        third = self.fsm.update(self.reading(1.5))

        self.assertEqual(first.state, MachineState.IDLE)
        self.assertFalse(first.changed)
        self.assertFalse(second.changed)
        self.assertTrue(third.changed)
        self.assertEqual(third.state, MachineState.NORMAL)

    def test_pending_transition_is_cancelled_when_condition_clears(self):
        self.fsm.update(self.reading(0, coolant_temp_c=106.0))
        cancelled = self.fsm.update(self.reading(1, coolant_temp_c=80.0))
        result = self.fsm.update(self.reading(2.4, coolant_temp_c=80.0))

        self.assertEqual(cancelled.desired_state, MachineState.NORMAL)
        self.assertFalse(result.changed)
        self.assertEqual(result.state, MachineState.IDLE)

    def test_rejects_non_finite_sensor_values(self):
        with self.assertRaises(ValueError):
            self.reading(0, vibration_rms_mm_s=math.nan)

    def test_rejects_non_monotonic_timestamps(self):
        self.fsm.update(self.reading(2.0))
        with self.assertRaises(ValueError):
            self.fsm.update(self.reading(1.0))


if __name__ == "__main__":
    unittest.main()
