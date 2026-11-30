import math
import unittest

from diesel_pdm_fsm.fsm import MachineState, SensorReading, SixStateFSM, Thresholds


class SixStateFSMTests(unittest.TestCase):
    def setUp(self):
        self.fsm = SixStateFSM()

    def reading(
        self,
        timestamp,
        *,
        temperature_f=176.0,
        oil_pressure_psi=43.5,
        vibration_rms_mm_s=5.0,
        engine_rpm=1500.0,
        anomaly_score=0.1,
    ):
        return SensorReading(
            timestamp_s=timestamp,
            temperature_f=temperature_f,
            oil_pressure_psi=oil_pressure_psi,
            vibration_rms_mm_s=vibration_rms_mm_s,
            engine_rpm=engine_rpm,
            anomaly_score=anomaly_score,
        )

    def test_warmup_requires_30_seconds_of_stable_readings(self):
        started = self.fsm.update(self.reading(0), start_command=True)
        before_deadline = self.fsm.update(self.reading(29.99))
        ready = self.fsm.update(self.reading(30))

        self.assertEqual(started.state, MachineState.WARMUP)
        self.assertEqual(before_deadline.state, MachineState.WARMUP)
        self.assertEqual(ready.state, MachineState.NORMAL)

    def test_unstable_warmup_restarts_stability_window_without_alerting(self):
        self.fsm.update(self.reading(0), start_command=True)
        unstable = self.fsm.update(self.reading(20, anomaly_score=0.5))
        recovered = self.fsm.update(self.reading(21))
        before_deadline = self.fsm.update(self.reading(50.99))
        ready = self.fsm.update(self.reading(51))

        self.assertNotIn("anomaly_score", unstable.triggered_conditions)
        self.assertEqual(recovered.state, MachineState.WARMUP)
        self.assertEqual(before_deadline.state, MachineState.WARMUP)
        self.assertEqual(ready.state, MachineState.NORMAL)

    def test_warning_escalates_after_1_5_seconds_of_persistent_anomaly(self):
        self.fsm.update(self.reading(0), start_command=True)
        self.fsm.update(self.reading(30))
        warning = self.fsm.update(self.reading(31, anomaly_score=0.5))
        pending = self.fsm.update(self.reading(32.49, anomaly_score=0.5))
        critical = self.fsm.update(self.reading(32.5, anomaly_score=0.5))

        self.assertEqual(warning.state, MachineState.WARNING)
        self.assertEqual(pending.state, MachineState.WARNING)
        self.assertEqual(pending.desired_state, MachineState.CRITICAL)
        self.assertEqual(critical.state, MachineState.CRITICAL)

    def test_warning_clears_when_anomaly_does_not_persist(self):
        self.fsm.update(self.reading(0), start_command=True)
        self.fsm.update(self.reading(30))
        self.fsm.update(self.reading(31, anomaly_score=0.5))

        cleared = self.fsm.update(self.reading(32, anomaly_score=0.1))

        self.assertEqual(cleared.state, MachineState.NORMAL)

    def test_critical_is_latched_until_acknowledged(self):
        self.fsm.update(self.reading(0), start_command=True)
        self.fsm.update(self.reading(30))
        self.fsm.update(self.reading(31, anomaly_score=0.5))
        self.fsm.update(self.reading(32.5, anomaly_score=0.5))

        latched = self.fsm.update(self.reading(33, anomaly_score=0.1))
        acknowledged = self.fsm.update(
            self.reading(34, anomaly_score=0.1),
            operator_acknowledged=True,
        )

        self.assertEqual(latched.state, MachineState.CRITICAL)
        self.assertEqual(acknowledged.state, MachineState.NORMAL)

    def test_shutdown_is_explicit_and_requires_external_reset(self):
        self.fsm.update(self.reading(0), start_command=True)
        self.fsm.update(self.reading(30))
        shutdown = self.fsm.update(self.reading(31), shutdown_triggered=True)
        latched = self.fsm.update(self.reading(32))
        reset = self.fsm.update(self.reading(33), external_reset=True)

        self.assertEqual(shutdown.state, MachineState.SHUTDOWN)
        self.assertEqual(latched.state, MachineState.SHUTDOWN)
        self.assertEqual(reset.state, MachineState.IDLE)

    def test_sensor_values_use_paper_units_and_reject_invalid_anomaly_score(self):
        reading = self.reading(0, temperature_f=212, oil_pressure_psi=30)
        self.assertEqual(reading.temperature_f, 212)
        self.assertEqual(reading.oil_pressure_psi, 30)

        with self.assertRaises(ValueError):
            self.reading(1, anomaly_score=math.nan)
        with self.assertRaises(ValueError):
            self.reading(1, anomaly_score=1.1)

    def test_rejects_anomaly_scores_above_configured_scale(self):
        fsm = SixStateFSM(Thresholds(anomaly_score_max=0.5))
        with self.assertRaisesRegex(ValueError, "configured maximum"):
            fsm.update(self.reading(0, anomaly_score=0.6))

    def test_rejects_non_monotonic_timestamps(self):
        self.fsm.update(self.reading(2), start_command=True)
        with self.assertRaises(ValueError):
            self.fsm.update(self.reading(1))


if __name__ == "__main__":
    unittest.main()
