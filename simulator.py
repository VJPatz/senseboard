from __future__ import annotations

from collections import deque
from datetime import datetime
from typing import Optional

import numpy as np

from config import ANOMALY_SPIKE, MAX_DRIFT, MEAN_REVERSION, COUPLING_STRENGTH, DEFAULT_WINDOW
from sensor_registry import SENSOR_REGISTRY, SensorSpec


class SensorState:
    def __init__(self, spec: SensorSpec, window: int = DEFAULT_WINDOW):
        self.spec    = spec
        self._window = window
        self.values: deque[float]    = deque(maxlen=window)
        self.times:  deque[datetime] = deque(maxlen=window)
        self._drift  = 0.0
        self.anomaly = False

    @property
    def window(self) -> int:
        return self._window

    @window.setter
    def window(self, new_window: int):
        if new_window == self._window:
            return
        self._window = new_window
        self.values  = deque(list(self.values)[-new_window:],  maxlen=new_window)
        self.times   = deque(list(self.times)[-new_window:],   maxlen=new_window)

    @property
    def latest(self) -> Optional[float]:
        return self.values[-1] if self.values else None

    @property
    def delta(self) -> float:
        if len(self.values) < 2:
            return 0.0
        return float(self.values[-1] - self.values[-2])

    def as_series(self) -> tuple[list[float], list[datetime]]:
        return list(self.values), list(self.times)

    def reset(self):
        self.values.clear()
        self.times.clear()
        self._drift = 0.0


class SimulationEngine:
    def __init__(self, sensor_names: list[str], window: int = DEFAULT_WINDOW):
        self.states: dict[str, SensorState] = {}
        self.window = window
        self._tick  = 0
        self._rng   = np.random.default_rng()
        for name in sensor_names:
            self.add_sensor(name)

    def add_sensor(self, name: str):
        if name not in self.states and name in SENSOR_REGISTRY:
            self.states[name] = SensorState(SENSOR_REGISTRY[name], self.window)

    def remove_sensor(self, name: str):
        self.states.pop(name, None)

    def set_anomaly(self, name: str, active: bool):
        if name in self.states:
            self.states[name].anomaly = active

    def set_window(self, window: int):
        self.window = window
        for state in self.states.values():
            state.window = window

    def reset(self):
        for state in self.states.values():
            state.reset()
        self._tick = 0

    @property
    def tick_count(self) -> int:
        return self._tick

    def tick(self, now: Optional[datetime] = None) -> dict[str, float]:
        now = now or datetime.now()
        raw = {name: self._next_raw(state) for name, state in self.states.items()}
        coupled = self._apply_correlations(raw)
        result: dict[str, float] = {}
        for name, val in coupled.items():
            spec = self.states[name].spec
            val  = float(np.clip(val, spec.min_val, spec.max_val))
            self.states[name].values.append(val)
            self.states[name].times.append(now)
            result[name] = val
        self._tick += 1
        return result

    def _next_raw(self, state: SensorState) -> float:
        spec      = state.spec
        base      = state.latest if state.latest is not None else spec.base
        state._drift = state._drift * 0.98 + self._rng.normal(0, spec.drift_rate)
        state._drift = float(np.clip(state._drift, -MAX_DRIFT, MAX_DRIFT))
        spike     = ANOMALY_SPIKE if state.anomaly else 1.0
        noise     = self._rng.normal(0, spec.noise_std * spike)
        reversion = (spec.base - base) * MEAN_REVERSION
        return base + noise + state._drift * 0.1 + reversion

    def _apply_correlations(self, raw: dict[str, float]) -> dict[str, float]:
        coupled = dict(raw)
        for name, val in raw.items():
            spec = SENSOR_REGISTRY[name]
            total_push = 0.0
            for other_name, factor in spec.correlations.items():
                if other_name not in raw:
                    continue
                other_spec  = SENSOR_REGISTRY[other_name]
                other_range = (other_spec.max_val - other_spec.min_val) or 1.0
                norm_dev    = (raw[other_name] - other_spec.base) / other_range
                this_range  = (spec.max_val - spec.min_val) or 1.0
                total_push += norm_dev * factor * this_range * COUPLING_STRENGTH
            coupled[name] = val + total_push
        return coupled

    def replay_from_dataframe(self, df) -> list[str]:
        self.reset()
        loaded: list[str] = []
        times = list(df.index)
        for sensor_name, state in self.states.items():
            if sensor_name not in df.columns:
                continue
            col = df[sensor_name]
            if col.isnull().all():
                continue
            for t, v in zip(times, col):
                try:
                    state.values.append(float(v))
                    state.times.append(t)
                except (ValueError, TypeError):
                    continue
            loaded.append(sensor_name)
        return loaded
