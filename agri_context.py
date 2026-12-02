"""
agri_context.py - Farm and location context supplied by the farmer.

Weather alone is not enough to decide what or when to plant. This module
captures the extra context (location, state, crop, soil, irrigation, season)
and validates it at the trust boundary.
"""

from __future__ import annotations

import re
from dataclasses import dataclass, field
from datetime import date

INDIAN_STATES: tuple[str, ...] = (
    "Andhra Pradesh", "Arunachal Pradesh", "Assam", "Bihar", "Chhattisgarh", "Goa", "Gujarat",
    "Haryana", "Himachal Pradesh", "Jharkhand", "Karnataka", "Kerala", "Madhya Pradesh",
    "Maharashtra", "Manipur", "Meghalaya", "Mizoram", "Nagaland", "Odisha", "Punjab", "Rajasthan",
    "Sikkim", "Tamil Nadu", "Telangana", "Tripura", "Uttar Pradesh", "Uttarakhand", "West Bengal",
    # Union Territories
    "Andaman and Nicobar Islands", "Chandigarh", "Dadra and Nagar Haveli and Daman and Diu", "Delhi",
    "Jammu and Kashmir", "Ladakh", "Lakshadweep", "Puducherry",
)
OUTSIDE_INDIA = "Outside India"
STATE_OPTIONS: tuple[str, ...] = INDIAN_STATES + (OUTSIDE_INDIA,)

SOIL_TYPES: dict[str, str] = {
    "unknown": "Not known",
    "alluvial": "Alluvial",
    "black": "Black (regur)",
    "red": "Red",
    "laterite": "Laterite",
    "sandy": "Sandy / desert",
    "loamy": "Loamy",
    "clay": "Clayey (heavy)",
}

IRRIGATION: dict[str, str] = {
    "rainfed": "Rainfed (no irrigation)",
    "limited": "Limited / supplementary irrigation",
    "assured": "Assured irrigation",
}

SEASONS: dict[str, str] = {
    "auto": "Auto-detect from today's date",
    "kharif": "Kharif (monsoon season)",
    "rabi": "Rabi (winter season)",
    "zaid": "Zaid (summer season)",
}
SEASON_NAMES = {"kharif": "Kharif", "rabi": "Rabi", "zaid": "Zaid"}

# Broad, all-India calendar. Actual windows differ by state and year.
SEASON_MONTHS = {
    "kharif": (6, 7, 8, 9),          # June - September (monsoon)
    "rabi": (10, 11, 12, 1, 2),      # October - February
    "zaid": (3, 4, 5),               # March - May
}

_LOCATION_PATTERN = re.compile(r"^[\w\s.,'()\-/]+$", re.UNICODE)


class FarmContextError(ValueError):
    def __init__(self, errors: dict[str, str]):
        self.errors = errors
        super().__init__(" ".join(errors.values()))


def detect_season(on: date) -> str:
    """Broad Indian cropping season for a calendar date."""
    for season, months in SEASON_MONTHS.items():
        if on.month in months:
            return season
    return "rabi"  # unreachable: every month belongs to a season


@dataclass(frozen=True)
class FarmContext:
    location: str = ""
    state: str | None = None
    crop: str | None = None          # crop key or None = "recommend crops"
    soil: str = "unknown"
    irrigation: str = "rainfed"
    season: str = "auto"
    today: date = field(default_factory=date.today)

    @property
    def resolved_season(self) -> str:
        return detect_season(self.today) if self.season == "auto" else self.season

    @property
    def season_name(self) -> str:
        return SEASON_NAMES[self.resolved_season]

    @property
    def season_was_detected(self) -> bool:
        return self.season == "auto"

    @property
    def in_india(self) -> bool:
        return self.state is not None and self.state != OUTSIDE_INDIA

    @property
    def has_location(self) -> bool:
        return bool(self.location.strip()) or self.state is not None

    @property
    def soil_known(self) -> bool:
        return self.soil != "unknown"

    @property
    def place_label(self) -> str:
        parts = [p for p in (self.location.strip(), self.state if self.in_india else None) if p]
        return ", ".join(parts) if parts else "an unspecified location"

    @property
    def geocode_query(self) -> str:
        return self.location.strip()


def validate_farm_context(raw: dict, known_crops: tuple[str, ...] = ()) -> FarmContext:
    """Validate raw form values; collect all problems before raising."""
    errors: dict[str, str] = {}
    location = str(raw.get("location") or "").strip()
    if len(location) > 100:
        errors["location"] = "Location must be 100 characters or fewer."
    elif location and not _LOCATION_PATTERN.match(location):
        errors["location"] = "Location may contain only letters, numbers, spaces and . , ' ( ) - /"

    state = raw.get("state") or None
    if state is not None and state not in STATE_OPTIONS:
        errors["state"] = "Please choose a state from the list."

    crop = raw.get("crop") or None
    if crop is not None and known_crops and crop not in known_crops:
        errors["crop"] = "Unknown crop selected."

    soil = raw.get("soil") or "unknown"
    if soil not in SOIL_TYPES:
        errors["soil"] = "Unknown soil type."
    irrigation = raw.get("irrigation") or "rainfed"
    if irrigation not in IRRIGATION:
        errors["irrigation"] = "Unknown irrigation option."
    season = raw.get("season") or "auto"
    if season not in SEASONS:
        errors["season"] = "Unknown season."

    today = raw.get("today") or date.today()
    if not isinstance(today, date):
        errors["today"] = "Invalid date."

    if errors:
        raise FarmContextError(errors)
    return FarmContext(location, state, crop, soil, irrigation, season, today)
