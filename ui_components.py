"""
ui_components.py - Apple Human Interface Guidelines-inspired design system.

Principles applied: clarity (one focal point per view, generous whitespace,
system font stack), deference (restrained colour, content-first cards with
hairline separators), depth (subtle layered shadows), consistency (8-pt
spacing scale, shared radii), and semantic colours for status.

Every function returns an HTML string rendered with
st.markdown(..., unsafe_allow_html=True). All dynamic text is escaped.
Colours come from CSS variables so light and dark appearance share markup.
"""

from __future__ import annotations

from html import escape

from config import INPUT_BOUNDS, PARAMETERS
from crop_engine import AVOID, CATEGORY_LABELS, HIGH, CropAssessment
from fertilizer_products import ProductRecommendation
from nlp_engine import Advisory, format_number
from nutrient_knowledge import NutrientInfo
from planting_engine import DECISION_LABELS
from references import Reference

ICONS = {"temperature": "🌡️", "rainfall": "🌧️", "humidity": "💧", "wind_speed": "💨"}

# Semantic tone of each weather category.
CATEGORY_TONE = {
    "temperature": {"Low": "blue", "Moderate": "green", "High": "amber", "Extreme": "red"},
    "rainfall": {"No Rain": "amber", "Light": "green", "Moderate": "blue", "Heavy": "red"},
    "humidity": {"Low": "amber", "Moderate": "green", "High": "amber", "Very High": "red"},
    "wind_speed": {"Calm": "green", "Moderate": "green", "Strong": "amber", "Very Strong": "red"},
}
# Fixed hex values for Plotly (charts cannot read CSS variables).
TONE_HEX = {
    "light": {"green": "#248A3D", "amber": "#B26B00", "red": "#C42B1C", "blue": "#0A66C2", "grey": "#8E8E93"},
    "dark": {"green": "#30D158", "amber": "#FF9F0A", "red": "#FF453A", "blue": "#64A8FF", "grey": "#8E8E93"},
}
# Backwards-compatible names used by charts.py
TONE_COLOURS = TONE_HEX["light"]
GAUGE_MAX = {"temperature": 50.0, "rainfall": 100.0, "humidity": 100.0, "wind_speed": 60.0}

DECISION_TONE = {"START": "green", "PRECAUTIONS": "amber", "WAIT": "red", "INSUFFICIENT": "grey"}
DECISION_SYMBOL = {"START": "✓", "PRECAUTIONS": "!", "WAIT": "‖", "INSUFFICIENT": "?"}
ALERT_TONE = {"High": "red", "Medium": "amber", "Low": "green", "Favourable": "green", "None": "grey"}
ALERT_LABEL = {"High": "High alert", "Medium": "Medium alert", "Low": "Low alert",
               "Favourable": "Favourable", "None": "No concerns"}
PRIORITY_TONE = {"High": "red", "Medium": "amber", "Low": "green"}
CATEGORY_TONE_CROP = {"highly": "green", "moderately": "amber", "avoid": "red"}

_VARS = {
    "light": """
  --bg:#F5F5F7; --card:#FFFFFF; --card2:#FAFAFC; --fill:rgba(118,118,128,.08);
  --text:#1D1D1F; --text2:#6E6E73; --text3:#86868B; --sep:rgba(0,0,0,.08);
  --green:#248A3D; --green-bg:rgba(52,199,89,.12);
  --amber:#B26B00; --amber-bg:rgba(255,159,10,.14);
  --red:#C42B1C; --red-bg:rgba(255,59,48,.10);
  --blue:#0A66C2; --blue-bg:rgba(0,122,255,.09);
  --grey:#6E6E73; --grey-bg:rgba(118,118,128,.12);
  --shadow:0 1px 2px rgba(0,0,0,.04), 0 8px 28px rgba(0,0,0,.05);
  --shadow-hover:0 2px 4px rgba(0,0,0,.05), 0 12px 32px rgba(0,0,0,.08);""",
    "dark": """
  --bg:#000000; --card:#1C1C1E; --card2:#232325; --fill:rgba(118,118,128,.18);
  --text:#F5F5F7; --text2:#A1A1A6; --text3:#8E8E93; --sep:rgba(255,255,255,.10);
  --green:#30D158; --green-bg:rgba(48,209,88,.16);
  --amber:#FF9F0A; --amber-bg:rgba(255,159,10,.16);
  --red:#FF453A; --red-bg:rgba(255,69,58,.16);
  --blue:#64A8FF; --blue-bg:rgba(10,132,255,.18);
  --grey:#A1A1A6; --grey-bg:rgba(118,118,128,.24);
  --shadow:0 0 0 1px rgba(255,255,255,.06);
  --shadow-hover:0 0 0 1px rgba(255,255,255,.12);""",
}

_CSS = """
<style>
:root {{ {vars}
  --r-lg:20px; --r-md:14px; --r-sm:10px;
  --font:-apple-system, BlinkMacSystemFont, "SF Pro Text", "SF Pro Display", "Helvetica Neue", "Segoe UI", Roboto, Arial, sans-serif;
}}
html, body, [class*="css"] {{ font-family: var(--font); -webkit-font-smoothing: antialiased; }}
.block-container {{ padding-top: 5.2rem; padding-bottom: 4rem; max-width: 1180px; }}
header[data-testid="stHeader"] {{ background: transparent; }}
h1, h2, h3, h4, h5 {{ letter-spacing: -0.015em; }}

/* ---------- page header ---------- */
.ph {{ margin: 0 0 1.2rem 0; }}
.ph .eyebrow {{ color: var(--green); font-weight: 600; font-size: .82rem; letter-spacing: .02em; }}
.ph h1 {{ font-size: clamp(1.9rem, 3.4vw, 2.6rem); font-weight: 700; margin: .15rem 0 .35rem 0; padding: 0;
         color: var(--text); line-height: 1.1; }}
.ph p {{ color: var(--text2); font-size: 1.05rem; margin: 0; max-width: 46rem; line-height: 1.5; }}

.sect {{ font-size: 1.28rem; font-weight: 700; color: var(--text); margin: 2rem 0 .2rem 0; letter-spacing: -0.01em; }}
.sect-sub {{ color: var(--text2); font-size: .93rem; margin: 0 0 .9rem 0; line-height: 1.5; }}

/* ---------- cards ---------- */
.card {{ background: var(--card); border-radius: var(--r-lg); box-shadow: var(--shadow); padding: 1.35rem 1.5rem;
        border: 1px solid var(--sep); transition: box-shadow .2s ease, transform .2s ease; margin-bottom: 1rem; }}
.card:hover {{ box-shadow: var(--shadow-hover); }}
.card h3 {{ font-size: 1.08rem; font-weight: 650; margin: 0 0 .5rem 0; padding: 0; color: var(--text); }}
.card p {{ color: var(--text); line-height: 1.62; margin: .55rem 0 0 0; font-size: .98rem; }}
.muted {{ color: var(--text2); }} .small {{ font-size: .84rem; }} .tiny {{ font-size: .76rem; color: var(--text3); }}
.grid {{ display: grid; gap: .9rem; grid-template-columns: repeat(auto-fit, minmax(210px, 1fr)); margin-bottom: 1rem; }}
.grid.wide {{ grid-template-columns: repeat(auto-fit, minmax(320px, 1fr)); }}
.grid > .card {{ margin-bottom: 0; }}

/* ---------- pills ---------- */
.pill {{ display: inline-flex; align-items: center; gap: .35rem; border-radius: 999px; padding: .2rem .7rem;
        font-size: .78rem; font-weight: 600; line-height: 1.4; white-space: nowrap; }}
.t-green {{ color: var(--green); background: var(--green-bg); }} .t-amber {{ color: var(--amber); background: var(--amber-bg); }}
.t-red {{ color: var(--red); background: var(--red-bg); }} .t-blue {{ color: var(--blue); background: var(--blue-bg); }}
.t-grey {{ color: var(--grey); background: var(--grey-bg); }}
.c-green {{ color: var(--green); }} .c-amber {{ color: var(--amber); }} .c-red {{ color: var(--red); }}
.c-blue {{ color: var(--blue); }} .c-grey {{ color: var(--grey); }}

/* ---------- decision hero ---------- */
.hero {{ background: var(--card); border-radius: 24px; border: 1px solid var(--sep); box-shadow: var(--shadow);
        padding: 1.8rem 2rem; margin-bottom: 1.2rem; }}
.hero .row {{ display: flex; gap: 1.2rem; align-items: center; flex-wrap: wrap; }}
.hero .badge {{ width: 64px; height: 64px; border-radius: 18px; display: flex; align-items: center; justify-content: center;
               font-size: 1.9rem; font-weight: 700; flex: none; }}
.hero .label {{ font-size: .82rem; color: var(--text2); font-weight: 600; text-transform: uppercase; letter-spacing: .06em; }}
.hero .decision {{ font-size: clamp(1.6rem, 3vw, 2.2rem); font-weight: 700; letter-spacing: -0.02em; line-height: 1.15; }}
.hero .meta {{ color: var(--text2); font-size: .9rem; margin-top: .25rem; }}
.hero .summary {{ font-size: 1.04rem; line-height: 1.68; color: var(--text); margin: 1.2rem 0 0 0;
                 border-top: 1px solid var(--sep); padding-top: 1.1rem; }}

/* ---------- metric tiles ---------- */
.tile {{ background: var(--card); border: 1px solid var(--sep); border-radius: var(--r-md); padding: 1rem 1.1rem;
        box-shadow: var(--shadow); }}
.tile .k {{ color: var(--text2); font-size: .8rem; font-weight: 600; display: flex; justify-content: space-between; }}
.tile .v {{ font-size: 1.75rem; font-weight: 700; color: var(--text); margin: .3rem 0 .45rem 0; letter-spacing: -0.02em; }}
.tile .v small {{ font-size: .9rem; font-weight: 600; color: var(--text2); margin-left: .15rem; }}
.tile .bar {{ height: 4px; background: var(--fill); border-radius: 99px; overflow: hidden; margin-top: .7rem; }}
.tile .bar > div {{ height: 100%; border-radius: 99px; }}

/* ---------- weather advisory ---------- */
.advisory-card h2 {{ font-size: 1.3rem; font-weight: 700; margin: .65rem 0 .1rem 0; padding: 0; line-height: 1.3; }}
.note {{ margin-top: 1rem; background: var(--fill); border-radius: var(--r-sm); padding: .75rem .95rem; color: var(--text2);
        font-size: .84rem; line-height: 1.55; }}
.list {{ margin: 0; padding: 0; list-style: none; }}
.list li {{ padding: .62rem 0; border-bottom: 1px solid var(--sep); line-height: 1.5; font-size: .94rem; color: var(--text); }}
.list li:last-child {{ border-bottom: 0; }}
.list .ev {{ color: var(--text3); font-size: .8rem; margin-top: .15rem; }}
.prio-h {{ font-size: .76rem; font-weight: 700; text-transform: uppercase; letter-spacing: .06em; margin: .9rem 0 .2rem 0; }}

/* ---------- crop cards ---------- */
.crop .top {{ display: flex; justify-content: space-between; align-items: flex-start; gap: .6rem; }}
.crop .name {{ font-size: 1.15rem; font-weight: 700; color: var(--text); }}
.crop .local {{ color: var(--text3); font-size: .86rem; }}
.crop .why {{ margin: .7rem 0 .2rem 0; font-size: .95rem; line-height: 1.6; color: var(--text); }}
.kv {{ margin-top: 1rem; border-top: 1px solid var(--sep); font-size: .88rem; }}
.kv .kk {{ color: var(--text2); font-weight: 600; font-size: .76rem; text-transform: uppercase; letter-spacing: .05em;
          margin-top: .75rem; }}
.kv .vv {{ color: var(--text); line-height: 1.5; margin-top: .15rem; }}
@media (max-width: 640px) {{ .hero {{ padding: 1.3rem 1.2rem; }} .card {{ padding: 1.1rem 1.1rem; }}
  .block-container {{ padding-top: 3.6rem; }} }}

/* ---------- nutrients & products ---------- */
.nutrient .sym {{ width: 44px; height: 44px; border-radius: 12px; display: flex; align-items: center; justify-content: center;
                 font-weight: 700; font-size: 1.05rem; flex: none; }}
.nutrient .head {{ display: flex; gap: .8rem; align-items: center; }}
.nutrient dl {{ margin: .8rem 0 0 0; }} .nutrient dt {{ font-size: .78rem; color: var(--text2); font-weight: 600; margin-top: .55rem; }}
.nutrient dd {{ margin: .1rem 0 0 0; font-size: .9rem; line-height: 1.5; color: var(--text); }}
.product .grade {{ font-size: 1.05rem; font-weight: 700; color: var(--text); }}
.product .comp {{ font-family: ui-monospace, "SF Mono", Menlo, Consolas, monospace; font-size: .82rem; color: var(--text2); }}
.brand {{ display: flex; justify-content: space-between; gap: .6rem; align-items: center; padding: .6rem .75rem;
         background: var(--fill); border-radius: var(--r-sm); margin-top: .5rem; font-size: .88rem; }}
.brand a {{ color: var(--blue); text-decoration: none; font-weight: 600; white-space: nowrap; }}
.brand a:hover {{ text-decoration: underline; }}

/* ---------- report document ---------- */
.doc {{ background: var(--card); border: 1px solid var(--sep); border-radius: 24px; box-shadow: var(--shadow);
       padding: 2.2rem clamp(1.2rem, 4vw, 3rem); }}
.doc h2 {{ font-size: 1.7rem; font-weight: 700; margin: 0; padding: 0; }}
.doc h3 {{ font-size: 1.12rem; font-weight: 700; margin: 2rem 0 .3rem 0; padding: 0; color: var(--text); }}
.doc h3 .n {{ color: var(--text3); font-weight: 600; margin-right: .45rem; }}
.doc h4 {{ font-size: .98rem; font-weight: 650; margin: 1.1rem 0 .1rem 0; padding: 0; color: var(--text); }}
.doc p {{ line-height: 1.72; font-size: 1rem; color: var(--text); margin: .5rem 0; }}
.doc ul {{ margin: .35rem 0 .5rem 1.1rem; padding: 0; }} .doc li {{ margin: .25rem 0; line-height: 1.55; font-size: .93rem; }}
.doc .rule {{ border: 0; border-top: 1px solid var(--sep); margin: 1.6rem 0 0 0; }}
.refs li {{ font-size: .84rem; color: var(--text2); }} .refs a {{ color: var(--blue); text-decoration: none; word-break: break-all; }}

/* ---------- empty state ---------- */
.empty {{ text-align: center; padding: 3.2rem 1.2rem; background: var(--card); border-radius: 24px;
         border: 1px solid var(--sep); }}
.empty .glyph {{ font-size: 2.6rem; }} .empty h3 {{ font-size: 1.35rem; margin: .6rem 0 .3rem 0; }}
.empty p {{ color: var(--text2); max-width: 34rem; margin: 0 auto; line-height: 1.6; }}
.steps {{ display: grid; grid-template-columns: repeat(auto-fit, minmax(190px, 1fr)); gap: .8rem; margin-top: 1.4rem; text-align: left; }}
.steps div {{ background: var(--fill); border-radius: var(--r-md); padding: .9rem 1rem; font-size: .88rem; color: var(--text2); }}
.steps b {{ display: block; color: var(--text); margin-bottom: .2rem; }}

.compare-card h5 {{ margin: .5rem 0 .3rem 0; font-size: 1rem; line-height: 1.35; padding: 0; }}

/* ---------- Streamlit chrome ---------- */
section[data-testid="stSidebar"] .sb-title {{ font-size: 1.15rem; font-weight: 700; margin: .2rem 0 .1rem 0; }}
section[data-testid="stSidebar"] .sb-sub {{ font-size: .82rem; color: var(--text2); margin-bottom: .6rem; line-height: 1.45; }}
section[data-testid="stSidebar"] .sb-group {{ font-size: .74rem; font-weight: 700; color: var(--text2); text-transform: uppercase;
  letter-spacing: .07em; margin: 1.1rem 0 .35rem 0; }}
div[data-testid="stForm"] {{ background: var(--card); border: 1px solid var(--sep); border-radius: var(--r-lg); padding: 1.1rem 1.3rem; }}
div[data-testid="stSegmentedControl"] {{ margin-bottom: .6rem; }}
.stButton > button, .stDownloadButton > button, .stFormSubmitButton > button {{ font-weight: 600; transition: all .15s ease; }}
div[data-testid="stExpander"] details {{ border-radius: var(--r-md); }}
</style>
"""


def css(appearance: str = "light") -> str:
    return _CSS.format(vars=_VARS["dark" if appearance == "dark" else "light"])


def html_block(markup: str) -> str:
    """Strip indentation so Streamlit's markdown never renders HTML as a code block."""
    return "\n".join(line.strip() for line in markup.splitlines() if line.strip())


def pill(text: str, tone: str) -> str:
    return f'<span class="pill t-{tone}">{escape(text)}</span>'


def page_header(eyebrow: str, title: str, subtitle: str) -> str:
    return html_block(f"""<div class="ph"><div class="eyebrow">{escape(eyebrow)}</div>
        <h1>{escape(title)}</h1><p>{escape(subtitle)}</p></div>""")


def section(title: str, subtitle: str = "") -> str:
    sub = f'<div class="sect-sub">{escape(subtitle)}</div>' if subtitle else ""
    return f'<div class="sect">{escape(title)}</div>{sub}'


# ------------------------------------------------------------- decision hero
def decision_hero(report) -> str:
    d = report.decision
    tone = DECISION_TONE[d.status]
    crop = f"{d.crop.name} · " if d.crop else ""
    meta = (f"{escape(crop)}{escape(report.context.place_label)} · {escape(report.context.season_name)} season · "
            f"Confidence: {escape(d.confidence)}")
    return html_block(f"""
    <div class="hero">
      <div class="row">
        <div class="badge t-{tone}">{DECISION_SYMBOL[d.status]}</div>
        <div><div class="label">Plantation readiness</div>
          <div class="decision c-{tone}">{escape(report.headline)}</div>
          <div class="meta">{meta}</div></div>
      </div>
      <p class="summary">{escape(report.summary_text)}</p>
    </div>""")


# --------------------------------------------------------------- metric tiles
def weather_tile(parameter: str, value: float, category: str) -> str:
    bound = INPUT_BOUNDS[parameter]
    tone = CATEGORY_TONE[parameter][category]
    pct = max(3.0, min(100.0, value / GAUGE_MAX[parameter] * 100)) if value > 0 else 3.0
    return html_block(f"""<div class="tile"><div class="k"><span>{escape(bound.label)}</span>
        <span>{ICONS[parameter]}</span></div>
        <div class="v">{format_number(value)}<small>{escape(bound.unit)}</small></div>{pill(category, tone)}
        <div class="bar"><div style="width:{pct:.0f}%;background:var(--{tone})"></div></div></div>""")


def info_tile(label: str, value: str, unit: str = "", note: str = "", tone: str = "grey", icon: str = "") -> str:
    note_html = f'<div class="tiny">{escape(note)}</div>' if note else ""
    return html_block(f"""<div class="tile"><div class="k"><span>{escape(label)}</span><span>{icon}</span></div>
        <div class="v c-{tone}" style="color:var(--text)">{escape(value)}<small>{escape(unit)}</small></div>
        {note_html}</div>""")


def grid(items: list[str], wide: bool = False) -> str:
    return f'<div class="grid{" wide" if wide else ""}">{"".join(items)}</div>'


def weather_tiles(advisory: Advisory) -> str:
    return grid([weather_tile(p, getattr(advisory.weather, p), getattr(advisory.classification, p))
                 for p in PARAMETERS])


# --------------------------------------------------------- weather advisory
def advisory_card(advisory: Advisory) -> str:
    tone = ALERT_TONE[advisory.alert_level]
    paragraphs = "".join(f"<p>{escape(p)}</p>" for p in advisory.paragraphs)
    meta = f"{escape(advisory.source.label)} · {advisory.generated_at:%d %b %Y, %H:%M}"
    return html_block(f"""
    <div class="card advisory-card">
      {pill(ALERT_LABEL[advisory.alert_level], tone)}
      <h2>{escape(advisory.headline)}</h2>
      <div class="tiny">{meta}</div>
      {paragraphs}
      <div class="note">{escape(advisory.disclaimer)}</div>
    </div>""")


def conditions_panel(advisory: Advisory) -> str:
    if advisory.conditions:
        rows = []
        for c in advisory.conditions:
            badge = pill("Favourable", "green") if c.kind == "favourable" else pill(c.priority, PRIORITY_TONE[c.priority])
            rows.append(f'<li>{badge}&nbsp; <b>{escape(c.label)}</b><div class="ev">{escape(c.evidence)}</div></li>')
        body = f'<ul class="list">{"".join(rows)}</ul>'
    else:
        body = '<p class="muted small">No specific conditions identified by the rules.</p>'
    return html_block(f'<div class="card"><h3>Identified conditions</h3>{body}</div>')


def concerns_panel(advisory: Advisory) -> str:
    items = "".join(f"<li>{escape(c)}</li>" for c in advisory.concerns)
    body = f'<ul class="list">{items}</ul>' if items else '<p class="muted small">No agricultural concerns identified.</p>'
    fav = ""
    if advisory.favourable:
        fav = ('<div class="prio-h c-green">Favourable</div><ul class="list">'
               + "".join(f"<li>{escape(f)}</li>" for f in advisory.favourable) + "</ul>")
    return html_block(f'<div class="card"><h3>Potential concerns</h3>{body}{fav}</div>')


def actions_panel(advisory: Advisory) -> str:
    if not advisory.actions:
        return html_block('<div class="card"><h3>Recommended actions</h3>'
                          '<p class="muted small">No specific actions required.</p></div>')
    blocks = []
    for priority, items in advisory.actions.items():
        lis = "".join(f"<li>{escape(i)}</li>" for i in items)
        blocks.append(f'<div class="prio-h c-{PRIORITY_TONE[priority]}">{priority} priority</div>'
                      f'<ul class="list">{lis}</ul>')
    return html_block(f'<div class="card"><h3>Recommended actions</h3>{"".join(blocks)}</div>')


# ------------------------------------------------------------------- crops
def crop_card(a: CropAssessment, details: list[str], paragraph: str) -> str:
    tone = CATEGORY_TONE_CROP[a.category]
    timing_tone = DECISION_TONE[a.decision.status]
    rows = []
    for line in details:
        if ": " in line:
            k, v = line.split(": ", 1)
            if k == "Suitability":
                continue
            rows.append(f'<div class="kk">{escape(k)}</div><div class="vv">{escape(v)}</div>')
    selected = pill("Your crop", "blue") + " " if a.selected else ""
    return html_block(f"""
    <div class="card crop">
      <div class="top"><div><div class="name">{escape(a.crop.name)}</div>
        <div class="local">{escape(a.crop.local_name)} · {escape(a.crop.group.title())}</div></div>
        <div>{selected}{pill(CATEGORY_LABELS[a.category], tone)}</div></div>
      <div class="why">{escape(paragraph)}</div>
      <div style="margin-top:.5rem">{pill(DECISION_LABELS[a.decision.status], timing_tone)}</div>
      <div class="kv">{"".join(rows)}</div>
    </div>""")


# ------------------------------------------------------- nutrients & products
NUTRIENT_TONE = {"primary": "green", "secondary": "blue", "micronutrient": "amber"}


def nutrient_card(info: NutrientInfo, crop_note: str = "") -> str:
    tone = NUTRIENT_TONE[info.category]
    note = f"<dt>For this crop</dt><dd>{escape(crop_note)}</dd>" if crop_note else ""
    return html_block(f"""
    <div class="card nutrient">
      <div class="head"><div class="sym t-{tone}">{escape(info.symbol)}</div>
        <div><h3 style="margin:0">{escape(info.name)}</h3><div class="tiny">{escape(info.category.title())} nutrient</div></div></div>
      <dl>
        <dt>Role in the plant</dt><dd>{escape(info.role[:1].upper() + info.role[1:])}.</dd>
        <dt>Why the crop needs it</dt><dd>{escape(info.why_needed[:1].upper() + info.why_needed[1:])}.</dd>
        <dt>When to apply</dt><dd>{escape(info.timing[:1].upper() + info.timing[1:])}.</dd>
        <dt>How to apply</dt><dd>{escape(info.methods[:1].upper() + info.methods[1:])}.</dd>
        <dt>Precautions</dt><dd>{escape(info.precautions[:1].upper() + info.precautions[1:])}.</dd>
        <dt>Deficiency signs</dt><dd>{escape(info.deficiency_signs[:1].upper() + info.deficiency_signs[1:])}.</dd>
        {note}
      </dl>
    </div>""")


def product_card(rec: ProductRecommendation, crop_name: str, urls: dict[str, str]) -> str:
    covers = ", ".join(rec.covers)
    if rec.brands:
        brand_rows = "".join(
            f'<div class="brand"><div><b>{escape(b.brand)}</b> · {escape(b.product)}'
            f'<div class="tiny">{escape(b.composition)}{(" · " + escape(b.notes)) if b.notes else ""}</div></div>'
            f'<a href="{escape(urls.get(b.reference, "#"))}" target="_blank" rel="noopener">Official page ↗</a></div>'
            for b in rec.brands)
        brand_html = f'<div class="prio-h c-blue">Verified products (alphabetical, not ranked)</div>{brand_rows}'
    else:
        brand_html = ('<div class="note">No branded product of this grade was verified for this tool. Use any '
                      'product meeting the Fertiliser (Control) Order specification from a licensed dealer.</div>')
    alt = f'<p class="small muted">{escape(rec.alternative_note)}</p>' if rec.alternative_note else ""
    return html_block(f"""
    <div class="card product">
      <div class="top" style="display:flex;justify-content:space-between;gap:.6rem;align-items:flex-start">
        <div><div class="tiny">Nutrient recommendation → fertiliser grade</div>
        <div class="grade">{escape(rec.type.name)}</div><div class="comp">{escape(rec.type.composition)}</div></div>
        {pill("Supplies " + covers, "green")}</div>
      <p class="small">{escape(rec.reason)}</p>
      <p class="small muted">When: {escape(rec.type.timing)}</p>
      {alt}{brand_html}
    </div>""")


# --------------------------------------------------------------- report doc
def report_document(report) -> str:
    parts = [f'<div class="doc"><div class="tiny">Detailed agricultural advisory · '
             f'{report.generated_at:%d %B %Y, %H:%M} · {escape(report.advisory.source.label)}</div>',
             f"<h2>{escape(report.title)}</h2>",
             f'<div style="margin:.6rem 0 0 0">{pill(report.headline, DECISION_TONE[report.decision.status])} '
             f'{pill("Confidence: " + report.decision.confidence, "grey")}</div>']
    for s in report.sections:
        parts.append(f'<h3><span class="n">{s.number}</span>{escape(s.title)}</h3>')
        parts += [f"<p>{escape(p)}</p>" for p in s.paragraphs]
        for b in s.blocks:
            parts.append(f"<h4>{escape(b.title)}</h4>")
            parts += [f"<p>{escape(p)}</p>" for p in b.paragraphs]
            if b.bullets:
                parts.append("<ul>" + "".join(f"<li>{escape(x)}</li>" for x in b.bullets) + "</ul>")
        if s.bullets:
            parts.append("<ul>" + "".join(f"<li>{escape(x)}</li>" for x in s.bullets) + "</ul>")
    parts.append('<hr class="rule"/><h3>References</h3>' + references_list(report.references))
    parts.append(f'<div class="note">{escape(report.advisory.disclaimer)}</div></div>')
    return html_block("".join(parts))


def references_list(refs: list[Reference]) -> str:
    items = "".join(
        f'<li>{escape(r.publisher)}. <i>{escape(r.title)}</i>. '
        f'<a href="{escape(r.url)}" target="_blank" rel="noopener">{escape(r.url)}</a></li>' for r in refs)
    return f'<ul class="refs">{items}</ul>'


# ------------------------------------------------------------------- misc
def empty_state() -> str:
    return html_block("""
    <div class="empty"><div class="glyph">🌱</div>
      <h3>Start with your farm</h3>
      <p>Enter your village or district and state in the sidebar, then choose <b>Get weather &amp; analyse</b>.
         You can also type weather values below or load a sample scenario.</p>
      <div class="steps">
        <div><b>1 · Location</b>Village, district and state make the advice regional.</div>
        <div><b>2 · Farm details</b>Crop, soil, irrigation and season refine the decision.</div>
        <div><b>3 · Weather</b>Open-Meteo provides current conditions and a 7-day forecast.</div>
        <div><b>4 · Advisory</b>Rule-based NLG writes a complete, explainable report.</div>
      </div></div>""")


def compare_card(index: int, report) -> str:
    adv = report.advisory
    values = " · ".join(f"{format_number(getattr(adv.weather, p))} {INPUT_BOUNDS[p].unit}" for p in PARAMETERS)
    return html_block(f"""
    <div class="card compare-card">
      <div class="tiny">#{index} · {escape(adv.source.label)} · {adv.generated_at:%H:%M:%S}</div>
      <div style="margin-top:.45rem">{pill(report.headline, DECISION_TONE[report.decision.status])}</div>
      <h5>{escape(adv.headline)}</h5>
      <div class="tiny">{escape(values)}</div>
      <p class="small">{escape(report.summary_text)}</p>
    </div>""")


def implication_list(items: list[tuple[str, str, str]]) -> str:
    """items: (text, tag, tone) triples."""
    if not items:
        return '<div class="card"><p class="muted small">No specific implications for planting or crop care.</p></div>'
    rows = "".join(f"<li>{pill(tag, tone)}&nbsp; {escape(text)}</li>" for text, tag, tone in items)
    return f'<div class="card"><h3>What the forecast means for your farm</h3><ul class="list">{rows}</ul></div>'
