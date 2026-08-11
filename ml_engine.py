from __future__ import annotations

from dataclasses import dataclass
from typing import Optional

import numpy as np

from config import (
    IF_MIN_SAMPLES, IF_CONTAMINATION, IF_N_ESTIMATORS, IF_RETRAIN_EVERY,
    ZSCORE_THRESHOLD, CORR_MIN_SAMPLES, ANOMALY_HIGH_THR, ANOMALY_MED_THR,
    FORECAST_MIN_POINTS, FORECAST_STEPS,
)

try:
    from sklearn.ensemble import IsolationForest
    from sklearn.preprocessing import StandardScaler
    SKLEARN_AVAILABLE = True
except ImportError:
    SKLEARN_AVAILABLE = False


@dataclass
class AnomalyResult:
    score:       float
    is_anomaly:  bool
    z_score:     float
    confidence:  str


class AnomalyDetector:
    def __init__(self, n_estimators: int = IF_N_ESTIMATORS):
        self.n_estimators       = n_estimators
        self._models:     dict  = {}
        self._scalers:    dict  = {}
        self._ticks_since: dict[str, int] = {}

    def score(self, sensor_name: str, history: list[float], threshold_z: float = ZSCORE_THRESHOLD) -> AnomalyResult:
        if len(history) < 3:
            return AnomalyResult(0.0, False, 0.0, "Low")
        arr  = np.array(history, dtype=float)
        mean = arr[:-1].mean()
        std  = arr[:-1].std() + 1e-9
        z    = float(abs((arr[-1] - mean) / std))
        if SKLEARN_AVAILABLE and len(history) >= IF_MIN_SAMPLES:
            score_val = self._if_score(sensor_name, arr)
        else:
            score_val = float(np.clip(z / (threshold_z * 2.0), 0.0, 1.0))
        is_anomaly = z > threshold_z or score_val > ANOMALY_HIGH_THR
        confidence = "High" if score_val > ANOMALY_HIGH_THR else ("Medium" if score_val > ANOMALY_MED_THR else "Low")
        return AnomalyResult(round(score_val, 4), is_anomaly, round(z, 3), confidence)

    def _if_score(self, name: str, arr: np.ndarray) -> float:
        since = self._ticks_since.get(name, IF_RETRAIN_EVERY + 1)
        if since > IF_RETRAIN_EVERY or name not in self._models:
            self._train(name, arr[:-1])
            self._ticks_since[name] = 0
        else:
            self._ticks_since[name] = since + 1
        X_sc   = self._scalers[name].transform(arr[-1].reshape(1, -1))
        margin = float(self._models[name].decision_function(X_sc)[0])
        return float(np.clip(1.0 - (margin + 0.5), 0.0, 1.0))

    def _train(self, name: str, arr: np.ndarray):
        X      = arr.reshape(-1, 1)
        scaler = StandardScaler()
        X_sc   = scaler.fit_transform(X)
        model  = IsolationForest(n_estimators=self.n_estimators, contamination=IF_CONTAMINATION, random_state=42)
        model.fit(X_sc)
        self._models[name]  = model
        self._scalers[name] = scaler


@dataclass
class CorrelationPair:
    sensor_a:  str
    sensor_b:  str
    pearson_r: float
    strength:  str
    direction: str


class CorrelationEngine:
    def compute_matrix(self, data: dict[str, list[float]]) -> tuple[np.ndarray, list[str]]:
        valid = {k: v for k, v in data.items() if len(v) >= CORR_MIN_SAMPLES}
        names = list(valid.keys())
        if len(names) < 2:
            return np.array([[1.0]]), names
        min_len = min(len(v) for v in valid.values())
        mat  = np.array([valid[n][-min_len:] for n in names])
        return np.corrcoef(mat), names

    def top_pairs(self, data: dict[str, list[float]], top_n: int = 10) -> list[CorrelationPair]:
        corr, names = self.compute_matrix(data)
        if len(names) < 2:
            return []
        pairs: list[CorrelationPair] = []
        for i in range(len(names)):
            for j in range(i + 1, len(names)):
                r = float(corr[i, j])
                if np.isnan(r):
                    continue
                ar = abs(r)
                pairs.append(CorrelationPair(
                    sensor_a  = names[i],
                    sensor_b  = names[j],
                    pearson_r = round(r, 3),
                    strength  = "Strong" if ar > 0.7 else ("Moderate" if ar > 0.4 else "Weak"),
                    direction = "Positive" if r >= 0 else "Negative",
                ))
        pairs.sort(key=lambda p: abs(p.pearson_r), reverse=True)
        return pairs[:top_n]


@dataclass
class ForecastResult:
    steps:       list[float]
    lower:       list[float]
    upper:       list[float]
    slope:       float
    r_squared:   float
    trend_label: str


class TrendForecaster:
    def forecast(self, values: list[float], steps: int = FORECAST_STEPS) -> Optional[ForecastResult]:
        n = len(values)
        if n < FORECAST_MIN_POINTS:
            return None
        arr = np.array(values, dtype=float)
        x   = np.arange(n, dtype=float)
        xm, ym = x.mean(), arr.mean()
        ss_xy  = ((x - xm) * (arr - ym)).sum()
        ss_xx  = ((x - xm) ** 2).sum() + 1e-12
        slope  = ss_xy / ss_xx
        intercept = ym - slope * xm
        y_hat  = intercept + slope * x
        ss_res = ((arr - y_hat) ** 2).sum()
        ss_tot = ((arr - ym) ** 2).sum() + 1e-12
        r2     = float(np.clip(1.0 - ss_res / ss_tot, 0.0, 1.0))
        s2     = ss_res / max(n - 2, 1)
        x_fut  = np.arange(n, n + steps, dtype=float)
        y_fut  = intercept + slope * x_fut
        se     = np.sqrt(s2 * (1.0 + 1.0/n + (x_fut - xm)**2 / ss_xx))
        lower  = y_fut - 1.96 * se
        upper  = y_fut + 1.96 * se
        sig    = arr.std() + 1e-9
        label  = "Rising" if slope > 0.05 * sig else ("Falling" if slope < -0.05 * sig else "Stable")
        return ForecastResult(
            steps       = [round(float(v), 4) for v in y_fut],
            lower       = [round(float(v), 4) for v in lower],
            upper       = [round(float(v), 4) for v in upper],
            slope       = round(float(slope), 6),
            r_squared   = round(r2, 4),
            trend_label = label,
        )


@dataclass
class RollingStats:
    mean:        float
    std:         float
    min:         float
    max:         float
    p5:          float
    p95:         float
    count:       int
    value_range: float


def compute_stats(values: list[float]) -> Optional[RollingStats]:
    if not values:
        return None
    arr = np.array(values, dtype=float)
    return RollingStats(
        mean        = round(float(arr.mean()), 4),
        std         = round(float(arr.std()),  4),
        min         = round(float(arr.min()),  4),
        max         = round(float(arr.max()),  4),
        p5          = round(float(np.percentile(arr, 5)),  4),
        p95         = round(float(np.percentile(arr, 95)), 4),
        count       = len(arr),
        value_range = round(float(arr.max() - arr.min()), 4),
    )


def zscore_alert(values: list[float], threshold: float = ZSCORE_THRESHOLD) -> bool:
    if len(values) < 5:
        return False
    arr  = np.array(values, dtype=float)
    mean = arr[:-1].mean()
    std  = arr[:-1].std() + 1e-9
    return bool(abs((arr[-1] - mean) / std) > threshold)
