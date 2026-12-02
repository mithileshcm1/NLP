"""
forecast_analysis.py - Turns a multi-day WeatherOutlook into structured facts.

The output (ForecastSummary + OutlookImplication list) is consumed by the
planting decision, the crop engine and the NLG report. Thresholds reuse
config.py plus the IMD 24-hour rainfall categories.
"""

from __future__ import annotations

from dataclasses import dataclass, field

from config import DEFAULT_THRESHOLDS, Thresholds
from weather_outlook import OutlookDay, WeatherOutlook

# IMD 24-hour rainfall categories (mm). Reference: IMD_RAIN.
IMD_CATEGORIES: tuple[tuple[float, str], ...] = (
    (0.1, "No rain"),
    (2.5, "Very light rain"),
    (15.6, "Light rain"),
    (64.5, "Moderate rain"),
    (115.6, "Heavy rain"),
    (204.5, "Very heavy rain"),
)
IMD_EXTREME = "Extremely heavy rain"
RAINY_DAY_MM = 2.5        # IMD rainy-day definition
HEAVY_RAIN_MM = 64.5      # IMD "heavy" lower bound
HOT_DAY_C = 35.0          # illustrative heat-stress threshold for daily maximum
STRONG_WIND_KMH = DEFAULT_THRESHOLDS.wind_speed.cut_points[1]       # 25 km/h
VERY_STRONG_WIND_KMH = DEFAULT_THRESHOLDS.wind_speed.cut_points[2]  # 40 km/h


def imd_category(rain_mm: float | None) -> str:
    if rain_mm is None:
        return "Unknown"
    for upper, label in IMD_CATEGORIES:
        if rain_mm < upper:
            return label
    return IMD_EXTREME


def _trend(values: list[float]) -> tuple[str, float]:
    """Least-squares slope per day; classified as rising / falling / steady."""
    n = len(values)
    if n < 3:
        return "insufficient data", 0.0
    xs = range(n)
    mx, my = (n - 1) / 2, sum(values) / n
    denom = sum((x - mx) ** 2 for x in xs)
    slope = sum((x - mx) * (y - my) for x, y in zip(xs, values)) / denom
    return slope_label(slope, values), slope


def slope_label(slope: float, values: list[float]) -> str:
    spread = max(values) - min(values)
    tolerance = max(0.3, 0.1 * spread)
    if slope > tolerance:
        return "rising"
    if slope < -tolerance:
        return "falling"
    return "steady"


@dataclass(frozen=True)
class OutlookImplication:
    key: str            # identifier used to select NLG templates
    kind: str           # "risk" | "favourable" | "info"
    priority: str       # High / Medium / Low
    facts: dict = field(default_factory=dict)


@dataclass(frozen=True)
class ForecastSummary:
    horizon: int
    total_rain: float | None
    rainy_days: int
    heavy_rain_days: int
    max_daily_rain: float | None
    wettest_day: OutlookDay | None
    longest_dry_spell: int
    temp_max: float | None
    temp_min: float | None
    mean_temp: float | None
    mean_max: float | None
    hot_days: int
    frost_nights: int
    strong_wind_days: int
    very_strong_wind_days: int
    max_wind: float | None
    mean_humidity: float | None
    temperature_trend: str
    humidity_trend: str
    wind_trend: str
    rain_previous_24h: float | None
    rain_next_24h: float | None
    soil_moisture: float | None
    soil_temperature: float | None
    complete: bool          # all core daily values present
    implications: tuple[OutlookImplication, ...]


def _vals(days, attr) -> list[float]:
    return [getattr(d, attr) for d in days if getattr(d, attr) is not None]


def summarise_outlook(outlook: WeatherOutlook, thresholds: Thresholds = DEFAULT_THRESHOLDS) -> ForecastSummary:
    days = list(outlook.days)
    rain = _vals(days, "rainfall")
    tmax, tmin = _vals(days, "temp_max"), _vals(days, "temp_min")
    means = [d.mean_temperature for d in days if d.mean_temperature is not None]
    hum, wind = _vals(days, "humidity"), _vals(days, "wind_max")

    complete = bool(days) and all(len(v) == len(days) for v in (rain, tmax, tmin, hum, wind))

    longest = current = 0
    for d in days:
        if d.rainfall is not None and d.rainfall < RAINY_DAY_MM:
            current += 1
            longest = max(longest, current)
        else:
            current = 0

    wettest = max((d for d in days if d.rainfall is not None), key=lambda d: d.rainfall, default=None)
    summary = dict(
        horizon=len(days),
        total_rain=round(sum(rain), 1) if rain else None,
        rainy_days=sum(1 for r in rain if r >= RAINY_DAY_MM),
        heavy_rain_days=sum(1 for r in rain if r >= HEAVY_RAIN_MM),
        max_daily_rain=max(rain) if rain else None,
        wettest_day=wettest,
        longest_dry_spell=longest,
        temp_max=max(tmax) if tmax else None,
        temp_min=min(tmin) if tmin else None,
        mean_temp=round(sum(means) / len(means), 1) if means else None,
        mean_max=round(sum(tmax) / len(tmax), 1) if tmax else None,
        hot_days=sum(1 for t in tmax if t >= HOT_DAY_C),
        frost_nights=sum(1 for t in tmin if t <= thresholds.frost_risk_temperature),
        strong_wind_days=sum(1 for w in wind if w >= STRONG_WIND_KMH),
        very_strong_wind_days=sum(1 for w in wind if w >= VERY_STRONG_WIND_KMH),
        max_wind=max(wind) if wind else None,
        mean_humidity=round(sum(hum) / len(hum)) if hum else None,
        temperature_trend=_trend(tmax)[0],
        humidity_trend=_trend(hum)[0],
        wind_trend=_trend(wind)[0],
        rain_previous_24h=outlook.rainfall_previous_24h,
        rain_next_24h=outlook.rainfall_next_24h,
        soil_moisture=outlook.soil_moisture,
        soil_temperature=outlook.soil_temperature,
        complete=complete,
    )
    summary["implications"] = tuple(_implications(summary))
    return ForecastSummary(**summary)


def _implications(s: dict) -> list[OutlookImplication]:
    """Rule-based interpretation of the outlook for planting and crop care."""
    out: list[OutlookImplication] = []
    total = s["total_rain"]
    if total is None:
        return out
    if s["heavy_rain_days"] or total >= 115.6:
        out.append(OutlookImplication("WATERLOGGING_AHEAD", "risk", "High", {
            "total": total, "heavy_days": s["heavy_rain_days"], "max_rain": s["max_daily_rain"],
            "wettest": s["wettest_day"].day if s["wettest_day"] else None}))
    elif 20 <= total < 115.6 and s["rainy_days"] >= 2:
        out.append(OutlookImplication("SOWING_RAIN_SUPPORT", "favourable", "Low", {
            "total": total, "rainy_days": s["rainy_days"]}))
    elif total < 10 and s["longest_dry_spell"] >= 5:
        out.append(OutlookImplication("DRY_SPELL_AHEAD", "risk", "Medium", {
            "total": total, "dry_spell": s["longest_dry_spell"]}))

    if s["hot_days"] and (total < 20):
        out.append(OutlookImplication("IRRIGATION_DEMAND", "risk", "High" if s["hot_days"] >= 3 else "Medium", {
            "hot_days": s["hot_days"], "temp_max": s["temp_max"], "total": total}))
    if s["strong_wind_days"]:
        out.append(OutlookImplication("WIND_YOUNG_PLANTS", "risk",
                                      "High" if s["very_strong_wind_days"] else "Medium", {
            "wind_days": s["strong_wind_days"], "max_wind": s["max_wind"]}))
    if s["frost_nights"]:
        out.append(OutlookImplication("FROST_NIGHTS", "risk", "High", {
            "nights": s["frost_nights"], "temp_min": s["temp_min"]}))
    if s["temperature_trend"] in ("rising", "falling"):
        out.append(OutlookImplication("TEMPERATURE_TREND", "info", "Low", {
            "trend": s["temperature_trend"]}))
    return out
