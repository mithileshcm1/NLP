"""
decision_support.py - Orchestrates the complete decision-support pipeline.

Structured weather data
  -> weather classification + agricultural rule engine   (weather_rules.py)
  -> weather advisory NLG                                 (nlp_engine.py)
  -> 7-day outlook analysis                               (forecast_analysis.py)
  -> crop screening + planting decision                   (crop_engine.py, planting_engine.py)
  -> nutrient focus + fertiliser type / product matching  (fertilizer_products.py)
  -> detailed report NLG                                  (report_nlg.py)

This module does not import the weather API: callers pass a WeatherOutlook
built from any source (or None when only manual values are available).
"""

from __future__ import annotations

from dataclasses import dataclass
from datetime import datetime
from typing import Any, Mapping

import agri_templates as AT
from agri_context import FarmContext
from config import DEFAULT_THRESHOLDS, Thresholds
from crop_engine import HIGH, CropRecommendations, recommend_crops, target_crop
from crop_knowledge import CropProfile
from fertilizer_products import ProductRecommendation, recommend_products
from forecast_analysis import ForecastSummary, summarise_outlook
from nlp_engine import Advisory, DataSource, TraceEntry, fill_template, generate_advisory
from planting_engine import PlantingDecision, assess_planting
from references import REFERENCES, Reference
from report_nlg import DayAction, ReportInputs, ReportSection, crop_slots, write_report
from weather_outlook import WeatherOutlook
from weather_rules import WeatherInput

BASE_REFERENCES = ("OPEN_METEO", "IMD_RAIN", "FAO_IWM3", "FAO_PNFS", "FAO_ECOCROP", "DES", "SHC", "KVK", "ICAR",
                   "TNAU", "FCO")
MAX_NUTRIENT_CROPS = 3


@dataclass
class DecisionReport:
    title: str
    headline: str
    generated_at: datetime
    context: FarmContext
    advisory: Advisory
    outlook: WeatherOutlook | None
    summary: ForecastSummary | None
    decision: PlantingDecision
    crops: CropRecommendations
    nutrient_crops: list[CropProfile]
    products: dict[str, list[ProductRecommendation]]
    sections: list[ReportSection]
    actions: list[DayAction]
    trace: list[TraceEntry]
    references: list[Reference]
    seed: int

    @property
    def summary_text(self) -> str:
        return " ".join(self.sections[0].paragraphs)

    def section(self, key: str) -> ReportSection:
        return next(s for s in self.sections if s.key == key)

    @property
    def plain_text(self) -> str:
        """Whole report as plain text (used for tests and text export)."""
        out = [self.title, self.headline, ""]
        for s in self.sections:
            out.append(f"{s.number}. {s.title}")
            out += s.paragraphs
            for b in s.blocks:
                out.append(b.title)
                out += b.paragraphs
                out += [f"- {x}" for x in b.bullets]
            out += [f"- {x}" for x in s.bullets]
            out.append("")
        return "\n".join(out)


def _nutrient_crops(target: CropProfile | None, recs: CropRecommendations) -> list[CropProfile]:
    chosen: list[CropProfile] = [target] if target else []
    if recs.available:
        for a in recs.assessments:
            if len(chosen) >= MAX_NUTRIENT_CROPS:
                break
            if a.category == HIGH and a.crop not in chosen:
                chosen.append(a.crop)
    return chosen


def build_report(
    weather: WeatherInput | Mapping[str, Any],
    source: DataSource,
    context: FarmContext,
    outlook: WeatherOutlook | None = None,
    variation: int = 0,
    thresholds: Thresholds = DEFAULT_THRESHOLDS,
) -> DecisionReport:
    advisory = generate_advisory(weather, source, variation, thresholds)
    classes = advisory.classification
    summary = summarise_outlook(outlook, thresholds) if outlook and outlook.days else None
    if summary is None:
        outlook = None
    recs = recommend_crops(context, advisory.weather, classes, summary)
    target = target_crop(context, recs)
    assessed = recs.get(target.key) if target and recs.available else None
    decision = assessed.decision if assessed else assess_planting(target, context, advisory.weather, classes, summary)

    nutrient_crops = _nutrient_crops(target, recs)
    products = {c.key: recommend_products(c, context.soil) for c in nutrient_crops}

    inputs = ReportInputs(advisory, context, outlook, summary, decision, recs, nutrient_crops, products)
    sections, actions, trace = write_report(inputs, advisory.seed)

    ref_keys = list(BASE_REFERENCES)
    for c in nutrient_crops:
        ref_keys += list(c.references)
    for recs_list in products.values():
        for r in recs_list:
            ref_keys += list(r.type.references) + [b.reference for b in r.brands]
    references = [REFERENCES[k] for k in dict.fromkeys(ref_keys)]

    headline = fill_template(AT.DECISION_HEADLINES[decision.status], crop_slots(decision.crop))
    headline = headline[:1].upper() + headline[1:]
    return DecisionReport(
        title=fill_template(AT.TITLE, {"place": context.place_label}),
        headline=headline,
        generated_at=advisory.generated_at,
        context=context, advisory=advisory, outlook=outlook, summary=summary, decision=decision,
        crops=recs, nutrient_crops=nutrient_crops, products=products, sections=sections, actions=actions,
        trace=trace, references=references, seed=advisory.seed,
    )
