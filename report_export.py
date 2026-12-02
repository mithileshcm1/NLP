"""
report_export.py - Plain-text export of a generated advisory.
"""

from __future__ import annotations

import textwrap

from config import DEFAULT_THRESHOLDS, INPUT_BOUNDS, PARAMETERS, Thresholds
from nlp_engine import Advisory, format_number

WIDTH = 78


def _wrap(text: str, indent: str = "") -> str:
    return textwrap.fill(text, width=WIDTH, initial_indent=indent, subsequent_indent=indent)


def _rule(char: str = "=") -> str:
    return char * WIDTH


def build_text_report(advisory: Advisory, thresholds: Thresholds = DEFAULT_THRESHOLDS) -> str:
    """Render an advisory as a self-contained, readable text document."""
    lines: list[str] = [
        _rule(),
        "AGRICULTURAL WEATHER ADVISORY".center(WIDTH),
        "Automated Weather Advisory Text Generator (Rule-Based NLG)".center(WIDTH),
        _rule(),
        f"Generated : {advisory.generated_at:%d %B %Y, %H:%M}",
        f"Source    : {advisory.source.label}",
        f"Alert     : {advisory.alert_level}",
        "",
        _wrap(advisory.headline.upper()),
        _rule("-"),
        "",
    ]
    for paragraph in advisory.paragraphs:
        lines += [_wrap(paragraph), ""]

    lines += [_rule("-"), "WEATHER INPUT AND CLASSIFICATION", _rule("-")]
    for p in PARAMETERS:
        bound = INPUT_BOUNDS[p]
        value = f"{format_number(getattr(advisory.weather, p))} {bound.unit}"
        lines.append(f"  {bound.label:<12} {value:>12}   ->  {getattr(advisory.classification, p)}")
    lines.append("")

    lines += [_rule("-"), "IDENTIFIED WEATHER CONDITIONS", _rule("-")]
    if advisory.conditions:
        for c in advisory.conditions:
            lines.append(_wrap(f"- [{c.priority}] {c.label} ({c.evidence})", "  "))
    else:
        lines.append("  - None identified under the configured rules.")
    lines.append("")

    lines += [_rule("-"), "POTENTIAL AGRICULTURAL CONCERNS", _rule("-")]
    lines += [_wrap(f"- {c}", "  ") for c in advisory.concerns] or ["  - None identified."]
    if advisory.favourable:
        lines += ["", "  Favourable conditions:"]
        lines += [_wrap(f"+ {f}", "  ") for f in advisory.favourable]
    lines.append("")

    lines += [_rule("-"), "RECOMMENDED ACTIONS (BY PRIORITY)", _rule("-")]
    if advisory.actions:
        for priority, items in advisory.actions.items():
            lines.append(f"  {priority} priority:")
            lines += [_wrap(f"{i}. {item}", "    ") for i, item in enumerate(items, 1)]
            lines.append("")
    else:
        lines += ["  - No specific actions required.", ""]

    lines += [_rule("-"), "RULE ENGINE TRACE", _rule("-")]
    for e in advisory.engine_result.evaluations:
        if e.fired:
            lines.append(_wrap(f"- {e.rule.rule_id}: {e.status}. IF {e.rule.logic}.", "  "))
    lines.append("")

    lines += [_rule("-"), "CLASSIFICATION THRESHOLDS (ILLUSTRATIVE)", _rule("-")]
    for p in PARAMETERS:
        bands = thresholds.bands_for(p)
        ranges = ", ".join(f"{cat}: {rng}" for cat, rng in bands.describe())
        lines.append(_wrap(f"{INPUT_BOUNDS[p].label}: {ranges}", "  "))
    lines += ["", _rule("-"), "DISCLAIMER", _rule("-"), _wrap(advisory.disclaimer), _rule(), ""]
    return "\n".join(lines)


def report_filename(advisory: Advisory) -> str:
    return f"weather_advisory_{advisory.generated_at:%Y%m%d_%H%M%S}.txt"


def build_full_text_report(report) -> str:
    """Plain-text export of the complete decision-support report."""
    lines = [_rule(), report.title.upper().center(WIDTH), "Rule-based NLG decision support".center(WIDTH), _rule(),
             f"Generated : {report.generated_at:%d %B %Y, %H:%M}",
             f"Source    : {report.advisory.source.label}",
             f"Decision  : {report.headline} (confidence: {report.decision.confidence})", ""]
    for s in report.sections:
        lines += [_rule("-"), f"{s.number}. {s.title.upper()}", _rule("-")]
        lines += [_wrap(p) + "\n" for p in s.paragraphs]
        for b in s.blocks:
            lines.append(b.title)
            lines += [_wrap(p, "  ") for p in b.paragraphs]
            lines += [_wrap(f"- {x}", "  ") for x in b.bullets]
            lines.append("")
        lines += [_wrap(f"- {x}", "  ") for x in s.bullets]
        lines.append("")
    lines += [_rule("-"), "REFERENCES", _rule("-")]
    lines += [_wrap(f"- {r.publisher}. {r.title}. {r.url}", "  ") for r in report.references]
    lines += ["", _rule("-"), "DISCLAIMER", _rule("-"), _wrap(report.advisory.disclaimer), _rule(), ""]
    return "\n".join(lines)


def full_report_filename(report) -> str:
    return f"agri_advisory_{report.generated_at:%Y%m%d_%H%M%S}.txt"
