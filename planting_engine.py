"""
planting_engine.py - Explainable plantation-readiness decision.

Decision values
    START         conditions support planting the crop now
    PRECAUTIONS   planting is possible, but listed precautions are needed
    WAIT          at least one blocking factor; postpone planting
    INSUFFICIENT  not enough information for a responsible decision

The decision never relies on temperature alone. Each factor is a structured
`PlantingFactor` (effect + facts) that the NLG layer verbalises. Thresholds
are illustrative screening values; local advice takes precedence.
"""

from __future__ import annotations

from dataclasses import dataclass, field

from agri_context import FarmContext
from crop_knowledge import CropProfile
from forecast_analysis import HEAVY_RAIN_MM, ForecastSummary
from weather_rules import WeatherClassification, WeatherInput

START, PRECAUTIONS, WAIT, INSUFFICIENT = "START", "PRECAUTIONS", "WAIT", "INSUFFICIENT"
DECISION_LABELS = {
    START: "Start planting",
    PRECAUTIONS: "Plant with precautions",
    WAIT: "Wait before planting",
    INSUFFICIENT: "Insufficient information",
}

SUPPORTS, CAUTION, BLOCKS, UNKNOWN = "supports", "caution", "blocks", "unknown"

# Illustrative model soil-moisture bands (volumetric, m³/m³, 3-9 cm). Real
# field capacity depends strongly on soil texture.
SOIL_DRY_BELOW = 0.15
SOIL_WET_ABOVE = 0.40
TEMP_MARGIN = 3.0        # °C outside the optimum still treated as "marginal"
WET_WEEK_MM = 115.6      # weekly total treated as "very wet" (IMD very-heavy lower bound, used as a weekly guide)


@dataclass(frozen=True)
class PlantingFactor:
    key: str           # template key in agri_templates.FACTOR_TEMPLATES
    effect: str        # supports / caution / blocks / unknown
    facts: dict = field(default_factory=dict)


@dataclass(frozen=True)
class PlantingDecision:
    status: str
    crop: CropProfile | None
    factors: tuple[PlantingFactor, ...]
    confidence: str                       # Low / Moderate / High
    missing: tuple[str, ...]              # human-readable missing inputs

    @property
    def label(self) -> str:
        return DECISION_LABELS[self.status]

    def by_effect(self, effect: str) -> list[PlantingFactor]:
        return [f for f in self.factors if f.effect == effect]


def assess_planting(
    crop: CropProfile | None,
    context: FarmContext,
    weather: WeatherInput,
    classes: WeatherClassification,
    summary: ForecastSummary | None,
) -> PlantingDecision:
    """Evaluate readiness to plant `crop` under current and forecast weather."""
    missing: list[str] = []
    if summary is None:
        missing.append("a 7-day weather forecast")
    if crop is None:
        missing.append("a crop (select one, or provide your state so suitable crops can be identified)")
    if missing:
        return PlantingDecision(INSUFFICIENT, crop, (), "Low", tuple(missing))

    f: list[PlantingFactor] = []
    season = context.resolved_season

    # --- season ---------------------------------------------------------------
    if season in crop.seasons:
        f.append(PlantingFactor("SEASON_MATCH", SUPPORTS, {"season": context.season_name}))
    else:
        f.append(PlantingFactor("SEASON_MISMATCH", BLOCKS, {
            "season": context.season_name, "crop_seasons": tuple(s.title() for s in crop.seasons)}))

    # --- temperature over the coming days ---------------------------------------
    lo, hi = crop.temp_optimum
    mean_t = summary.mean_temp if summary.mean_temp is not None else weather.temperature
    if lo <= mean_t <= hi:
        f.append(PlantingFactor("TEMP_OPTIMAL", SUPPORTS, {"mean": mean_t, "lo": lo, "hi": hi}))
    elif lo - TEMP_MARGIN <= mean_t <= hi + TEMP_MARGIN:
        f.append(PlantingFactor("TEMP_MARGINAL", CAUTION, {
            "mean": mean_t, "lo": lo, "hi": hi, "direction": "below" if mean_t < lo else "above"}))
    else:
        f.append(PlantingFactor("TEMP_UNSUITABLE", BLOCKS, {
            "mean": mean_t, "lo": lo, "hi": hi, "direction": "below" if mean_t < lo else "above"}))

    if summary.temp_max is not None and summary.temp_max > crop.heat_sensitive_above:
        effect = BLOCKS if summary.hot_days >= 3 or classes.temperature == "Extreme" else CAUTION
        f.append(PlantingFactor("HEAT_AHEAD", effect, {
            "temp_max": summary.temp_max, "limit": crop.heat_sensitive_above, "hot_days": summary.hot_days}))

    if crop.frost_sensitive and summary.frost_nights:
        f.append(PlantingFactor("FROST_AHEAD", BLOCKS, {
            "nights": summary.frost_nights, "temp_min": summary.temp_min}))

    # --- rainfall: recent, current and forecast -------------------------------
    heavy_now = classes.rainfall == "Heavy" or (weather.rainfall >= HEAVY_RAIN_MM)
    if summary.heavy_rain_days or heavy_now:
        effect = CAUTION if crop.waterlogging_tolerance == "tolerant" else BLOCKS
        f.append(PlantingFactor("HEAVY_RAIN", effect, {
            "heavy_days": summary.heavy_rain_days,
            "max_rain": max(summary.max_daily_rain or 0, weather.rainfall),
            "total": summary.total_rain, "tolerance": crop.waterlogging_tolerance}))
    elif summary.total_rain is not None and summary.total_rain >= WET_WEEK_MM:
        # No single heavy day, but the weekly total can still saturate the soil.
        effect = SUPPORTS if crop.waterlogging_tolerance == "tolerant" else CAUTION
        f.append(PlantingFactor("WET_WEEK", effect, {
            "total": summary.total_rain, "rainy_days": summary.rainy_days, "tolerance": crop.waterlogging_tolerance}))
    elif summary.total_rain is not None and summary.total_rain >= 20 and summary.rainy_days >= 2:
        f.append(PlantingFactor("RAIN_SUPPORTS", SUPPORTS, {
            "total": summary.total_rain, "rainy_days": summary.rainy_days}))
    elif summary.total_rain is not None and summary.total_rain < 10:
        prev = summary.rain_previous_24h
        if context.irrigation == "assured":
            f.append(PlantingFactor("DRY_IRRIGATED", CAUTION, {"total": summary.total_rain}))
        elif crop.water_level == "low" and context.irrigation == "limited":
            f.append(PlantingFactor("DRY_LOW_NEED", CAUTION, {"total": summary.total_rain}))
        else:
            f.append(PlantingFactor("DRY_RAINFED", BLOCKS, {
                "total": summary.total_rain, "prev": prev, "irrigation": context.irrigation}))

    # --- soil moisture (model estimate) and soil information -------------------
    sm = summary.soil_moisture
    if sm is None:
        f.append(PlantingFactor("SOIL_MOISTURE_UNKNOWN", UNKNOWN, {}))
    elif sm < SOIL_DRY_BELOW:
        effect = CAUTION if context.irrigation != "rainfed" else BLOCKS
        if summary.total_rain is not None and summary.total_rain >= 20:
            effect = CAUTION  # rain is expected to wet the soil
        f.append(PlantingFactor("SOIL_DRY", effect, {"sm": sm}))
    elif sm > SOIL_WET_ABOVE and crop.waterlogging_tolerance != "tolerant":
        f.append(PlantingFactor("SOIL_WET", CAUTION, {"sm": sm}))
    else:
        f.append(PlantingFactor("SOIL_MOIST", SUPPORTS, {"sm": sm}))

    if not context.soil_known:
        f.append(PlantingFactor("SOIL_TYPE_UNKNOWN", UNKNOWN, {}))
    elif context.soil in crop.poor_soils:
        f.append(PlantingFactor("SOIL_POOR_MATCH", CAUTION, {"soil": context.soil}))
    elif context.soil in crop.suitable_soils:
        f.append(PlantingFactor("SOIL_GOOD_MATCH", SUPPORTS, {"soil": context.soil}))

    # --- wind and humidity ------------------------------------------------------
    if summary.very_strong_wind_days:
        f.append(PlantingFactor("WIND_AHEAD", BLOCKS, {"max_wind": summary.max_wind,
                                                      "days": summary.very_strong_wind_days}))
    elif summary.strong_wind_days:
        f.append(PlantingFactor("WIND_AHEAD", CAUTION, {"max_wind": summary.max_wind,
                                                       "days": summary.strong_wind_days}))
    if (summary.mean_humidity or 0) >= 85 and crop.group in ("vegetable", "pulse", "oilseed"):
        f.append(PlantingFactor("HUMID_DISEASE", CAUTION, {"humidity": summary.mean_humidity}))

    # --- regional relevance ---------------------------------------------------------
    if context.in_india and context.state not in crop.major_states:
        f.append(PlantingFactor("NOT_MAJOR_STATE", CAUTION, {"state": context.state}))

    # --- decision ------------------------------------------------------------------
    effects = {x.effect for x in f}
    status = WAIT if BLOCKS in effects else PRECAUTIONS if CAUTION in effects else START
    unknowns = sum(1 for x in f if x.effect == UNKNOWN)
    if not summary.complete or summary.horizon < 5:
        confidence = "Low"
    elif unknowns == 0 and context.in_india:
        confidence = "High"
    elif unknowns >= 2:
        confidence = "Low"
    else:
        confidence = "Moderate"
    # An unknown soil and soil moisture on a "start" verdict is still conditional.
    if status == START and unknowns:
        status = PRECAUTIONS
    return PlantingDecision(status, crop, tuple(f), confidence, ())
