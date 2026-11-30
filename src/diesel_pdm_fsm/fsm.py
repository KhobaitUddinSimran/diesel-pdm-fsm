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
    coolant_temp_c: float
    oil_pressure_kpa: float
    vibration_rms_mm_s: float
    system_voltage_v: float
    engine_rpm: float

    def __post_init__(self) -> None:
        values = {
            "timestamp_s": self.timestamp_s,
            "coolant_temp_c": self.coolant_temp_c,
            "oil_pressure_kpa": self.oil_pressure_kpa,
            "vibration_rms_mm_s": self.vibration_rms_mm_s,
            "system_voltage_v": self.system_voltage_v,
            "engine_rpm": self.engine_rpm,
        }
        for name, value in values.items():
            if not math.isfinite(value):
                raise ValueError(f"{name} must be finite")
        if self.timestamp_s < 0:
            raise ValueError("timestamp_s must be non-negative")
        if self.coolant_temp_c < -273.15:
            raise ValueError("coolant_temp_c must be at or above absolute zero")
        for name in ("oil_pressure_kpa", "vibration_rms_mm_s", "system_voltage_v", "engine_rpm"):
            if values[name] < 0:
                raise ValueError(f"{name} must be non-negative")


@dataclass(frozen=True)
class Thresholds:
    coolant_warmup_c: float = 71.1
    coolant_warning_c: float = 105.0
    coolant_critical_c: float = 108.0
    coolant_shutdown_c: float = 115.0
    oil_pressure_warning_kpa: float = 172.4
    oil_pressure_critical_kpa: float = 103.4
    vibration_warning_mm_s: float = 18.0
    vibration_critical_mm_s: float = 28.0
    voltage_warning_low_v: float = 11.5
    voltage_critical_low_v: float = 10.5
    voltage_warning_high_v: float = 14.8
    debounce_seconds: float = 1.5

    def __post_init__(self) -> None:
        values = vars(self)
        if not all(math.isfinite(value) for value in values.values()):
            raise ValueError("all thresholds must be finite")
        if not (
            self.coolant_warmup_c < self.coolant_warning_c
            < self.coolant_critical_c < self.coolant_shutdown_c
        ):
            raise ValueError("coolant thresholds must be strictly increasing")
        if not 0 < self.oil_pressure_critical_kpa < self.oil_pressure_warning_kpa:
            raise ValueError("oil pressure thresholds must be positive and ordered")
        if not 0 < self.vibration_warning_mm_s < self.vibration_critical_mm_s:
            raise ValueError("vibration thresholds must be positive and ordered")
        if not 0 < self.voltage_critical_low_v < self.voltage_warning_low_v < self.voltage_warning_high_v:
            raise ValueError("voltage thresholds must be positive and ordered")
        if self.debounce_seconds < 0:
            raise ValueError("debounce_seconds must be non-negative")


@dataclass(frozen=True)
class FSMResult:
    state: MachineState
    desired_state: MachineState
    changed: bool
    triggered_conditions: tuple[str, ...]


class SixStateFSM:
    """Temporal debouncer for explicitly unit-labelled diesel sensor readings."""

    _SEVERITY = {
        MachineState.IDLE: 0,
        MachineState.WARMUP: 1,
        MachineState.NORMAL: 2,
        MachineState.WARNING: 3,
        MachineState.CRITICAL: 4,
        MachineState.SHUTDOWN: 5,
    }

    def __init__(self, thresholds: Thresholds | None = None) -> None:
        self.thresholds = thresholds or Thresholds()
        self.state = MachineState.IDLE
        self._pending_state: MachineState | None = None
        self._pending_since_s: float | None = None
        self._last_timestamp_s: float | None = None

    def update(self, reading: SensorReading) -> FSMResult:
        if self._last_timestamp_s is not None and reading.timestamp_s < self._last_timestamp_s:
            raise ValueError("sensor timestamps must be non-decreasing")
        self._last_timestamp_s = reading.timestamp_s

        desired_state, conditions = self._desired_state(reading)
        changed = False

        if desired_state == self.state:
            self._clear_pending()
        elif self._pending_state != desired_state:
            if self.thresholds.debounce_seconds == 0:
                self.state = desired_state
                changed = True
                self._clear_pending()
            else:
                self._pending_state = desired_state
                self._pending_since_s = reading.timestamp_s
        else:
            assert self._pending_since_s is not None
            if reading.timestamp_s - self._pending_since_s >= self.thresholds.debounce_seconds:
                self.state = desired_state
                changed = True
                self._clear_pending()

        return FSMResult(
            state=self.state,
            desired_state=desired_state,
            changed=changed,
            triggered_conditions=conditions,
        )

    def _desired_state(self, reading: SensorReading) -> tuple[MachineState, tuple[str, ...]]:
        thresholds = self.thresholds
        states = [MachineState.NORMAL]
        conditions: list[str] = []

        if reading.coolant_temp_c >= thresholds.coolant_shutdown_c:
            states.append(MachineState.SHUTDOWN)
            conditions.append("coolant_temperature_c")
        elif reading.coolant_temp_c >= thresholds.coolant_critical_c:
            states.append(MachineState.CRITICAL)
            conditions.append("coolant_temperature_c")
        elif reading.coolant_temp_c >= thresholds.coolant_warning_c:
            states.append(MachineState.WARNING)
            conditions.append("coolant_temperature_c")

        if reading.engine_rpm > 0 and reading.oil_pressure_kpa <= thresholds.oil_pressure_critical_kpa:
            states.append(MachineState.CRITICAL)
            conditions.append("oil_pressure_kpa")
        elif reading.engine_rpm > 0 and reading.oil_pressure_kpa <= thresholds.oil_pressure_warning_kpa:
            states.append(MachineState.WARNING)
            conditions.append("oil_pressure_kpa")

        if reading.vibration_rms_mm_s >= thresholds.vibration_critical_mm_s:
            states.append(MachineState.CRITICAL)
            conditions.append("vibration_rms_mm_s")
        elif reading.vibration_rms_mm_s >= thresholds.vibration_warning_mm_s:
            states.append(MachineState.WARNING)
            conditions.append("vibration_rms_mm_s")

        if reading.system_voltage_v <= thresholds.voltage_critical_low_v:
            states.append(MachineState.CRITICAL)
            conditions.append("system_voltage_v")
        elif (
            reading.system_voltage_v <= thresholds.voltage_warning_low_v
            or reading.system_voltage_v >= thresholds.voltage_warning_high_v
        ):
            states.append(MachineState.WARNING)
            conditions.append("system_voltage_v")

        if len(states) == 1:
            if reading.engine_rpm <= 0:
                return MachineState.IDLE, ()
            if reading.coolant_temp_c < thresholds.coolant_warmup_c:
                return MachineState.WARMUP, ()

        return max(states, key=self._SEVERITY.__getitem__), tuple(conditions)

    def _clear_pending(self) -> None:
        self._pending_state = None
        self._pending_since_s = None
