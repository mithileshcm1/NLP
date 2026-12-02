"""
nlp_engine.py - Stage 4: rule-based, template-driven Natural Language Generation.

The generator follows the classic NLG pipeline (Reiter & Dale, 2000):

1. Content determination   choose which messages to express: active rules
                           (conditions/concerns) and their recommended actions.
                           Duplicate actions are merged, contradictory actions
                           resolved by priority, subsumed actions dropped.
2. Document planning       order and group the messages: overview -> risks
                           (by priority) -> favourable notes -> actions grouped
                           by priority -> disclaimer.
3. Microplanning           lexicalisation (category -> words), template
                           selection, slot filling, aggregation of actions into
                           lists, discourse connectives, context-sensitive intros.
4. Surface realisation     capitalisation, articles, list punctuation,
                           number formatting, sentence-level de-duplication.

Template choices are made with a seeded random generator, so the same input
always yields the same text (reproducible), while a different `variation`
produces a paraphrase of the same content.
"""

from __future__ import annotations

import hashlib
import random
import re
import string
from dataclasses import dataclass, field
from datetime import datetime
from typing import Any, Mapping

import advisory_templates as T
from config import DEFAULT_THRESHOLDS, PRIORITIES, PRIORITY_RANK, Thresholds
from weather_rules import (
    FAVOURABLE,
    RISK,
    RuleEngineResult,
    WeatherClassification,
    WeatherInput,
    classify_weather,
    evaluate_rules,
    validate_weather_input,
)

# ==========================================================================
# Data source description (used in the text so we never misrepresent data)
# ==========================================================================


@dataclass(frozen=True)
class DataSource:
    """Where the weather values came from.

    subject/verb are used in the overview sentence, e.g.
    "The entered weather data indicate ...".
    """

    kind: str          # manual | sample | forecast | current
    label: str         # short label for the UI and history
    subject: str       # noun phrase for the overview sentence
    verb: str          # agreeing verb for `subject`
    description: str   # phrase used in the disclaimer / export

    @staticmethod
    def manual() -> "DataSource":
        return DataSource("manual", "Manual input", "the entered weather data", "indicate",
                          "manually entered weather values")

    @staticmethod
    def sample(name: str) -> "DataSource":
        return DataSource("sample", f"Sample: {name}", f"the '{name}' sample scenario", "describes",
                          f"the illustrative '{name}' sample scenario (not real observations)")

    @staticmethod
    def open_meteo_forecast(location: str, date_text: str, basis: str) -> "DataSource":
        return DataSource(
            "forecast", f"Open-Meteo forecast · {location} · {date_text}",
            f"the Open-Meteo forecast for {location} on {date_text}", "indicates",
            f"Open-Meteo model forecast data for {location} on {date_text} "
            f"(temperature = daily {basis}); forecasts are model estimates, not observations",
        )

    @staticmethod
    def open_meteo_current(location: str, time_text: str) -> "DataSource":
        return DataSource(
            "current", f"Open-Meteo current · {location} · {time_text}",
            f"the latest Open-Meteo data for {location}", "indicates",
            f"Open-Meteo current-conditions model data for {location} at {time_text} "
            "(rainfall = forecast daily total); values are model estimates, not station observations",
        )


# ==========================================================================
# Output structures
# ==========================================================================


@dataclass
class ConditionItem:
    rule_id: str
    label: str
    concern: str
    kind: str
    priority: str
    evidence: str


@dataclass
class SelectedAction:
    action_id: str
    priority: str
    source_rules: list[str]
    text: str = ""          # realised verb phrase
    template_id: str = ""


@dataclass
class TraceEntry:
    section: str
    source: str
    template_id: str
    template: str
    text: str


@dataclass
class GenerationTrace:
    sentences: list[TraceEntry] = field(default_factory=list)
    merged_duplicates: list[str] = field(default_factory=list)
    resolved_conflicts: list[str] = field(default_factory=list)
    removed_subsumed: list[str] = field(default_factory=list)
    removed_duplicate_text: list[str] = field(default_factory=list)


@dataclass
class Advisory:
    headline: str
    alert_level: str
    paragraphs: list[str]                 # narrative body (conditions, then actions)
    disclaimer: str
    conditions: list[ConditionItem]
    concerns: list[str]
    favourable: list[str]
    actions: dict[str, list[str]]         # priority -> bullet sentences
    weather: WeatherInput
    classification: WeatherClassification
    engine_result: RuleEngineResult
    trace: GenerationTrace
    source: DataSource
    seed: int
    generated_at: datetime

    @property
    def narrative(self) -> str:
        return "\n\n".join(self.paragraphs)

    @property
    def full_text(self) -> str:
        return f"{self.headline}\n\n{self.narrative}\n\n{self.disclaimer}"

    @property
    def action_count(self) -> int:
        return sum(len(v) for v in self.actions.values())


class TemplateError(KeyError):
    """A template referenced a slot that was not provided."""


# ==========================================================================
# Surface-realisation helpers
# ==========================================================================


def format_number(value: float) -> str:
    """38.0 -> '38', 2.5 -> '2.5'."""
    value = round(float(value), 1)
    return str(int(value)) if value.is_integer() else f"{value:.1f}"


def capitalise_first(text: str) -> str:
    return text[:1].upper() + text[1:] if text else text


def lower_first(text: str) -> str:
    """Lower-case the first letter unless the first word is an acronym/number."""
    if not text:
        return text
    first_word = text.split(" ", 1)[0]
    if first_word.isupper() and len(first_word) > 1:
        return text
    return text[:1].lower() + text[1:]


def indefinite_article(phrase: str) -> str:
    return "an" if phrase[:1].lower() in "aeio" else "a"


def join_list(items: list[str]) -> str:
    """British-style list: 'a', 'a and b', 'a, b and c'.

    If any item already contains a comma, items are separated with
    semicolons ('a, x; b; and c') so the list boundaries stay unambiguous.
    """
    items = [i for i in items if i]
    if not items:
        return ""
    if len(items) == 1:
        return items[0]
    if any("," in i for i in items):
        return "; ".join(items[:-1]) + "; and " + items[-1]
    return ", ".join(items[:-1]) + " and " + items[-1]


def ensure_full_stop(text: str) -> str:
    text = text.strip()
    return text if text.endswith((".", "!", "?")) else text + "."


def normalise(text: str) -> str:
    """Normalised form used for textual duplicate detection."""
    text = text.lower().translate(str.maketrans("", "", string.punctuation))
    return re.sub(r"\s+", " ", text).strip()


def fill_template(template: str, slots: Mapping[str, str]) -> str:
    """Fill a str.format template, raising TemplateError on unknown slots."""
    needed = {name for _, name, _, _ in string.Formatter().parse(template) if name}
    missing = needed - slots.keys()
    if missing:
        raise TemplateError(f"Template slots not provided: {sorted(missing)}")
    return template.format(**slots)


def stable_seed(weather: WeatherInput, variation: int = 0) -> int:
    """Deterministic seed from the input values (independent of PYTHONHASHSEED)."""
    key = f"{weather.temperature}|{weather.rainfall}|{weather.humidity}|{weather.wind_speed}|{variation}"
    return int(hashlib.md5(key.encode("utf-8")).hexdigest()[:8], 16)


# ==========================================================================
# Lexicalisation
# ==========================================================================


def describe_temperature(value: float, category: str) -> str:
    adj = T.OVERVIEW_ADJECTIVES["temperature"][category]
    return f"{indefinite_article(adj)} {adj} temperature of {format_number(value)} °C"


def describe_rainfall(value: float, category: str) -> str:
    if value == 0:
        return "no rainfall"
    adj = T.OVERVIEW_ADJECTIVES["rainfall"][category]
    return f"{adj} rainfall of {format_number(value)} mm"


def describe_humidity(value: float, category: str) -> str:
    adj = T.OVERVIEW_ADJECTIVES["humidity"][category]
    return f"{adj} relative humidity of {format_number(value)}%"


def describe_wind(value: float, category: str) -> str:
    if value == 0:
        return "still air with no measurable wind"
    adj = T.OVERVIEW_ADJECTIVES["wind_speed"][category]
    return f"{adj} winds of {format_number(value)} km/h"


def build_slots(weather: WeatherInput, classes: WeatherClassification, kind: str = RISK) -> dict[str, str]:
    """Slot values for rule-sentence templates."""
    rain_np = T.LEXICON["rainfall"][classes.rainfall]
    if kind == FAVOURABLE:
        rain_np = T.FAVOURABLE_RAIN_NP.get(classes.rainfall, rain_np)
    slots = {
        "temp": f"{format_number(weather.temperature)} °C",
        "rain": f"{format_number(weather.rainfall)} mm",
        "humidity": f"{format_number(weather.humidity)}%",
        "wind": f"{format_number(weather.wind_speed)} km/h",
        "temp_np": T.LEXICON["temperature"][classes.temperature],
        "rain_np": rain_np,
        "humidity_np": T.LEXICON["humidity"][classes.humidity],
        "wind_np": T.LEXICON["wind_speed"][classes.wind_speed],
    }
    for key in ("temp_np", "rain_np", "humidity_np", "wind_np"):
        slots[f"{key}_cap"] = capitalise_first(slots[key])
    return slots


# ==========================================================================
# The generator
# ==========================================================================


class AdvisoryGenerator:
    """Turns structured weather values into a natural-language advisory."""

    def __init__(self, thresholds: Thresholds = DEFAULT_THRESHOLDS):
        self.thresholds = thresholds

    # ---------------------------------------------------------------- public
    def generate(
        self,
        weather: WeatherInput | Mapping[str, Any],
        source: DataSource | None = None,
        variation: int = 0,
    ) -> Advisory:
        # Stage 1: input processing
        if not isinstance(weather, WeatherInput):
            weather = validate_weather_input(weather)
        source = source or DataSource.manual()
        # Stage 2: classification
        classes = classify_weather(weather, self.thresholds)
        # Stage 3: rule engine
        result = evaluate_rules(weather, classes, self.thresholds)
        # Stage 4: NLG
        seed = stable_seed(weather, variation)
        rng = random.Random(seed)
        trace = GenerationTrace()

        active = result.active
        risks = [e for e in active if e.rule.kind == RISK]
        favourable = [e for e in active if e.rule.kind == FAVOURABLE]

        # 4.1 Content determination
        conditions = [
            ConditionItem(e.rule.rule_id, T.RULE_TEXTS[e.rule.rule_id].condition_label,
                          T.RULE_TEXTS[e.rule.rule_id].concern, e.rule.kind, e.rule.priority, e.evidence)
            for e in active
        ]
        actions = self._select_actions(result, trace)

        # 4.2-4.4 Document planning, microplanning and realisation
        alert_level = self._alert_level(risks, favourable)
        headline = self._headline(alert_level, risks, favourable)
        conditions_paragraph = self._conditions_paragraph(weather, classes, source, risks, favourable, rng, trace)
        action_paragraph = self._actions_paragraph(actions, weather, classes, rng, trace)
        disclaimer = self._fill_traced(
            "Disclaimer", "closing", T.DISCLAIMER_TEMPLATES, {"source": source.description}, rng, trace
        )

        bullets: dict[str, list[str]] = {p: [] for p in PRIORITIES}
        for action in actions:
            bullets[action.priority].append(ensure_full_stop(capitalise_first(action.text)))

        return Advisory(
            headline=headline,
            alert_level=alert_level,
            paragraphs=[p for p in (conditions_paragraph, action_paragraph) if p],
            disclaimer=disclaimer,
            conditions=conditions,
            concerns=_unique([c.concern for c in conditions if c.kind == RISK]),
            favourable=_unique([c.concern for c in conditions if c.kind == FAVOURABLE]),
            actions={p: v for p, v in bullets.items() if v},
            weather=weather,
            classification=classes,
            engine_result=result,
            trace=trace,
            source=source,
            seed=seed,
            generated_at=datetime.now(),
        )

    # ------------------------------------------------ content determination
    def _select_actions(self, result: RuleEngineResult, trace: GenerationTrace) -> list[SelectedAction]:
        """Collect actions from active rules (already sorted by priority).

        * duplicates: the same action requested by several rules is kept once,
          at the highest priority, and records every source rule;
        * contradictions: an action whose conflict group already contains an
          action with a different stance is dropped (higher priority wins);
        * subsumption: specific actions covered by a more general selected
          action are dropped.
        """
        selected: dict[str, SelectedAction] = {}
        for evaluation in result.active:
            rule = evaluation.rule
            for action_id in rule.actions:
                template = T.ACTIONS[action_id]
                if action_id in selected:
                    selected[action_id].source_rules.append(rule.rule_id)
                    trace.merged_duplicates.append(
                        f"'{action_id}' from {rule.rule_id} merged with the copy already selected "
                        f"from {selected[action_id].source_rules[0]}"
                    )
                    continue
                if template.conflict_group:
                    clash = next(
                        (s for s in selected.values()
                         if T.ACTIONS[s.action_id].conflict_group == template.conflict_group
                         and T.ACTIONS[s.action_id].stance != template.stance),
                        None,
                    )
                    if clash:
                        trace.resolved_conflicts.append(
                            f"'{action_id}' ({template.stance}, from {rule.rule_id}) contradicts "
                            f"'{clash.action_id}' ({T.ACTIONS[clash.action_id].stance}, from "
                            f"{clash.source_rules[0]}, {clash.priority} priority); kept the latter"
                        )
                        continue
                selected[action_id] = SelectedAction(action_id, rule.priority, [rule.rule_id])

        for action_id in list(selected):
            covering = [a for a in T.ACTIONS[action_id].subsumed_by if a in selected]
            if covering:
                trace.removed_subsumed.append(f"'{action_id}' is covered by '{covering[0]}'")
                del selected[action_id]

        ordered = sorted(selected.values(), key=lambda a: PRIORITY_RANK[a.priority])
        return ordered

    # ---------------------------------------------------- document planning
    @staticmethod
    def _alert_level(risks, favourable) -> str:
        if risks:
            return min((e.rule.priority for e in risks), key=PRIORITY_RANK.__getitem__)
        return "Favourable" if favourable else "None"

    @staticmethod
    def _headline(alert_level: str, risks, favourable) -> str:
        prefix = T.HEADLINE_PREFIX[alert_level]
        if risks:
            parts = _unique([T.RULE_TEXTS[e.rule.rule_id].headline for e in risks])
            main = parts[0] if len(parts) == 1 else f"{parts[0]} and {parts[1]}"
            if len(parts) > 2:
                extra = len(parts) - 2
                main += f" (+{extra} more concern{'s' if extra > 1 else ''})"
        elif favourable:
            main = T.RULE_TEXTS[favourable[0].rule.rule_id].headline
        else:
            main = T.NO_CONCERN_HEADLINE
        return f"{prefix}: {main}"

    # --------------------------------------------- microplanning / realising
    def _fill_traced(self, section, source, templates, slots, rng, trace) -> str:
        index = rng.randrange(len(templates))
        text = ensure_full_stop(capitalise_first(fill_template(templates[index], slots)))
        trace.sentences.append(TraceEntry(section, source, f"{source}#{index + 1}", templates[index], text))
        return text

    def _conditions_paragraph(self, weather, classes, source, risks, favourable, rng, trace) -> str:
        overview_slots = {
            "subject": source.subject,
            "subject_cap": capitalise_first(source.subject),
            "verb": source.verb,
            "temp_desc": describe_temperature(weather.temperature, classes.temperature),
            "rain_desc": describe_rainfall(weather.rainfall, classes.rainfall),
            "humidity_desc": describe_humidity(weather.humidity, classes.humidity),
            "wind_desc": describe_wind(weather.wind_speed, classes.wind_speed),
        }
        sentences = [self._fill_traced("Overview", "overview", T.OVERVIEW_TEMPLATES, overview_slots, rng, trace)]

        connectives = list(T.ADDITIVE_CONNECTIVES)
        rng.shuffle(connectives)
        seen = {normalise(sentences[0])}

        def add(evaluation, connective: str | None) -> None:
            rule = evaluation.rule
            text_def = T.RULE_TEXTS[rule.rule_id]
            slots = build_slots(weather, classes, rule.kind)
            index = rng.randrange(len(text_def.sentences))
            body = ensure_full_stop(fill_template(text_def.sentences[index], slots))
            key = normalise(body)
            if key in seen:
                trace.removed_duplicate_text.append(f"Sentence from {rule.rule_id} repeated earlier text")
                return
            seen.add(key)
            text = f"{connective} {lower_first(body)}" if connective else capitalise_first(body)
            sentences.append(text)
            trace.sentences.append(TraceEntry(
                "Conditions", rule.rule_id, f"{rule.rule_id}#{index + 1}", text_def.sentences[index], text))

        for i, evaluation in enumerate(risks):
            add(evaluation, None if i == 0 else connectives[(i - 1) % len(connectives)])

        for i, evaluation in enumerate(favourable):
            if risks and i == 0:
                connective = rng.choice(T.CONTRASTIVE_CONNECTIVES)
            elif i > 0:
                connective = "In addition,"
            else:
                connective = None
            add(evaluation, connective)

        if not risks and not favourable:
            sentences.append(T.NO_CONCERN_SENTENCE)
        return " ".join(sentences)

    def _actions_paragraph(self, actions, weather, classes, rng, trace) -> str:
        slots = build_slots(weather, classes)
        for action in actions:
            variants = T.ACTIONS[action.action_id].variants
            index = rng.randrange(len(variants))
            action.text = fill_template(variants[index], slots)
            action.template_id = f"{action.action_id}#{index + 1}"

        # Safety net: drop actions whose realised text duplicates another.
        seen: set[str] = set()
        unique_actions = []
        for action in actions:
            key = normalise(action.text)
            if key in seen:
                trace.removed_duplicate_text.append(f"Action text of '{action.action_id}' duplicated")
                continue
            seen.add(key)
            unique_actions.append(action)
        actions[:] = unique_actions

        if not actions:
            trace.sentences.append(TraceEntry("Actions", "fallback", "no_action#1",
                                              T.NO_ACTION_SENTENCE, T.NO_ACTION_SENTENCE))
            return T.NO_ACTION_SENTENCE

        sentences = []
        first_group = True
        for priority in PRIORITIES:
            group = [a for a in actions if a.priority == priority]
            if not group:
                continue
            chunks = [group[i:i + T.MAX_ACTIONS_PER_SENTENCE]
                      for i in range(0, len(group), T.MAX_ACTIONS_PER_SENTENCE)]
            for c, chunk in enumerate(chunks):
                position = "continue" if c > 0 else ("first" if first_group else "subsequent")
                options = T.PRIORITY_INTROS[priority][position]
                index = rng.randrange(len(options))
                aggregated = join_list([a.text for a in chunk])
                text = ensure_full_stop(fill_template(options[index], {"actions": aggregated}))
                sentences.append(text)
                trace.sentences.append(TraceEntry(
                    "Actions", f"{priority} priority: " + ", ".join(a.template_id for a in chunk),
                    f"intro_{priority.lower()}_{position}#{index + 1}", options[index], text))
            first_group = False
        return " ".join(sentences)


def _unique(items: list[str]) -> list[str]:
    seen, out = set(), []
    for item in items:
        if item not in seen:
            seen.add(item)
            out.append(item)
    return out


def generate_advisory(
    weather: WeatherInput | Mapping[str, Any],
    source: DataSource | None = None,
    variation: int = 0,
    thresholds: Thresholds = DEFAULT_THRESHOLDS,
) -> Advisory:
    """Convenience wrapper around `AdvisoryGenerator.generate`."""
    return AdvisoryGenerator(thresholds).generate(weather, source, variation)
