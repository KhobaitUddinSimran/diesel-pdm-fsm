from __future__ import annotations

import math
from dataclasses import dataclass
from enum import Enum


class MachineState(str, Enum):
    IDLE = "IDLE"
    WARMUP = "WARMUP"
    NORMAL = "NORMAL"
    WARNING = "WARNING"
    CRITICAL = "CRITICAL"
    SHUTDOWN = "SHUTDOWN"


@dataclass(frozen=True)
class SensorReading:
    timestamp_s: float
    temperature_f: float
    oil_pressure_psi: float
    vibration_rms_mm_s: float
    engine_rpm: float
    anomaly_score: float

    def __post_init__(self) -> None:
        values = {
            "timestamp_s": self.timestamp_s,
            "temperature_f": self.temperature_f,
            "oil_pressure_psi": self.oil_pressure_psi,
            "vibration_rms_mm_s": self.vibration_rms_mm_s,
            "engine_rpm": self.engine_rpm,
            "anomaly_score": self.anomaly_score,
        }
        for name, value in values.items():
            if not math.isfinite(value):
                raise ValueError(f"{name} must be finite")
        if self.timestamp_s < 0:
            raise ValueError("timestamp_s must be non-negative")
        if self.temperature_f < -459.67:
            raise ValueError("temperature_f must be at or above absolute zero")
        for name in ("oil_pressure_psi", "vibration_rms_mm_s", "engine_rpm"):
            if values[name] < 0:
                raise ValueError(f"{name} must be non-negative")
        if not 0 <= self.anomaly_score <= 1:
            raise ValueError("anomaly_score must be between 0 and 1")


@dataclass(frozen=True)
class Thresholds:
    anomaly_score_max: float = 1.0
    anomaly_warning_ratio: float = 0.3
    warmup_stable_seconds: float = 30.0
    warning_critical_debounce_seconds: float = 1.5

    def __post_init__(self) -> None:
        values = vars(self)
        if not all(math.isfinite(value) for value in values.values()):
            raise ValueError("all thresholds must be finite")
        if not 0 < self.anomaly_score_max <= 1:
            raise ValueError("anomaly_score_max must be in (0, 1]")
        if not 0 < self.anomaly_warning_ratio <= 1:
            raise ValueError("anomaly_warning_ratio must be in (0, 1]")
        if self.warmup_stable_seconds < 0:
            raise ValueError("warmup_stable_seconds must be non-negative")
        if self.warning_critical_debounce_seconds < 0:
            raise ValueError("warning_critical_debounce_seconds must be non-negative")

    @property
    def anomaly_warning_threshold(self) -> float:
        return self.anomaly_score_max * self.anomaly_warning_ratio


@dataclass(frozen=True)
class FSMResult:
    state: MachineState
    desired_state: MachineState
    changed: bool
    triggered_conditions: tuple[str, ...]


class SixStateFSM:
    """Six-state FSM using paper-described timing and unit-labelled sensor inputs."""

    def __init__(self, thresholds: Thresholds | None = None) -> None:
        self.thresholds = thresholds or Thresholds()
        self.state = MachineState.IDLE
        self._warmup_stable_since_s: float | None = None
        self._warning_since_s: float | None = None
        self._last_timestamp_s: float | None = None

    def update(
        self,
        reading: SensorReading,
        *,
        start_command: bool = False,
        shutdown_triggered: bool = False,
        operator_acknowledged: bool = False,
        external_reset: bool = False,
    ) -> FSMResult:
        if self._last_timestamp_s is not None and reading.timestamp_s < self._last_timestamp_s:
            raise ValueError("sensor timestamps must be non-decreasing")
        if reading.anomaly_score > self.thresholds.anomaly_score_max:
            raise ValueError("anomaly_score exceeds the configured maximum")
        self._last_timestamp_s = reading.timestamp_s

        conditions: list[str] = []
        anomaly_active = reading.anomaly_score >= self.thresholds.anomaly_warning_threshold
        if anomaly_active and self.state in {
            MachineState.NORMAL,
            MachineState.WARNING,
            MachineState.CRITICAL,
        }:
            conditions.append("anomaly_score")
        if start_command:
            conditions.append("start_command")
        if shutdown_triggered:
            conditions.append("shutdown_triggered")
        if operator_acknowledged:
            conditions.append("operator_acknowledged")
        if external_reset:
            conditions.append("external_reset")

        previous_state = self.state
        desired_state = self.state
        next_state = self.state

        if external_reset:
            desired_state = MachineState.IDLE
            next_state = MachineState.IDLE
        elif self.state == MachineState.SHUTDOWN:
            desired_state = MachineState.SHUTDOWN
        elif shutdown_triggered:
            desired_state = MachineState.SHUTDOWN
            next_state = MachineState.SHUTDOWN
        elif self.state == MachineState.CRITICAL:
            if operator_acknowledged:
                desired_state = (
                    MachineState.WARNING if anomaly_active else MachineState.NORMAL
                )
                next_state = desired_state
        elif self.state == MachineState.IDLE:
            if start_command:
                desired_state = MachineState.WARMUP
                next_state = MachineState.WARMUP
        elif self.state == MachineState.WARMUP:
            if reading.engine_rpm <= 0:
                desired_state = MachineState.IDLE
                next_state = MachineState.IDLE
            elif anomaly_active:
                self._warmup_stable_since_s = None
            else:
                if self._warmup_stable_since_s is None:
                    self._warmup_stable_since_s = reading.timestamp_s
                if (
                    reading.timestamp_s - self._warmup_stable_since_s
                    >= self.thresholds.warmup_stable_seconds
                ):
                    desired_state = MachineState.NORMAL
                    next_state = MachineState.NORMAL
        elif self.state == MachineState.NORMAL:
            if anomaly_active:
                desired_state = MachineState.WARNING
                next_state = MachineState.WARNING
        elif self.state == MachineState.WARNING:
            if not anomaly_active:
                desired_state = MachineState.NORMAL
                next_state = MachineState.NORMAL
            elif self._warning_since_s is None:
                self._warning_since_s = reading.timestamp_s
                desired_state = MachineState.CRITICAL
            elif (
                reading.timestamp_s - self._warning_since_s
                >= self.thresholds.warning_critical_debounce_seconds
            ):
                desired_state = MachineState.CRITICAL
                next_state = MachineState.CRITICAL
            else:
                desired_state = MachineState.CRITICAL

        self.state = next_state
        if self.state == MachineState.WARMUP and previous_state != MachineState.WARMUP:
            self._warmup_stable_since_s = (
                reading.timestamp_s if not anomaly_active else None
            )
        elif self.state != MachineState.WARMUP:
            self._warmup_stable_since_s = None

        if self.state == MachineState.WARNING:
            if previous_state != MachineState.WARNING or operator_acknowledged:
                self._warning_since_s = reading.timestamp_s
        else:
            self._warning_since_s = None

        return FSMResult(
            state=self.state,
            desired_state=desired_state,
            changed=self.state != previous_state,
            triggered_conditions=tuple(conditions),
        )
