"""
weather_rules.py - Stage 1 (input processing), Stage 2 (condition analysis)
and Stage 3 (rule-based decision engine) of the advisory pipeline.

This module contains only *logic*. All natural-language wording lives in
`advisory_templates.py`, and sentence construction lives in `nlp_engine.py`.
"""

from __future__ import annotations

import math
from dataclasses import dataclass, field
from typing import Any, Callable, Mapping

from config import (
    DEFAULT_THRESHOLDS,
    INPUT_BOUNDS,
    PARAMETERS,
    PRIORITY_RANK,
    InputBound,
    Thresholds,
)

# ==========================================================================
# Stage 1 - Weather input processing
# ==========================================================================


class WeatherInputError(ValueError):
    """Raised when one or more weather inputs are missing or invalid.

    `errors` maps a parameter name to a user-friendly message.
    """

    def __init__(self, errors: dict[str, str]):
        self.errors = errors
        super().__init__(" ".join(errors.values()))


@dataclass(frozen=True)
class WeatherInput:
    """Standardised internal representation of one set of weather values."""

    temperature: float  # °C
    rainfall: float     # mm (daily total)
    humidity: float     # % relative humidity
    wind_speed: float   # km/h

    def as_dict(self) -> dict[str, float]:
        return {p: getattr(self, p) for p in PARAMETERS}


def _to_number(value: Any) -> float:
    if isinstance(value, bool):  # bool is an int subclass; reject explicitly
        raise TypeError("boolean is not a weather value")
    if isinstance(value, str):
        value = value.strip().replace(",", ".")
    return float(value)


def validate_weather_input(
    raw: Mapping[str, Any],
    bounds: Mapping[str, InputBound] = INPUT_BOUNDS,
) -> WeatherInput:
    """Validate raw values and convert them into a `WeatherInput`.

    Accepts numbers or numeric strings. Collects *all* problems before
    raising, so the user can fix every field at once.
    """
    if raw is None:
        raw = {}
    errors: dict[str, str] = {}
    values: dict[str, float] = {}

    for key in PARAMETERS:
        bound = bounds[key]
        value = raw.get(key)
        if value is None or (isinstance(value, str) and not value.strip()):
            errors[key] = f"{bound.label} is required. Please enter a value in {bound.unit}."
            continue
        try:
            number = _to_number(value)
        except (TypeError, ValueError):
            errors[key] = f"{bound.label} must be a number (received '{value}')."
            continue
        if math.isnan(number) or math.isinf(number):
            errors[key] = f"{bound.label} must be a finite number."
            continue
        if not bound.minimum <= number <= bound.maximum:
            errors[key] = (
                f"{bound.label} must be between {bound.minimum:g} and "
                f"{bound.maximum:g} {bound.unit} (received {number:g})."
            )
            continue
        values[key] = round(number, 1)

    if errors:
        raise WeatherInputError(errors)
    return WeatherInput(**values)


# ==========================================================================
# Stage 2 - Weather condition analysis (classification)
# ==========================================================================


@dataclass(frozen=True)
class WeatherClassification:
    temperature: str
    rainfall: str
    humidity: str
    wind_speed: str

    def as_dict(self) -> dict[str, str]:
        return {p: getattr(self, p) for p in PARAMETERS}


def classify_weather(
    weather: WeatherInput, thresholds: Thresholds = DEFAULT_THRESHOLDS
) -> WeatherClassification:
    """Map every numeric value onto its categorical label."""
    return WeatherClassification(
        **{p: thresholds.bands_for(p).classify(getattr(weather, p)) for p in PARAMETERS}
    )


# ==========================================================================
# Stage 3 - Rule-based decision engine
# ==========================================================================

RISK = "risk"
FAVOURABLE = "favourable"


@dataclass(frozen=True)
class RuleContext:
    weather: WeatherInput
    classes: WeatherClassification
    thresholds: Thresholds


@dataclass(frozen=True)
class Rule:
    """One explainable IF-THEN rule.

    rule_id     unique identifier, also used to look up wording templates
    name        short readable name
    kind        RISK or FAVOURABLE
    priority    High / Medium / Low
    logic       readable description of the IF part (shown in the UI)
    parameters  weather parameters the rule depends on
    condition   predicate implementing the IF part
    actions     IDs of recommended actions (THEN part, see templates)
    suppresses  rules made redundant when this rule fires
    """

    rule_id: str
    name: str
    kind: str
    priority: str
    logic: str
    parameters: tuple[str, ...]
    condition: Callable[[RuleContext], bool]
    actions: tuple[str, ...]
    suppresses: tuple[str, ...] = ()


def _in(category: str, *allowed: str) -> bool:
    return category in allowed


# The list order is also the tie-breaker for rules with equal priority:
# earlier (more specific / more severe) rules come first.
RULES: tuple[Rule, ...] = (
    Rule(
        "STORM_CONDITIONS", "Storm-like conditions", RISK, "High",
        "Rainfall is Moderate or Heavy AND Wind Speed is Strong or Very Strong",
        ("rainfall", "wind_speed"),
        lambda c: _in(c.classes.rainfall, "Moderate", "Heavy")
        and _in(c.classes.wind_speed, "Strong", "Very Strong"),
        ("secure_structures", "harvest_mature_crops", "avoid_field_operations", "check_drainage"),
        suppresses=("MODERATE_RAIN_MOISTURE", "STRONG_WIND"),
    ),
    Rule(
        "HEAVY_RAIN_WATERLOGGING", "Heavy rainfall / waterlogging", RISK, "High",
        "Rainfall is Heavy",
        ("rainfall",),
        lambda c: c.classes.rainfall == "Heavy",
        ("check_drainage", "postpone_fertiliser", "avoid_field_operations",
         "postpone_irrigation", "protect_harvested_produce"),
    ),
    Rule(
        "EXTREME_HEAT", "Extreme heat", RISK, "High",
        "Temperature is Extreme",
        ("temperature",),
        lambda c: c.classes.temperature == "Extreme",
        ("avoid_midday_work", "livestock_shade_water", "irrigate_cool_hours", "watch_heat_symptoms"),
    ),
    Rule(
        "HEAT_WATER_STRESS", "Heat with limited rainfall (water stress)", RISK, "High",
        "Temperature is High or Extreme AND Rainfall is No Rain or Light",
        ("temperature", "rainfall"),
        lambda c: _in(c.classes.temperature, "High", "Extreme")
        and _in(c.classes.rainfall, "No Rain", "Light"),
        ("monitor_soil_moisture", "plan_irrigation", "irrigate_cool_hours", "apply_mulch"),
        suppresses=("LOW_HUMIDITY",),
    ),
    Rule(
        "HIGH_EVAPORATION", "Hot, dry and windy (high evaporation)", RISK, "High",
        "Temperature is High or Extreme AND Humidity is Low AND Wind Speed is Moderate or stronger",
        ("temperature", "humidity", "wind_speed"),
        lambda c: _in(c.classes.temperature, "High", "Extreme")
        and c.classes.humidity == "Low"
        and _in(c.classes.wind_speed, "Moderate", "Strong", "Very Strong"),
        ("monitor_soil_moisture", "avoid_spraying_wind", "check_windbreaks", "irrigate_cool_hours"),
        suppresses=("LOW_HUMIDITY",),
    ),
    Rule(
        "VERY_STRONG_WIND", "Very strong winds", RISK, "High",
        "Wind Speed is Very Strong",
        ("wind_speed",),
        lambda c: c.classes.wind_speed == "Very Strong",
        ("secure_structures", "check_crop_supports", "avoid_spraying_wind"),
        suppresses=("STRONG_WIND",),
    ),
    Rule(
        "FROST_RISK", "Frost risk", RISK, "High",
        "Temperature is at or below the frost-risk threshold",
        ("temperature",),
        lambda c: c.weather.temperature <= c.thresholds.frost_risk_temperature,
        ("protect_from_frost", "evening_light_irrigation", "protect_livestock_cold"),
        suppresses=("COLD_STRESS",),
    ),
    Rule(
        "FUNGAL_HIGH_RISK", "Very humid and wet (high fungal disease pressure)", RISK, "High",
        "Humidity is Very High AND Rainfall is Light or more AND Temperature is Moderate or High",
        ("humidity", "rainfall", "temperature"),
        lambda c: c.classes.humidity == "Very High"
        and c.classes.rainfall != "No Rain"
        and _in(c.classes.temperature, "Moderate", "High"),
        ("scout_fungal_disease", "improve_air_circulation", "follow_disease_guidance",
         "avoid_overhead_irrigation"),
        suppresses=("FUNGAL_RISK",),
    ),
    Rule(
        "STRONG_WIND", "Strong winds", RISK, "Medium",
        "Wind Speed is Strong",
        ("wind_speed",),
        lambda c: c.classes.wind_speed == "Strong",
        ("check_crop_supports", "avoid_spraying_wind"),
    ),
    Rule(
        "FUNGAL_RISK", "Humid conditions (fungal disease risk)", RISK, "Medium",
        "Humidity is High or Very High AND Temperature is Moderate or High",
        ("humidity", "temperature"),
        lambda c: _in(c.classes.humidity, "High", "Very High")
        and _in(c.classes.temperature, "Moderate", "High"),
        ("scout_fungal_disease", "improve_air_circulation"),
    ),
    Rule(
        "HUMID_HEAT", "Hot and humid (heat stress for animals and workers)", RISK, "Medium",
        "Temperature is High or Extreme AND Humidity is High or Very High",
        ("temperature", "humidity"),
        lambda c: _in(c.classes.temperature, "High", "Extreme")
        and _in(c.classes.humidity, "High", "Very High"),
        ("livestock_shade_water", "worker_heat_safety"),
    ),
    Rule(
        "COLD_STRESS", "Cool temperatures", RISK, "Medium",
        "Temperature is Low (above the frost-risk threshold)",
        ("temperature",),
        lambda c: c.classes.temperature == "Low",
        ("monitor_cold_sensitive", "delay_warm_season_sowing"),
    ),
    Rule(
        "DRY_SPELL_WATCH", "Dry weather (soil moisture watch)", RISK, "Low",
        "Rainfall is No Rain AND Temperature is Low or Moderate AND Humidity is Low or Moderate",
        ("rainfall", "temperature", "humidity"),
        lambda c: c.classes.rainfall == "No Rain"
        and _in(c.classes.temperature, "Low", "Moderate")
        and _in(c.classes.humidity, "Low", "Moderate"),
        ("monitor_soil_moisture", "plan_irrigation"),
        suppresses=("LOW_HUMIDITY",),
    ),
    Rule(
        "LOW_HUMIDITY", "Dry air", RISK, "Low",
        "Humidity is Low AND Temperature is not Low",
        ("humidity", "temperature"),
        lambda c: c.classes.humidity == "Low" and c.classes.temperature != "Low",
        ("watch_wilting",),
    ),
    Rule(
        "MODERATE_RAIN_MOISTURE", "Moderate rainfall (soil moisture recharge)", FAVOURABLE, "Low",
        "Rainfall is Moderate",
        ("rainfall",),
        lambda c: c.classes.rainfall == "Moderate",
        ("postpone_irrigation", "check_drainage_low_lying", "time_spraying_dry_spells"),
    ),
    Rule(
        "FAVOURABLE_GROWING", "Favourable growing conditions", FAVOURABLE, "Low",
        "Temperature is Moderate AND Rainfall is Light or Moderate AND Humidity is Moderate or High "
        "AND Wind Speed is Calm or Moderate",
        ("temperature", "rainfall", "humidity", "wind_speed"),
        lambda c: c.classes.temperature == "Moderate"
        and _in(c.classes.rainfall, "Light", "Moderate")
        and _in(c.classes.humidity, "Moderate", "High")
        and _in(c.classes.wind_speed, "Calm", "Moderate"),
        ("continue_routine_operations", "use_window_for_sowing"),
    ),
    Rule(
        "SPRAY_WINDOW", "Suitable spraying window", FAVOURABLE, "Low",
        "Rainfall is No Rain AND Wind Speed is below the spraying limit AND Temperature is Moderate "
        "AND Humidity is not Very High",
        ("rainfall", "wind_speed", "temperature", "humidity"),
        lambda c: c.classes.rainfall == "No Rain"
        and c.weather.wind_speed < c.thresholds.spray_max_wind
        and c.classes.temperature == "Moderate"
        and c.classes.humidity != "Very High",
        ("use_spray_window",),
    ),
)

RULES_BY_ID: dict[str, Rule] = {r.rule_id: r for r in RULES}
_RULE_ORDER: dict[str, int] = {r.rule_id: i for i, r in enumerate(RULES)}


@dataclass
class RuleEvaluation:
    """Outcome of evaluating one rule against one input (for explainability)."""

    rule: Rule
    fired: bool
    evidence: str
    suppressed_by: str | None = None

    @property
    def active(self) -> bool:
        return self.fired and self.suppressed_by is None

    @property
    def status(self) -> str:
        if not self.fired:
            return "Not triggered"
        if self.suppressed_by:
            return f"Suppressed by {self.suppressed_by}"
        return "Fired"


@dataclass
class RuleEngineResult:
    weather: WeatherInput
    classes: WeatherClassification
    evaluations: list[RuleEvaluation] = field(default_factory=list)

    @property
    def active(self) -> list[RuleEvaluation]:
        """Active rules sorted by priority, then by rule order."""
        return sorted(
            (e for e in self.evaluations if e.active),
            key=lambda e: (PRIORITY_RANK[e.rule.priority], _RULE_ORDER[e.rule.rule_id]),
        )

    @property
    def active_rule_ids(self) -> list[str]:
        return [e.rule.rule_id for e in self.active]

    @property
    def suppressed(self) -> list[RuleEvaluation]:
        return [e for e in self.evaluations if e.fired and e.suppressed_by]


def _evidence(rule: Rule, ctx: RuleContext) -> str:
    parts = []
    for p in rule.parameters:
        bands = ctx.thresholds.bands_for(p)
        value = getattr(ctx.weather, p)
        parts.append(f"{p.replace('_', ' ').title()} {value:g} {bands.unit} ({getattr(ctx.classes, p)})")
    return "; ".join(parts)


def evaluate_rules(
    weather: WeatherInput,
    classes: WeatherClassification | None = None,
    thresholds: Thresholds = DEFAULT_THRESHOLDS,
    rules: tuple[Rule, ...] = RULES,
) -> RuleEngineResult:
    """Evaluate every rule, then apply suppression between fired rules."""
    classes = classes or classify_weather(weather, thresholds)
    ctx = RuleContext(weather, classes, thresholds)
    result = RuleEngineResult(weather, classes)

    for rule in rules:
        result.evaluations.append(RuleEvaluation(rule, bool(rule.condition(ctx)), _evidence(rule, ctx)))

    fired = {e.rule.rule_id: e for e in result.evaluations if e.fired}
    for evaluation in fired.values():
        for target in evaluation.rule.suppresses:
            if target in fired and fired[target].suppressed_by is None:
                fired[target].suppressed_by = evaluation.rule.rule_id
    return result
