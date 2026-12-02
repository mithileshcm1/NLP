"""
config.py - Configurable thresholds and input bounds.

All threshold values in this file are ILLUSTRATIVE. They were chosen to make
the rule-based demonstration easy to follow and are NOT universal agronomic
standards. Real advisory services calibrate such thresholds per crop, region,
season and growth stage. Change the numbers here (or pass a custom
`Thresholds` object to the engine) to re-tune the whole system.
"""

from __future__ import annotations

from dataclasses import dataclass, field

# --------------------------------------------------------------------------
# Category vocabularies (ordered from lowest to highest value)
# --------------------------------------------------------------------------
TEMPERATURE_CATEGORIES = ("Low", "Moderate", "High", "Extreme")
RAINFALL_CATEGORIES = ("No Rain", "Light", "Moderate", "Heavy")
HUMIDITY_CATEGORIES = ("Low", "Moderate", "High", "Very High")
WIND_CATEGORIES = ("Calm", "Moderate", "Strong", "Very Strong")

PARAMETERS = ("temperature", "rainfall", "humidity", "wind_speed")

PRIORITIES = ("High", "Medium", "Low")
PRIORITY_RANK = {"High": 0, "Medium": 1, "Low": 2}


@dataclass(frozen=True)
class ParameterBands:
    """Splits one weather parameter into four ordered categories.

    With cut points (c1, c2, c3):
        value <  c1        -> categories[0]
        c1 <= value < c2   -> categories[1]
        c2 <= value < c3   -> categories[2]
        value >= c3        -> categories[3]
    """

    cut_points: tuple[float, float, float]
    categories: tuple[str, str, str, str]
    unit: str

    def __post_init__(self) -> None:
        if len(self.cut_points) != 3 or len(self.categories) != 4:
            raise ValueError("ParameterBands needs 3 cut points and 4 categories.")
        c1, c2, c3 = self.cut_points
        if not c1 < c2 < c3:
            raise ValueError(f"Cut points must be strictly ascending, got {self.cut_points}.")

    def classify(self, value: float) -> str:
        """Return the category label for a numeric value."""
        for cut, label in zip(self.cut_points, self.categories):
            if value < cut:
                return label
        return self.categories[-1]

    def index_of(self, category: str) -> int:
        return self.categories.index(category)

    def describe(self) -> list[tuple[str, str]]:
        """Human-readable ranges, e.g. [('Low', '< 15 °C'), ...]."""
        c1, c2, c3 = (_fmt(c) for c in self.cut_points)
        u = self.unit
        return [
            (self.categories[0], f"< {c1} {u}"),
            (self.categories[1], f"{c1} – {c2} {u}"),
            (self.categories[2], f"{c2} – {c3} {u}"),
            (self.categories[3], f"≥ {c3} {u}"),
        ]


def _fmt(value: float) -> str:
    return str(int(value)) if float(value).is_integer() else f"{value:g}"


@dataclass(frozen=True)
class Thresholds:
    """Complete, swappable threshold configuration used by the rule engine."""

    temperature: ParameterBands = field(
        default_factory=lambda: ParameterBands((15.0, 30.0, 40.0), TEMPERATURE_CATEGORIES, "°C")
    )
    # Rainfall is interpreted as a daily total.
    rainfall: ParameterBands = field(
        default_factory=lambda: ParameterBands((1.0, 15.0, 50.0), RAINFALL_CATEGORIES, "mm")
    )
    humidity: ParameterBands = field(
        default_factory=lambda: ParameterBands((40.0, 70.0, 85.0), HUMIDITY_CATEGORIES, "%")
    )
    wind_speed: ParameterBands = field(
        default_factory=lambda: ParameterBands((10.0, 25.0, 40.0), WIND_CATEGORIES, "km/h")
    )
    # Extra raw-value thresholds used by specific rules.
    frost_risk_temperature: float = 4.0   # °C, at or below -> frost risk rule
    spray_max_wind: float = 15.0          # km/h, below -> spraying window rule

    def bands_for(self, parameter: str) -> ParameterBands:
        return getattr(self, parameter)


DEFAULT_THRESHOLDS = Thresholds()


# --------------------------------------------------------------------------
# Input bounds used by validation (physically plausible limits)
# --------------------------------------------------------------------------
@dataclass(frozen=True)
class InputBound:
    label: str
    unit: str
    minimum: float
    maximum: float
    default: float
    help: str


INPUT_BOUNDS: dict[str, InputBound] = {
    "temperature": InputBound(
        "Temperature", "°C", -50.0, 60.0, 28.0,
        "Air temperature in degrees Celsius (e.g. daily maximum).",
    ),
    "rainfall": InputBound(
        "Rainfall", "mm", 0.0, 1000.0, 5.0,
        "Total rainfall for the day in millimetres.",
    ),
    "humidity": InputBound(
        "Humidity", "%", 0.0, 100.0, 60.0,
        "Relative humidity in percent (0–100).",
    ),
    "wind_speed": InputBound(
        "Wind Speed", "km/h", 0.0, 250.0, 10.0,
        "Wind speed in kilometres per hour.",
    ),
}
