"""
weather_outlook.py - API-independent representation of a multi-day outlook.

The decision logic and NLG code depend only on these dataclasses, never on
the Open-Meteo client, so any data source (another API, a CSV, a test
fixture) can feed the pipeline.
"""

from __future__ import annotations

from dataclasses import dataclass, field
from datetime import date, datetime


@dataclass(frozen=True)
class OutlookDay:
    day: date
    temp_max: float | None
    temp_min: float | None
    temp_mean: float | None
    rainfall: float | None              # mm, daily total
    humidity: float | None              # %, daily mean
    wind_max: float | None              # km/h
    rain_probability: float | None = None  # %, daily maximum

    @property
    def mean_temperature(self) -> float | None:
        if self.temp_mean is not None:
            return self.temp_mean
        if self.temp_max is not None and self.temp_min is not None:
            return (self.temp_max + self.temp_min) / 2
        return None


@dataclass(frozen=True)
class WeatherOutlook:
    """Everything known about the weather around the decision date.

    `days[0]` is today. Past and current values from a weather model are
    estimates; `data_kind` records how the values should be described.
    """

    days: tuple[OutlookDay, ...]
    reference_time: datetime | None = None
    rainfall_previous_24h: float | None = None   # model estimate, not a gauge reading
    rainfall_next_24h: float | None = None       # forecast
    soil_moisture: float | None = None           # m³/m³ at 3-9 cm (model)
    soil_temperature: float | None = None        # °C at 6 cm (model)
    previous_day: OutlookDay | None = None
    location_label: str = ""
    provider: str = "Open-Meteo"
    data_kind: str = "model"                     # "model" | "observed"
    notes: tuple[str, ...] = field(default_factory=tuple)

    @property
    def horizon(self) -> int:
        return len(self.days)
