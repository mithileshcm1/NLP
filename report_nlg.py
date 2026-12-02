"""
report_nlg.py - Rule-based NLG for the detailed agricultural advisory report.

Input: structured decisions (weather advisory, forecast summary, planting
decision, crop assessments, nutrient focus, product matches).
Output: an 11-section natural-language report.

The pipeline mirrors nlp_engine.py:
* content determination  -> which factors, crops, nutrients and products to mention
* document planning      -> fixed section order, blocks per crop
* microplanning          -> template choice (seeded), slot filling, aggregation of
                            reasons into lists, discourse connectives, de-duplication
                            (each nutrient's general role is explained once)
* surface realisation    -> units, plurals, articles, capitalisation, punctuation

Every filled template is recorded as a TraceEntry for explainability.
"""

from __future__ import annotations

import random
from dataclasses import dataclass, field
from datetime import date
from typing import Sequence

import agri_templates as AT
from agri_context import IRRIGATION, SOIL_TYPES, FarmContext
from crop_engine import AVOID, CATEGORY_LABELS, HIGH, MODERATE, CropAssessment, CropRecommendations, Reason
from crop_knowledge import CropProfile
from fertilizer_products import ProductRecommendation
from forecast_analysis import HEAVY_RAIN_MM, HOT_DAY_C, RAINY_DAY_MM, STRONG_WIND_KMH, ForecastSummary, imd_category
from nlp_engine import (
    Advisory,
    TraceEntry,
    capitalise_first,
    ensure_full_stop,
    fill_template,
    format_number,
    join_list,
    lower_first,
    normalise,
)
from nutrient_knowledge import NUTRIENTS
from planting_engine import BLOCKS, CAUTION, INSUFFICIENT, SUPPORTS, UNKNOWN, PlantingDecision, PlantingFactor
from weather_outlook import WeatherOutlook

# ---------------------------------------------------------------- formatting


def t_(v: float | None) -> str:
    return "unknown" if v is None else f"{format_number(v)} °C"


def mm(v: float | None) -> str:
    return "unknown" if v is None else f"{format_number(v)} mm"


def pct(v: float | None) -> str:
    return "unknown" if v is None else f"{format_number(v)}%"


def kmh(v: float | None) -> str:
    return "unknown" if v is None else f"{format_number(v)} km/h"


def plural(n: int, word: str) -> str:
    return f"{n} {word}" if n == 1 else f"{n} {word}s"


def day_label(d: date) -> str:
    return f"{d:%a} {d.day} {d:%b}"


def article_for(phrase: str) -> str:
    """'a' or 'an', handling acronyms such as NPK, SSP, NP(S)."""
    first = phrase.split(" ", 1)[0]
    letters = "".join(ch for ch in first if ch.isalpha())
    if len(letters) > 1 and letters.isupper():
        return "an" if letters[0] in "AEFHILMNORSX" else "a"
    return "an" if phrase[:1].lower() in "aeio" else "a"


def or_list(items: Sequence[str]) -> str:
    items = list(items)
    return items[0] if len(items) == 1 else ", ".join(items[:-1]) + " or " + items[-1]


# ------------------------------------------------------------------- output


@dataclass
class ReportBlock:
    title: str
    paragraphs: list[str] = field(default_factory=list)
    bullets: list[str] = field(default_factory=list)


@dataclass
class ReportSection:
    number: int
    key: str
    title: str
    paragraphs: list[str] = field(default_factory=list)
    blocks: list[ReportBlock] = field(default_factory=list)
    bullets: list[str] = field(default_factory=list)


@dataclass
class DayAction:
    label: str
    event: str
    text: str


SECTION_TITLES = (
    ("assessment", "Overall Agricultural Assessment"),
    ("decision", "Plantation Readiness Decision"),
    ("current", "Explanation of Current Weather Conditions"),
    ("outlook", "Seven-Day Weather Outlook"),
    ("crops", "Recommended Crops"),
    ("avoid", "Crops to Avoid"),
    ("irrigation", "Irrigation Recommendations"),
    ("nutrients", "Nutrient and Fertilizer Recommendations"),
    ("products", "Suggested Fertilizer Products and Brands"),
    ("precautions", "Important Precautions"),
    ("actions", "Recommended Actions for the Next Seven Days"),
)

DRYNESS_RULES = {"HEAT_WATER_STRESS", "HIGH_EVAPORATION", "DRY_SPELL_WATCH", "LOW_HUMIDITY"}

IMPLICATION_PHRASES = {
    "WATERLOGGING_AHEAD": "possible waterlogging from the rain expected this week",
    "DRY_SPELL_AHEAD": "a dry spell in the coming days",
    "IRRIGATION_DEMAND": "higher irrigation demand on hot days",
    "WIND_YOUNG_PLANTS": "strong winds that could damage young plants",
    "FROST_NIGHTS": "frost risk on cold nights",
}


class ReportWriter:
    """Builds the report sections; one instance per report."""

    def __init__(self, seed: int):
        self.rng = random.Random(seed)
        self.trace: list[TraceEntry] = []
        self._seen: set[str] = set()

    # --------------------------------------------------------- core helper
    def say(self, section: str, source: str, templates: Sequence[str], slots: dict | None = None,
            dedupe: bool = True) -> str:
        """Choose a template, fill it and realise a sentence (empty if duplicate)."""
        index = self.rng.randrange(len(templates))
        text = ensure_full_stop(capitalise_first(fill_template(templates[index], slots or {})))
        key = normalise(text)
        if dedupe and key in self._seen:
            return ""
        self._seen.add(key)
        self.trace.append(TraceEntry(section, source, f"{source}#{index + 1}", templates[index], text))
        return text

    @staticmethod
    def para(*sentences: str) -> str:
        return " ".join(s for s in sentences if s)


# ------------------------------------------------------------------ slots


def crop_slots(crop: CropProfile | None) -> dict:
    if crop is None:
        return {"crop": "The crop", "crop_l": "the crop"}
    return {"crop": crop.name, "crop_l": lower_first(crop.name)}


def factor_slots(factor: PlantingFactor, crop: CropProfile | None, context: FarmContext) -> tuple[str, dict]:
    f, key = factor.facts, factor.key
    slots = dict(crop_slots(crop))
    slots["season"] = context.season_name
    if "crop_seasons" in f:
        slots["crop_seasons"] = or_list(f["crop_seasons"])
    if key.startswith("TEMP_"):
        slots.update(mean=t_(f["mean"]), lo=format_number(f["lo"]), hi=t_(f["hi"]), direction=f.get("direction", ""))
    if key == "HEAT_AHEAD":
        slots.update(temp_max=t_(f["temp_max"]), limit=t_(f["limit"]))
    if key == "FROST_AHEAD":
        slots.update(temp_min=t_(f["temp_min"]), nights=plural(f["nights"], "night"))
    if key == "HEAVY_RAIN":
        slots.update(max_rain=mm(f["max_rain"]))
        if f.get("tolerance") == "tolerant":
            key = "HEAVY_RAIN_TOLERANT"
    if key == "WET_WEEK" and f.get("tolerance") == "tolerant":
        key = "WET_WEEK_TOLERANT"
    if key in ("RAIN_SUPPORTS", "DRY_IRRIGATED", "DRY_LOW_NEED", "DRY_RAINFED", "WET_WEEK", "WET_WEEK_TOLERANT"):
        slots.update(total=mm(f.get("total")), rainy_days=f.get("rainy_days", 0))
        slots["irrigation_phrase"] = ("depends on rain" if f.get("irrigation") == "rainfed"
                                      else "has only limited irrigation")
    if key.startswith("SOIL_") and "sm" in f:
        slots["sm"] = f"{f['sm']:.2f}"
    if key in ("SOIL_POOR_MATCH", "SOIL_GOOD_MATCH"):
        slots["soil"] = SOIL_TYPES[f["soil"]]
    if key == "WIND_AHEAD":
        slots.update(max_wind=kmh(f["max_wind"]), days=plural(f["days"], "day"))
    if key == "HUMID_DISEASE":
        slots["humidity"] = pct(f["humidity"])
    if key == "NOT_MAJOR_STATE":
        slots["state"] = f["state"]
    return key, slots


def reason_phrase(r: Reason, crop: CropProfile, context: FarmContext) -> tuple[tuple[str, bool], dict]:
    f = r.facts
    slots = {"season": context.season_name, "state": f.get("state", context.state or "")}
    if "crop_seasons" in f:
        slots["crop_seasons"] = or_list(f["crop_seasons"])
    if r.key == "TEMPERATURE":
        lo, hi = f["lo"], f["hi"]
        slots.update(mean=t_(f["mean"]), lo=format_number(lo), hi=t_(hi))
        if f["fit"] == "marginal":
            slots["fit_phrase"] = "slightly outside"
        else:
            slots["fit_phrase"] = "well below" if f["mean"] < lo else "well above"
    if r.key == "SOIL":
        slots["soil"] = lower_first(SOIL_TYPES[f["soil"]])
    return (r.key, r.positive), slots


# -------------------------------------------------------------- the report


@dataclass
class ReportInputs:
    advisory: Advisory
    context: FarmContext
    outlook: WeatherOutlook | None
    summary: ForecastSummary | None
    decision: PlantingDecision
    crops: CropRecommendations
    nutrient_crops: list[CropProfile]
    products: dict[str, list[ProductRecommendation]]


def write_report(inp: ReportInputs, seed: int) -> tuple[list[ReportSection], list[DayAction], list[TraceEntry]]:
    w = ReportWriter(seed)
    sections = {key: ReportSection(i + 1, key, title) for i, (key, title) in enumerate(SECTION_TITLES)}
    crop = inp.decision.crop
    cs = crop_slots(crop)
    ctx = inp.context

    _decision(w, sections["decision"], inp, cs)
    _current(sections["current"], inp)
    _outlook(w, sections["outlook"], inp)
    _crops(w, sections["crops"], sections["avoid"], inp)
    _irrigation(w, sections["irrigation"], inp, crop, cs)
    _nutrients(w, sections["nutrients"], inp)
    _products(w, sections["products"], inp)
    _precautions(w, sections["precautions"], inp, crop)
    actions = _actions(w, sections["actions"], inp, cs)
    _assessment(w, sections["assessment"], inp, cs, ctx)
    return list(sections.values()), actions, w.trace


# ------------------------------------------------------------- 1. assessment
def _assessment(w: ReportWriter, sec: ReportSection, inp: ReportInputs, cs: dict, ctx: FarmContext) -> None:
    note = " (detected from today's date)" if ctx.season_was_detected else ""
    s1 = w.say("Assessment", "assessment_opener", AT.ASSESSMENT_OPENERS,
               {"place": ctx.place_label, "season": ctx.season_name, "season_note": note})
    s2 = w.say("Assessment", f"assessment_{inp.decision.status.lower()}", AT.ASSESSMENT_DECISION[inp.decision.status], cs)
    if inp.crops.available:
        good = [a.crop.name for a in inp.crops.assessments if a.category == HIGH][:3] or \
               [a.crop.name for a in inp.crops.assessments if a.category == MODERATE][:3]
        s3 = (w.say("Assessment", "assessment_crops", AT.ASSESSMENT_CROPS,
                    {"crops": join_list([lower_first(g) for g in good])})
              if good else w.say("Assessment", "no_high", AT.NO_HIGH_CROPS))
    else:
        s3 = w.say("Assessment", "no_crop_location",
                   AT.NO_CROP_LOCATION if inp.crops.reason == "location_missing" else AT.NO_CROP_OUTSIDE_INDIA)
    # Today's dryness concerns are dropped when the week ahead is wet, so the
    # summary does not contradict the outlook (consistency control).
    wet_week = bool(inp.summary and inp.summary.total_rain is not None and inp.summary.total_rain >= 40)
    risks = [lower_first(c.concern) for c in inp.advisory.conditions
             if c.kind == "risk" and c.priority in ("High", "Medium")
             and not (wet_week and c.rule_id in DRYNESS_RULES)][:2]
    if inp.summary:
        risks += [IMPLICATION_PHRASES[i.key] for i in inp.summary.implications if i.key in IMPLICATION_PHRASES]
    risks = list(dict.fromkeys(risks))[:4]
    s4 = (w.say("Assessment", "assessment_risks", AT.ASSESSMENT_RISKS, {"risks": join_list(risks)})
          if risks else w.say("Assessment", "assessment_no_risks", AT.ASSESSMENT_NO_RISKS))
    place = inp.outlook.location_label if inp.outlook and inp.outlook.location_label else ctx.place_label
    src = fill_template(AT.SOURCE_PHRASES.get(inp.advisory.source.kind, "{place}"), {"place": place})
    s5 = w.say("Assessment", "assessment_data", AT.ASSESSMENT_DATA, {"source": src})
    sec.paragraphs.append(w.para(s1, s2, s3, s4))
    sec.paragraphs.append(s5)


# --------------------------------------------------------------- 2. decision
def _decision(w: ReportWriter, sec: ReportSection, inp: ReportInputs, cs: dict) -> None:
    d = inp.decision
    opener = w.say("Decision", f"decision_{d.status.lower()}", AT.DECISION_OPENERS[d.status], cs)
    if d.status == INSUFFICIENT:
        detail = w.say("Decision", "insufficient", AT.INSUFFICIENT_DETAIL, {"missing": join_list(list(d.missing))})
        sec.paragraphs.append(w.para(opener, detail))
        sec.paragraphs.append(w.say("Decision", "closing", AT.DECISION_CLOSING))
        return

    def group(effect: str, intro: Sequence[str], intro_id: str) -> str:
        factors = d.by_effect(effect)
        if not factors:
            return ""
        sentences = []
        for factor in factors:
            key, slots = factor_slots(factor, d.crop, inp.context)
            sentences.append(w.say("Decision", key, AT.FACTOR_TEMPLATES[key], slots))
        return w.para(w.say("Decision", intro_id, intro, dedupe=False), *sentences)

    order = ([(BLOCKS, AT.BLOCK_INTRO, "block_intro"), (CAUTION, AT.CAUTION_INTRO, "caution_intro"),
              (SUPPORTS, AT.SUPPORT_INTRO, "support_intro")] if d.status == "WAIT" else
             [(SUPPORTS, AT.SUPPORT_INTRO, "support_intro"), (CAUTION, AT.CAUTION_INTRO, "caution_intro")])
    order.append((UNKNOWN, AT.UNKNOWN_INTRO, "unknown_intro"))
    sec.paragraphs.append(opener)
    for effect, intro, intro_id in order:
        text = group(effect, intro, intro_id)
        if text:
            sec.paragraphs.append(text)
    basis = "model forecasts" + ("" if inp.context.soil_known else " and incomplete soil information")
    conf = w.say("Decision", "confidence", AT.CONFIDENCE_SENTENCE,
                 {"confidence_l": d.confidence.lower(), "basis": basis})
    sec.paragraphs.append(w.para(conf, w.say("Decision", "closing", AT.DECISION_CLOSING)))


# ---------------------------------------------------------- 3. current weather
def _current(sec: ReportSection, inp: ReportInputs) -> None:
    # Produced by the original rule-based weather NLG pipeline (nlp_engine.py).
    sec.paragraphs.append(inp.advisory.paragraphs[0])


# ---------------------------------------------------------------- 4. outlook
def _outlook(w: ReportWriter, sec: ReportSection, inp: ReportInputs) -> None:
    s, o = inp.summary, inp.outlook
    if s is None or o is None:
        sec.paragraphs.append(w.say("Outlook", "no_outlook", AT.NO_OUTLOOK))
        return
    if s.total_rain is not None and s.rainy_days:
        wet = s.wettest_day
        rain = w.say("Outlook", "outlook_rain", AT.OUTLOOK_RAIN["rain"], {
            "horizon": s.horizon, "total": mm(s.total_rain), "rainy_days": s.rainy_days,
            "rainy_word": "day" if s.rainy_days == 1 else "days",
            "wettest_day": day_label(wet.day), "max_rain": mm(wet.rainfall), "imd": imd_category(wet.rainfall).lower()})
    else:
        rain = w.say("Outlook", "outlook_dry", AT.OUTLOOK_RAIN["dry"], {
            "horizon": s.horizon, "total": mm(s.total_rain), "dry_spell": s.longest_dry_spell})
    temp = w.say("Outlook", "outlook_temp", AT.OUTLOOK_TEMP, {
        "temp_max": t_(s.temp_max), "temp_min": t_(s.temp_min), "trend": s.temperature_trend})
    hw = w.say("Outlook", "outlook_hw", AT.OUTLOOK_HUMIDITY_WIND, {
        "humidity": pct(s.mean_humidity), "hum_trend": s.humidity_trend, "max_wind": kmh(s.max_wind),
        "wind_trend": s.wind_trend})
    if s.rain_previous_24h is not None and s.rain_next_24h is not None:
        h24 = w.say("Outlook", "outlook_24h", AT.OUTLOOK_24H, {"prev": mm(s.rain_previous_24h),
                                                              "next": mm(s.rain_next_24h)})
    else:
        h24 = w.say("Outlook", "outlook_24h_missing", AT.OUTLOOK_24H_MISSING)
    sec.paragraphs.append(w.para(rain, temp, hw, h24))

    connectives = ["In addition,", "Also,", "Furthermore,"]
    impl = []
    for i, imp in enumerate(s.implications):
        f = imp.facts
        slots = {
            "wettest": day_label(f["wettest"]) if f.get("wettest") else "mid-week",
            "dry_spell": f.get("dry_spell", ""), "hot_days": f.get("hot_days", ""),
            "hot_word": "day" if f.get("hot_days") == 1 else "days", "temp_max": t_(f.get("temp_max")),
            "wind_days": f.get("wind_days", ""), "wind_word": "day" if f.get("wind_days") == 1 else "days",
            "max_wind": kmh(f.get("max_wind")), "temp_min": t_(f.get("temp_min")), "trend": f.get("trend", ""),
        }
        text = w.say("Outlook", imp.key, AT.IMPLICATION_TEMPLATES[imp.key], slots)
        if text and impl:
            text = f"{connectives[(len(impl) - 1) % len(connectives)]} {lower_first(text)}"
        if text:
            impl.append(text)
    if impl:
        sec.paragraphs.append(" ".join(impl))
    sec.paragraphs.append(w.say("Outlook", "observation_note", AT.OBSERVATION_NOTE, {"provider": o.provider}))


# ------------------------------------------------------------ 5 & 6. crops
def crop_details(a: CropAssessment) -> list[str]:
    """The structured fields shown for every crop (suitability, season, temperature, water, ...)."""
    c = a.crop
    water = (f"{c.water_level.title()}; FAO indicative seasonal need {c.water_need[0]}–{c.water_need[1]} mm "
             f"(drought sensitivity: {c.drought_sensitivity})" if c.water_need else
             f"{c.water_level.title()} (qualitative; drought sensitivity: {c.drought_sensitivity})")
    timing = {"START": "Can plant now", "PRECAUTIONS": "Can plant now with precautions",
              "WAIT": "Wait before planting", "INSUFFICIENT": "Timing not assessed (no forecast)"}[a.decision.status]
    return [
        f"Suitability: {CATEGORY_LABELS[a.category]}",
        f"Planting season: {', '.join(s.title() for s in c.seasons)}. {c.season_note}",
        f"Temperature: indicative optimum mean {format_number(c.temp_optimum[0])}–{t_(c.temp_optimum[1])}; heat "
        f"stress above about {t_(c.heat_sensitive_above)}" + ("; frost sensitive" if c.frost_sensitive else ""),
        f"Water requirement: {water}",
        f"Soil: {c.soil_note}",
        f"Rainfall considerations: {c.rainfall_note}",
        f"Precautions: {' '.join(c.precautions)}",
        f"Plant now or wait: {timing}",
    ]


def _crop_paragraph(w: ReportWriter, a: CropAssessment, ctx: FarmContext) -> str:
    slots = {"crop": a.crop.name, "place": ctx.place_label}
    opener = w.say("Crops", f"crop_{a.category}", AT.CROP_CATEGORY_OPENERS[a.category], slots, dedupe=False)

    def phrases(reasons: list[Reason]) -> list[str]:
        out = []
        for r in reasons:
            key, s = reason_phrase(r, a.crop, ctx)
            if key in AT.CROP_REASON_TEMPLATES:
                out.append(fill_template(AT.CROP_REASON_TEMPLATES[key][0], s))
        return out

    pos, neg = phrases(a.positives), phrases(a.negatives)
    if a.category == AVOID:
        why = w.say("Crops", "crop_why_avoid", AT.CROP_WHY_AVOID, {"reasons": join_list(neg)}, dedupe=False) if neg else ""
        return w.para(opener, why)
    s_pos = w.say("Crops", "crop_why_pos", AT.CROP_WHY_POSITIVE, {"reasons": join_list(pos)}, dedupe=False) if pos else ""
    s_neg = w.say("Crops", "crop_why_neg", AT.CROP_WHY_NEGATIVE, {"reasons": join_list(neg)}, dedupe=False) if neg else ""
    timing = w.say("Crops", f"timing_{a.decision.status.lower()}", AT.CROP_TIMING[a.decision.status], dedupe=False)
    return w.para(opener, s_pos, s_neg, timing)


def _crops(w: ReportWriter, sec: ReportSection, avoid: ReportSection, inp: ReportInputs) -> None:
    recs = inp.crops
    if not recs.available:
        msg = AT.NO_CROP_LOCATION if recs.reason == "location_missing" else AT.NO_CROP_OUTSIDE_INDIA
        sec.paragraphs.append(w.say("Crops", "no_crops", msg))
        avoid.paragraphs.append("Crops to avoid are identified once the region is known.")
        return
    good = [a for a in recs.assessments if a.category in (HIGH, MODERATE)]
    if not any(a.category == HIGH for a in good):
        sec.paragraphs.append(w.say("Crops", "no_high", AT.NO_HIGH_CROPS))
    for a in good[:6]:
        sec.blocks.append(ReportBlock(f"{a.crop.name} ({a.crop.local_name}) · {CATEGORY_LABELS[a.category]}",
                                      [_crop_paragraph(w, a, inp.context)], crop_details(a)))
    bad = [a for a in recs.assessments if a.category == AVOID]
    if not bad:
        avoid.paragraphs.append(w.say("Avoid", "no_avoid", AT.NO_AVOID))
        return
    avoid.paragraphs.append(w.say("Avoid", "avoid_intro", AT.AVOID_INTRO))
    for a in bad:
        avoid.blocks.append(ReportBlock(f"{a.crop.name} ({a.crop.local_name})", [_crop_paragraph(w, a, inp.context)]))


# ------------------------------------------------------------- 7. irrigation
def _irrigation(w: ReportWriter, sec: ReportSection, inp: ReportInputs, crop: CropProfile | None, cs: dict) -> None:
    s, irr = inp.summary, inp.context.irrigation
    sentences = []
    if s is None or s.total_rain is None:
        sentences.append(w.say("Irrigation", "no_forecast", AT.IRRIGATION_TEMPLATES["no_forecast"]))
    else:
        wetness = "wet" if (s.total_rain >= 40 or s.heavy_rain_days) else "dry" if s.total_rain < 10 else "moderate"
        key = ("rainfed_" if irr == "rainfed" else "irrigated_") + wetness
        sentences.append(w.say("Irrigation", key, AT.IRRIGATION_TEMPLATES[key], {"total": mm(s.total_rain)}))
        if s.hot_days:
            sentences.append(w.say("Irrigation", "heat", AT.IRRIGATION_TEMPLATES["heat"], {"temp_max": t_(s.temp_max)}))
        if s.soil_moisture is not None:
            sentences.append(w.say("Irrigation", "soil_moisture", AT.IRRIGATION_TEMPLATES["soil_moisture"],
                                   {"sm": f"{s.soil_moisture:.2f}"}))
    if crop is not None:
        if crop.water_need:
            sentences.append(w.say("Irrigation", "crop_need", AT.IRRIGATION_TEMPLATES["crop_need"], {
                **cs, "need_lo": crop.water_need[0], "need_hi": crop.water_need[1],
                "drought": crop.drought_sensitivity}))
        else:
            sentences.append(w.say("Irrigation", "crop_need_qualitative", AT.IRRIGATION_TEMPLATES["crop_need_qualitative"],
                                   {**cs, "level": crop.water_level}))
    sec.paragraphs.append(w.para(*sentences))
    sec.bullets.append(f"Reported irrigation: {IRRIGATION[irr]}")


# -------------------------------------------------------------- 8. nutrients
def _nutrients(w: ReportWriter, sec: ReportSection, inp: ReportInputs) -> None:
    if not inp.nutrient_crops:
        sec.paragraphs.append("Nutrient recommendations are given once a crop is selected or recommended.")
        return
    soil_known = inp.context.soil_known
    sec.paragraphs.append(
        w.say("Nutrients", "soil_test_known", AT.SOIL_TEST_KNOWN_TYPE,
              {"soil": lower_first(SOIL_TYPES[inp.context.soil])})
        if soil_known else w.say("Nutrients", "soil_test_unknown", AT.SOIL_TEST_UNKNOWN))
    explained: list[str] = []
    for crop in inp.nutrient_crops:
        cs = crop_slots(crop)
        names = [f"{NUTRIENTS[n].name.lower()} ({n})" for n in crop.nutrient_focus]
        sentences = [w.say("Nutrients", "crop_intro", AT.NUTRIENT_CROP_INTRO, {**cs, "nutrients": join_list(names)},
                           dedupe=False)]
        if crop.legume:
            sentences.append(w.say("Nutrients", "legume", AT.LEGUME_NOTE, cs, dedupe=False))
        for n, note in crop.nutrient_notes.items():
            if n == "N" and crop.legume:
                continue  # already expressed by the legume note (avoid repetition)
            sentences.append(w.say("Nutrients", f"note_{n}", AT.NUTRIENT_CROP_NOTE, {**cs, "note": lower_first(note)},
                                   dedupe=False))
        sec.blocks.append(ReportBlock(crop.name, [w.para(*sentences)]))
        explained += [n for n in crop.nutrient_focus if n not in explained]
    guide = []
    for n in explained:  # each nutrient's general role explained once (redundancy control)
        info = NUTRIENTS[n]
        guide.append(w.say("Nutrients", f"nutrient_{n}", AT.NUTRIENT_SENTENCE, {
            "name": info.name, "symbol": info.symbol, "role": info.role, "why": info.why_needed,
            "timing": info.timing, "methods": info.methods, "precautions": info.precautions}))
    sec.blocks.append(ReportBlock("What each nutrient does", guide))
    sec.paragraphs.append(w.say("Nutrients", "overuse", AT.OVERUSE_NOTE))


# --------------------------------------------------------------- 9. products
def _products(w: ReportWriter, sec: ReportSection, inp: ReportInputs) -> None:
    if not inp.products:
        sec.paragraphs.append("Product suggestions are given once a crop is selected or recommended.")
        return
    sec.paragraphs.append(w.say("Products", "distinction", AT.PRODUCT_DISTINCTION))
    for crop in inp.nutrient_crops:
        sentences = []
        for rec in inp.products.get(crop.key, []):
            covers = join_list([NUTRIENTS[n].name.lower() for n in rec.covers])
            name = rec.type.name
            sentences.append(w.say("Products", f"product_{rec.type.key}", AT.PRODUCT_SENTENCE, {
                "covers": covers, "article": article_for(name), "type_name": name, "type_name_l": lower_first(name),
                "composition": rec.type.composition, "reason": ensure_full_stop(rec.reason)}, dedupe=False))
            if rec.brands:
                brands = join_list([f"{b.brand} {b.product}" for b in rec.brands])
                sentences.append(w.say("Products", "brands", AT.PRODUCT_BRANDS, {"brands": brands}, dedupe=False))
            else:
                sentences.append(w.say("Products", "generic", AT.PRODUCT_GENERIC, dedupe=False))
            if rec.alternative_note:
                sentences.append(rec.alternative_note)
        sec.blocks.append(ReportBlock(crop.name, sentences))


# ------------------------------------------------------------ 10. precautions
def _precautions(w: ReportWriter, sec: ReportSection, inp: ReportInputs, crop: CropProfile | None) -> None:
    if len(inp.advisory.paragraphs) > 1:
        sec.paragraphs.append(inp.advisory.paragraphs[1])   # from the weather NLG pipeline
    if crop is not None:
        sec.bullets.extend(crop.precautions)
    for f in inp.decision.by_effect(CAUTION):
        key, slots = factor_slots(f, crop, inp.context)
        text = fill_template(AT.FACTOR_TEMPLATES[key][0], slots)
        sec.bullets.append(ensure_full_stop(capitalise_first(text)))
    sec.paragraphs.append(w.say("Precautions", "general", AT.PRECAUTION_GENERAL))


# ---------------------------------------------------------------- 11. actions
def day_event(d, frost_c: float) -> str:
    if d.temp_min is not None and d.temp_min <= frost_c:
        return "frost"
    r = d.rainfall or 0
    if r >= HEAVY_RAIN_MM:
        return "heavy_rain"
    if (d.wind_max or 0) >= STRONG_WIND_KMH:
        return "windy"
    if r >= 15.6:
        return "moderate_rain"
    if r >= RAINY_DAY_MM:
        return "light_rain"
    if (d.temp_max or 0) >= HOT_DAY_C:
        return "hot"
    return "dry"


def _actions(w: ReportWriter, sec: ReportSection, inp: ReportInputs, cs: dict) -> list[DayAction]:
    from config import DEFAULT_THRESHOLDS

    first = fill_template(AT.DAY_FIRST_ACTION[inp.decision.status], cs)
    actions: list[DayAction] = []
    if inp.outlook is None:
        actions.append(DayAction("Now", "plan", first))
        actions.append(DayAction("This week", "monitor", "Fetch a forecast for your location and monitor soil "
                                                         "moisture and local weather warnings."))
    else:
        groups: list[list] = []
        for d in inp.outlook.days:
            ev = day_event(d, DEFAULT_THRESHOLDS.frost_risk_temperature)
            if groups and groups[-1][0] == ev:
                groups[-1][1].append(d)
            else:
                groups.append([ev, [d]])
        for i, (ev, days) in enumerate(groups):
            label = day_label(days[0].day) if len(days) == 1 else f"{day_label(days[0].day)} – {day_label(days[-1].day)}"
            text = w.say("Actions", ev, AT.DAY_ACTION_TEMPLATES[ev], dedupe=False)
            if i == 0:
                text = f"{first} {text}"
            actions.append(DayAction(label, ev, text))
    sec.bullets = [f"{a.label}: {a.text}" for a in actions]
    return actions
