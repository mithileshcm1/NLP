"""
crop_engine.py - Rule-based crop suitability screening.

Each crop is screened on season, region (major producing states), the
temperature expected over the coming days, water needs versus rainfall and
irrigation, soil type and weather risks. Crops are grouped into
"highly suitable", "moderately suitable" and "avoid for now".

Regional recommendations require the farmer's state: without it the engine
returns `available=False` and asks for the location instead of guessing.
"""

from __future__ import annotations

from dataclasses import dataclass, field

from agri_context import OUTSIDE_INDIA, FarmContext
from crop_knowledge import CROPS, CROPS_BY_KEY, CropProfile
from forecast_analysis import ForecastSummary
from planting_engine import TEMP_MARGIN, PlantingDecision, assess_planting
from weather_rules import WeatherClassification, WeatherInput

HIGH, MODERATE, AVOID = "highly", "moderately", "avoid"
CATEGORY_LABELS = {HIGH: "Highly suitable", MODERATE: "Moderately suitable", AVOID: "Avoid for now"}


@dataclass(frozen=True)
class Reason:
    key: str            # template key in agri_templates.CROP_REASON_TEMPLATES
    positive: bool
    facts: dict = field(default_factory=dict)


@dataclass(frozen=True)
class CropAssessment:
    crop: CropProfile
    category: str
    score: int
    reasons: tuple[Reason, ...]
    decision: PlantingDecision
    selected: bool = False

    @property
    def positives(self) -> list[Reason]:
        return [r for r in self.reasons if r.positive]

    @property
    def negatives(self) -> list[Reason]:
        return [r for r in self.reasons if not r.positive]


@dataclass(frozen=True)
class CropRecommendations:
    available: bool
    reason: str
    assessments: tuple[CropAssessment, ...] = ()

    def in_category(self, category: str) -> list[CropAssessment]:
        return [a for a in self.assessments if a.category == category]

    @property
    def best(self) -> CropAssessment | None:
        ranked = [a for a in self.assessments if a.category != AVOID]
        return ranked[0] if ranked else None

    def get(self, key: str) -> CropAssessment | None:
        return next((a for a in self.assessments if a.crop.key == key), None)


def assess_crop(
    crop: CropProfile,
    context: FarmContext,
    weather: WeatherInput,
    classes: WeatherClassification,
    summary: ForecastSummary | None,
) -> CropAssessment:
    reasons: list[Reason] = []
    season = context.resolved_season
    season_ok = season in crop.seasons
    reasons.append(Reason("SEASON", season_ok, {"season": context.season_name,
                                                 "crop_seasons": tuple(s.title() for s in crop.seasons)}))

    regional = context.in_india and context.state in crop.major_states
    if context.in_india:
        reasons.append(Reason("REGION", regional, {"state": context.state}))

    lo, hi = crop.temp_optimum
    mean_t = summary.mean_temp if summary and summary.mean_temp is not None else weather.temperature
    basis = "forecast mean" if summary and summary.mean_temp is not None else "current"
    if lo <= mean_t <= hi:
        temp_fit = "optimal"
    elif lo - TEMP_MARGIN <= mean_t <= hi + TEMP_MARGIN:
        temp_fit = "marginal"
    else:
        temp_fit = "unsuitable"
    reasons.append(Reason("TEMPERATURE", temp_fit == "optimal",
                          {"fit": temp_fit, "mean": mean_t, "lo": lo, "hi": hi, "basis": basis}))

    water_problem = False
    if summary is not None and summary.total_rain is not None:
        dry = summary.total_rain < 10
        if crop.water_level == "high" and context.irrigation == "rainfed" and dry:
            water_problem = True
        reasons.append(Reason("WATER", not water_problem, {
            "level": crop.water_level, "irrigation": context.irrigation, "total": summary.total_rain,
            "need": crop.water_need}))
        if summary.heavy_rain_days and crop.waterlogging_tolerance == "sensitive":
            reasons.append(Reason("WATERLOGGING", False, {"heavy_days": summary.heavy_rain_days}))
        if summary.frost_nights and crop.frost_sensitive:
            reasons.append(Reason("FROST", False, {"nights": summary.frost_nights}))
    elif crop.water_level == "high" and context.irrigation == "rainfed":
        reasons.append(Reason("WATER", False, {"level": crop.water_level, "irrigation": context.irrigation,
                                               "total": None, "need": crop.water_need}))
        water_problem = True

    soil_poor = False
    if context.soil_known:
        if context.soil in crop.suitable_soils:
            reasons.append(Reason("SOIL", True, {"soil": context.soil}))
        elif context.soil in crop.poor_soils:
            reasons.append(Reason("SOIL", False, {"soil": context.soil}))
            soil_poor = True

    decision = assess_planting(crop, context, weather, classes, summary)
    frost_block = any(r.key == "FROST" for r in reasons)

    if not season_ok or temp_fit == "unsuitable" or frost_block:
        category = AVOID
    elif regional and temp_fit == "optimal" and not water_problem and not soil_poor:
        category = HIGH
    else:
        category = MODERATE

    score = sum(1 if r.positive else -1 for r in reasons) + (2 if regional else 0)
    return CropAssessment(crop, category, score, tuple(reasons), decision, crop.key == context.crop)


def recommend_crops(
    context: FarmContext,
    weather: WeatherInput,
    classes: WeatherClassification,
    summary: ForecastSummary | None,
) -> CropRecommendations:
    if context.state is None:
        return CropRecommendations(False, "location_missing")
    if context.state == OUTSIDE_INDIA:
        return CropRecommendations(False, "outside_india")
    order = {HIGH: 0, MODERATE: 1, AVOID: 2}
    items = [assess_crop(c, context, weather, classes, summary) for c in CROPS]
    items.sort(key=lambda a: (order[a.category], -a.score, a.crop.name))
    return CropRecommendations(True, "", tuple(items))


def target_crop(context: FarmContext, recs: CropRecommendations) -> CropProfile | None:
    """Crop used for the headline planting decision: the farmer's choice, else the best match."""
    if context.crop:
        return CROPS_BY_KEY[context.crop]
    best = recs.best if recs.available else None
    return best.crop if best else None
