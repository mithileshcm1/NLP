"""
sample_data.py - Predefined, ILLUSTRATIVE weather scenarios for demonstration.

These values are invented to exercise different branches of the rule engine.
They are not real observations of any place or date.
"""

from __future__ import annotations

from dataclasses import dataclass


@dataclass(frozen=True)
class WeatherScenario:
    key: str
    name: str
    icon: str
    description: str
    temperature: float
    rainfall: float
    humidity: float
    wind_speed: float

    def as_input(self) -> dict[str, float]:
        return {
            "temperature": self.temperature,
            "rainfall": self.rainfall,
            "humidity": self.humidity,
            "wind_speed": self.wind_speed,
        }


SCENARIOS: tuple[WeatherScenario, ...] = (
    WeatherScenario("hot_dry", "Hot and Dry Weather", "☀️",
                    "High temperature, little rain and dry air: a typical water-stress situation.",
                    38.0, 2.0, 35.0, 12.0),
    WeatherScenario("heavy_rain", "Heavy Rainfall", "🌧️",
                    "A very wet day with saturated air: waterlogging and disease pressure.",
                    26.0, 85.0, 92.0, 18.0),
    WeatherScenario("high_humidity", "High Humidity", "💧",
                    "Warm, muggy weather with light showers that may favour fungal diseases.",
                    29.0, 6.0, 90.0, 6.0),
    WeatherScenario("strong_winds", "Strong Winds", "💨",
                    "A gusty, mostly dry day that may damage tall or unsupported crops.",
                    24.0, 4.0, 55.0, 38.0),
    WeatherScenario("moderate", "Moderate Weather", "🌤️",
                    "Mild, balanced conditions that are generally favourable for crops.",
                    25.0, 8.0, 60.0, 8.0),
    WeatherScenario("mixed", "Mixed Weather Conditions", "⛈️",
                    "Hot, humid and stormy: several risks at the same time.",
                    33.0, 28.0, 82.0, 32.0),
    WeatherScenario("frost", "Cold Night / Frost Risk", "❄️",
                    "Near-freezing temperature on a calm, dry night.",
                    3.0, 0.0, 75.0, 5.0),
    WeatherScenario("extreme_heat", "Extreme Heatwave", "🔥",
                    "Severe heat with very dry, windy air.",
                    43.0, 0.0, 20.0, 22.0),
)

SCENARIOS_BY_KEY: dict[str, WeatherScenario] = {s.key: s for s in SCENARIOS}
