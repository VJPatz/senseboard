DEFAULT_SENSORS     = ["Temperature"]
DEFAULT_WINDOW      = 300
DEFAULT_UPDATE_RATE = 1.0
ANOMALY_SPIKE       = 10.0
MAX_DRIFT           = 5.0
MEAN_REVERSION      = 0.005
COUPLING_STRENGTH   = 0.08

IF_MIN_SAMPLES      = 30
IF_CONTAMINATION    = 0.05
IF_N_ESTIMATORS     = 100
IF_RETRAIN_EVERY    = 20
ZSCORE_THRESHOLD    = 3.0
CORR_MIN_SAMPLES    = 20

ANOMALY_HIGH_THR    = 0.70
ANOMALY_MED_THR     = 0.40

FORECAST_MIN_POINTS = 20
FORECAST_STEPS      = 30

CHART_BG            = "rgba(0,0,0,0)"
CHART_GRID          = "#1e2235"
CHART_TEXT          = "#6b7280"
PLOTLY_TEMPLATE     = "plotly_dark"

ANOMALY_LOG_LIMIT   = 200
MAX_ALERT_DISPLAY   = 6
COLS_PER_ROW        = 4

STATUS_COLORS = {
    "OK":    "#34d399",
    "WARN":  "#fbbf24",
    "ALERT": "#f87171",
    "—":     "#374151",
}

ML_BADGE_CLASS = {
    "High":   "ml-high",
    "Medium": "ml-med",
    "Low":    "ml-low",
}
