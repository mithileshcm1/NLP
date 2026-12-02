"""
weather_api.py - Client for the free Open-Meteo APIs (no API key required).

* Geocoding API: https://geocoding-api.open-meteo.com/v1/search
* Forecast API:  https://api.open-meteo.com/v1/forecast

Open-Meteo values are numerical weather-model estimates (forecasts and
model-based "current" conditions), not measurements from a local weather
station. The UI and the generated advisory state this explicitly.
"""

from __future__ import annotations

from dataclasses import dataclass
from datetime import date, datetime, timedelta
from typing import Any, Callable

import requests

GEOCODING_URL = "https://geocoding-api.open-meteo.com/v1/search"
FORECAST_URL = "https://api.open-meteo.com/v1/forecast"
TIMEOUT_SECONDS = 10

DAILY_VARIABLES = (
    "temperature_2m_max",
    "temperature_2m_min",
    "temperature_2m_mean",
    "precipitation_sum",
    "relative_humidity_2m_mean",
    "wind_speed_10m_max",
    "precipitation_probability_max",
)
CURRENT_VARIABLES = ("temperature_2m", "relative_humidity_2m", "precipitation", "wind_speed_10m")
# Hourly series used for past/next 24-hour rainfall and model soil state.
HOURLY_VARIABLES = (
    "precipitation",
    "soil_moisture_3_to_9cm",
    "soil_temperature_6cm",
)

TEMPERATURE_BASES = {"max": "maximum", "mean": "mean", "min": "minimum"}

HttpGet = Callable[..., Any]


class WeatherAPIError(Exception):
    """User-presentable error from the weather service layer."""


@dataclass(frozen=True)
class Location:
    name: str
    latitude: float
    longitude: float
    country: str = ""
    admin1: str = ""
    timezone: str = "auto"

    @property
    def display_name(self) -> str:
        return ", ".join(p for p in (self.name, self.admin1, self.country) if p)


@dataclass(frozen=True)
class DailyForecast:
    day: date
    temperature_max: float | None
    temperature_min: float | None
    temperature_mean: float | None
    precipitation_sum: float | None
    humidity_mean: float | None
    wind_speed_max: float | None
    precipitation_probability: float | None = None


@dataclass(frozen=True)
class HourlySeries:
    """Hourly model values (local time). Includes the previous day when requested."""

    times: tuple[datetime, ...]
    precipitation: tuple[float | None, ...]
    soil_moisture: tuple[float | None, ...]      # m³/m³, 3-9 cm depth
    soil_temperature: tuple[float | None, ...]   # °C, 6 cm depth

    def _window_sum(self, start: datetime, end: datetime) -> float | None:
        values = [p for t, p in zip(self.times, self.precipitation) if start < t <= end and p is not None]
        hours = sum(1 for t in self.times if start < t <= end)
        if hours < 20:  # need most of the 24 hours to report a total
            return None
        return round(sum(values), 1)

    def rainfall_previous_24h(self, now: datetime) -> float | None:
        return self._window_sum(now - timedelta(hours=24), now)

    def rainfall_next_24h(self, now: datetime) -> float | None:
        return self._window_sum(now, now + timedelta(hours=24))

    def value_at(self, series: tuple[float | None, ...], now: datetime) -> float | None:
        """Most recent non-missing value at or before `now`."""
        best = None
        for t, v in zip(self.times, series):
            if t <= now and v is not None:
                best = v
        return best


@dataclass(frozen=True)
class CurrentConditions:
    time: datetime
    temperature: float | None
    humidity: float | None
    precipitation: float | None
    wind_speed: float | None


@dataclass(frozen=True)
class ForecastBundle:
    location: Location
    current: CurrentConditions | None
    daily: tuple[DailyForecast, ...]          # today and following days
    timezone: str
    fetched_at: datetime
    previous_day: DailyForecast | None = None  # yesterday (model estimate), if requested
    hourly: HourlySeries | None = None

    @property
    def reference_time(self) -> datetime | None:
        """Local 'now' used for 24-hour windows (time of the current-conditions record)."""
        return self.current.time if self.current else None

    @property
    def rainfall_previous_24h(self) -> float | None:
        if self.hourly is None or self.reference_time is None:
            return None
        return self.hourly.rainfall_previous_24h(self.reference_time)

    @property
    def rainfall_next_24h(self) -> float | None:
        if self.hourly is None or self.reference_time is None:
            return None
        return self.hourly.rainfall_next_24h(self.reference_time)

    @property
    def soil_moisture(self) -> float | None:
        if self.hourly is None or self.reference_time is None:
            return None
        return self.hourly.value_at(self.hourly.soil_moisture, self.reference_time)

    @property
    def soil_temperature(self) -> float | None:
        if self.hourly is None or self.reference_time is None:
            return None
        return self.hourly.value_at(self.hourly.soil_temperature, self.reference_time)


def _get_json(url: str, params: dict, http_get: HttpGet) -> dict:
    try:
        response = http_get(url, params=params, timeout=TIMEOUT_SECONDS)
    except requests.Timeout as exc:
        raise WeatherAPIError("The Open-Meteo service did not respond in time. Please try again.") from exc
    except requests.RequestException as exc:
        raise WeatherAPIError(
            "Could not reach the Open-Meteo service. Check your internet connection and try again."
        ) from exc

    try:
        payload = response.json()
    except ValueError as exc:
        raise WeatherAPIError("Open-Meteo returned an unreadable response.") from exc

    if response.status_code != 200 or (isinstance(payload, dict) and payload.get("error")):
        reason = payload.get("reason") if isinstance(payload, dict) else None
        raise WeatherAPIError(f"Open-Meteo request failed ({response.status_code}): {reason or 'unknown error'}.")
    if not isinstance(payload, dict):
        raise WeatherAPIError("Open-Meteo returned an unexpected response format.")
    return payload


def search_locations(name: str, count: int = 5, http_get: HttpGet = requests.get) -> list[Location]:
    """Find places matching `name` using the Open-Meteo Geocoding API."""
    name = (name or "").strip()
    if len(name) < 2:
        raise WeatherAPIError("Please enter at least two characters of a place name.")
    payload = _get_json(
        GEOCODING_URL, {"name": name, "count": count, "language": "en", "format": "json"}, http_get
    )
    results = payload.get("results") or []
    locations = []
    for item in results:
        try:
            locations.append(Location(
                name=str(item["name"]),
                latitude=float(item["latitude"]),
                longitude=float(item["longitude"]),
                country=str(item.get("country") or ""),
                admin1=str(item.get("admin1") or ""),
                timezone=str(item.get("timezone") or "auto"),
            ))
        except (KeyError, TypeError, ValueError):
            continue  # skip malformed entries
    if not locations:
        raise WeatherAPIError(f"No places found matching '{name}'. Try a different spelling or a nearby city.")
    return locations


def _value(seq: list, i: int) -> float | None:
    try:
        v = seq[i]
    except (IndexError, TypeError):
        return None
    return None if v is None else float(v)


def _parse_hourly(raw: Any) -> HourlySeries | None:
    if not isinstance(raw, dict) or not raw.get("time"):
        return None
    times, keep = [], []
    for i, t in enumerate(raw["time"]):
        try:
            times.append(datetime.fromisoformat(str(t)))
            keep.append(i)
        except ValueError:
            continue

    def column(name: str) -> tuple[float | None, ...]:
        seq = raw.get(name)
        return tuple(_value(seq, i) for i in keep)

    return HourlySeries(
        times=tuple(times),
        precipitation=column("precipitation"),
        soil_moisture=column("soil_moisture_3_to_9cm"),
        soil_temperature=column("soil_temperature_6cm"),
    )


def fetch_forecast(
    location: Location,
    days: int = 7,
    http_get: HttpGet = requests.get,
    past_days: int = 1,
) -> ForecastBundle:
    """Fetch current conditions, hourly series and a daily forecast for `location`.

    `past_days=1` also requests yesterday so the previous-24-hour rainfall can
    be estimated. Past values are still model output (not gauge observations).
    """
    if not 1 <= days <= 16:
        raise WeatherAPIError("Forecast length must be between 1 and 16 days.")
    if not 0 <= past_days <= 7:
        raise WeatherAPIError("Past days must be between 0 and 7.")
    params = {
        "latitude": location.latitude,
        "longitude": location.longitude,
        "current": ",".join(CURRENT_VARIABLES),
        "daily": ",".join(DAILY_VARIABLES),
        "hourly": ",".join(HOURLY_VARIABLES),
        "timezone": "auto",
        "forecast_days": days,
        "past_days": past_days,
        "wind_speed_unit": "kmh",
        "temperature_unit": "celsius",
        "precipitation_unit": "mm",
    }
    payload = _get_json(FORECAST_URL, params, http_get)

    daily_raw = payload.get("daily") or {}
    times = daily_raw.get("time") or []
    if not times:
        raise WeatherAPIError("Open-Meteo returned no daily forecast for this location.")
    all_days = []
    for i, t in enumerate(times):
        try:
            day = date.fromisoformat(str(t))
        except ValueError:
            continue
        all_days.append(DailyForecast(
            day=day,
            temperature_max=_value(daily_raw.get("temperature_2m_max"), i),
            temperature_min=_value(daily_raw.get("temperature_2m_min"), i),
            temperature_mean=_value(daily_raw.get("temperature_2m_mean"), i),
            precipitation_sum=_value(daily_raw.get("precipitation_sum"), i),
            humidity_mean=_value(daily_raw.get("relative_humidity_2m_mean"), i),
            wind_speed_max=_value(daily_raw.get("wind_speed_10m_max"), i),
            precipitation_probability=_value(daily_raw.get("precipitation_probability_max"), i),
        ))

    current = None
    current_raw = payload.get("current")
    if isinstance(current_raw, dict) and current_raw.get("time"):
        try:
            current = CurrentConditions(
                time=datetime.fromisoformat(str(current_raw["time"])),
                temperature=_value([current_raw.get("temperature_2m")], 0),
                humidity=_value([current_raw.get("relative_humidity_2m")], 0),
                precipitation=_value([current_raw.get("precipitation")], 0),
                wind_speed=_value([current_raw.get("wind_speed_10m")], 0),
            )
        except ValueError:
            current = None

    # Split past days from today onwards (today = date of the current record).
    today = current.time.date() if current else None
    past = [d for d in all_days if today and d.day < today]
    daily = [d for d in all_days if not today or d.day >= today]
    if not daily:
        raise WeatherAPIError("Open-Meteo returned no forecast days for this location.")

    return ForecastBundle(
        location=location,
        current=current,
        daily=tuple(daily),
        timezone=str(payload.get("timezone") or location.timezone),
        fetched_at=datetime.now(),
        previous_day=past[-1] if past else None,
        hourly=_parse_hourly(payload.get("hourly")),
    )


def daily_to_weather_values(day: DailyForecast, basis: str = "max") -> dict[str, float | None]:
    """Map one forecast day onto the four advisory inputs.

    temperature = daily max / mean / min (selectable), rainfall = daily
    precipitation sum, humidity = daily mean, wind = daily maximum.
    Missing values stay None so validation can report them.
    """
    if basis not in TEMPERATURE_BASES:
        raise ValueError(f"Unknown temperature basis '{basis}'.")
    temperature = {"max": day.temperature_max, "mean": day.temperature_mean, "min": day.temperature_min}[basis]
    return {
        "temperature": temperature,
        "rainfall": day.precipitation_sum,
        "humidity": day.humidity_mean,
        "wind_speed": day.wind_speed_max,
    }


def current_to_weather_values(bundle: ForecastBundle) -> dict[str, float | None]:
    """Map current conditions onto the advisory inputs.

    Current precipitation covers only a 15-minute interval, so the rainfall
    input uses today's forecast precipitation total instead.
    """
    if bundle.current is None:
        raise WeatherAPIError("Current conditions are not available for this location.")
    today_rain = bundle.daily[0].precipitation_sum if bundle.daily else None
    return {
        "temperature": bundle.current.temperature,
        "rainfall": today_rain,
        "humidity": bundle.current.humidity,
        "wind_speed": bundle.current.wind_speed,
    }


def _to_outlook_day(d: DailyForecast):
    from weather_outlook import OutlookDay

    return OutlookDay(
        day=d.day, temp_max=d.temperature_max, temp_min=d.temperature_min,
        temp_mean=d.temperature_mean, rainfall=d.precipitation_sum, humidity=d.humidity_mean,
        wind_max=d.wind_speed_max, rain_probability=d.precipitation_probability,
    )


def bundle_to_outlook(bundle: ForecastBundle):
    """Convert an Open-Meteo bundle into the API-independent WeatherOutlook."""
    from weather_outlook import WeatherOutlook

    return WeatherOutlook(
        days=tuple(_to_outlook_day(d) for d in bundle.daily),
        reference_time=bundle.reference_time,
        rainfall_previous_24h=bundle.rainfall_previous_24h,
        rainfall_next_24h=bundle.rainfall_next_24h,
        soil_moisture=bundle.soil_moisture,
        soil_temperature=bundle.soil_temperature,
        previous_day=_to_outlook_day(bundle.previous_day) if bundle.previous_day else None,
        location_label=bundle.location.display_name,
        provider="Open-Meteo",
        data_kind="model",
    )
