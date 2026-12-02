"""
app.py - Streamlit front end of the Agricultural Decision Support System
(Automated Weather Advisory Text Generator).

Run with:  streamlit run app.py

Presentation only. NLP and decision logic live in weather_rules.py,
nlp_engine.py, forecast_analysis.py, crop_engine.py, planting_engine.py,
report_nlg.py and decision_support.py.
"""

from __future__ import annotations

import math

import pandas as pd
import streamlit as st

import agri_templates as AT
import charts
import ui_components as ui
from agri_context import (
    INDIAN_STATES,
    IRRIGATION,
    SEASONS,
    SOIL_TYPES,
    STATE_OPTIONS,
    FarmContextError,
    validate_farm_context,
)
from config import DEFAULT_THRESHOLDS, INPUT_BOUNDS, PARAMETERS
from crop_engine import AVOID, HIGH, MODERATE
from crop_knowledge import CROP_KEYS, CROPS, CROPS_BY_KEY
from decision_support import DecisionReport, build_report
from fertilizer_products import BRANDED_PRODUCTS
from nlp_engine import DataSource
from nutrient_knowledge import NUTRIENTS
from pdf_export import build_pdf, pdf_filename
from references import REFERENCES
from report_export import build_full_text_report, full_report_filename
from report_nlg import crop_details
from sample_data import SCENARIOS, SCENARIOS_BY_KEY
from weather_api import (
    TEMPERATURE_BASES,
    ForecastBundle,
    Location,
    WeatherAPIError,
    bundle_to_outlook,
    current_to_weather_values,
    daily_to_weather_values,
    fetch_forecast,
    search_locations,
)
from weather_rules import RULES, WeatherInputError, validate_weather_input

st.set_page_config(page_title="Agricultural Decision Support", page_icon="🌾", layout="wide",
                   initial_sidebar_state="auto")  # expanded on desktop, collapsed on phones

INPUT_KEYS = {p: f"in_{p}" for p in PARAMETERS}
HISTORY_LIMIT = 25
PAGES = ["Overview", "Report", "Crops", "Nutrition", "Forecast", "NLG Engine", "History", "About"]
REF_URLS = {k: r.url for k, r in REFERENCES.items()}
RECOMMEND = "recommend"


# ==========================================================================
# Session state
# ==========================================================================
def init_state() -> None:
    defaults = {
        "source": DataSource.manual(), "loaded_values": None, "report": None, "advisory": None, "history": [],
        "variation": 0, "auto_generate": False, "input_errors": {}, "farm_errors": {}, "locations": [],
        "forecast": None, "api_error": None, "flash": None,
        "farm_location": "", "farm_state": None, "farm_crop_choice": RECOMMEND, "farm_soil": "unknown",
        "farm_irrigation": "rainfed", "farm_season": "auto",
    }
    for key, value in defaults.items():
        st.session_state.setdefault(key, value)
    for p, key in INPUT_KEYS.items():
        st.session_state.setdefault(key, INPUT_BOUNDS[p].default)
        # Re-assigning keeps the value when the form is not rendered (other views);
        # Streamlit otherwise discards state of widgets that are not on the page.
        st.session_state[key] = st.session_state[key]
    for key in ("compare_select", "nutrition_crop", "only_fired"):
        if key in st.session_state:
            st.session_state[key] = st.session_state[key]


def appearance() -> str:
    try:
        return "dark" if st.context.theme.type == "dark" else "light"
    except Exception:  # theme information is unavailable in some contexts (e.g. tests)
        return "light"


def set_inputs(values: dict[str, float], source: DataSource) -> None:
    rounded = {p: round(float(values[p]), 1) for p in PARAMETERS}
    for p, key in INPUT_KEYS.items():
        st.session_state[key] = rounded[p]
    st.session_state.source = source
    st.session_state.loaded_values = rounded
    st.session_state.auto_generate = True


def current_inputs() -> dict:
    return {p: st.session_state.get(key) for p, key in INPUT_KEYS.items()}


def resolve_source(values: dict[str, float]) -> DataSource:
    loaded = st.session_state.loaded_values
    if loaded and all(math.isclose(values[p], loaded[p], abs_tol=0.05) for p in PARAMETERS):
        return st.session_state.source
    return DataSource.manual()


def farm_raw() -> dict:
    return {"location": st.session_state.farm_location, "state": st.session_state.farm_state,
            "crop": None if st.session_state.farm_crop_choice == RECOMMEND else st.session_state.farm_crop_choice,
            "soil": st.session_state.farm_soil,
            "irrigation": st.session_state.farm_irrigation, "season": st.session_state.farm_season}


# ==========================================================================
# Open-Meteo (cached)
# ==========================================================================
@st.cache_data(ttl=3600, show_spinner=False)
def cached_search(name: str) -> list[Location]:
    return search_locations(name, count=10)


@st.cache_data(ttl=900, show_spinner=False)
def cached_forecast(location: Location) -> ForecastBundle:
    return fetch_forecast(location, days=7)


def pick_location(locations: list[Location], state: str | None) -> int:
    """Prefer a match in the selected Indian state, then any Indian match."""
    if state in INDIAN_STATES:
        for i, loc in enumerate(locations):
            if loc.country == "India" and loc.admin1.lower() == state.lower():
                return i
    for i, loc in enumerate(locations):
        if loc.country == "India":
            return i
    return 0


# ==========================================================================
# Callbacks
# ==========================================================================
def _load_forecast(location: Location) -> bool:
    try:
        st.session_state.forecast = cached_forecast(location)
    except WeatherAPIError as exc:
        st.session_state.forecast = None
        st.session_state.api_error = str(exc)
        return False
    st.session_state.forecast_day = "current" if st.session_state.forecast.current else 0
    return True


def on_get_weather() -> None:
    st.session_state.api_error = None
    query = (st.session_state.farm_location or "").strip()
    if not query:
        st.session_state.api_error = "Enter your village, town or district to fetch weather data."
        return
    try:
        validate_farm_context(farm_raw(), CROP_KEYS)
        locations = cached_search(query)
    except FarmContextError as exc:
        st.session_state.api_error = " ".join(exc.errors.values())
        return
    except WeatherAPIError as exc:
        st.session_state.locations = []
        st.session_state.api_error = str(exc)
        return
    st.session_state.locations = locations
    st.session_state.location_index = pick_location(locations, st.session_state.farm_state)
    if _load_forecast(locations[st.session_state.location_index]):
        on_use_forecast()


def on_change_location() -> None:
    st.session_state.api_error = None
    locations = st.session_state.locations
    index = st.session_state.get("location_index", 0)
    if locations and index < len(locations) and _load_forecast(locations[index]):
        on_use_forecast()


def on_use_forecast() -> None:
    st.session_state.api_error = None
    bundle: ForecastBundle | None = st.session_state.forecast
    if bundle is None:
        st.session_state.api_error = "Fetch weather data first."
        return
    place = bundle.location.display_name
    choice = st.session_state.get("forecast_day", "current")
    try:
        if choice == "current":
            values = current_to_weather_values(bundle)
            source = DataSource.open_meteo_current(place, f"{bundle.current.time:%d %B %Y, %H:%M} (local time)")
        else:
            day = bundle.daily[int(choice)]
            basis = st.session_state.get("temp_basis", "max")
            values = daily_to_weather_values(day, basis)
            source = DataSource.open_meteo_forecast(place, f"{day.day:%A %d %B %Y}", TEMPERATURE_BASES[basis])
    except WeatherAPIError as exc:
        st.session_state.api_error = str(exc)
        return
    missing = [INPUT_BOUNDS[p].label for p in PARAMETERS if values.get(p) is None]
    if missing:
        st.session_state.api_error = ("Open-Meteo did not provide: " + ", ".join(missing)
                                      + ". Please enter these values manually.")
        return
    set_inputs(values, source)


def on_load_scenario() -> None:
    scenario = SCENARIOS_BY_KEY[st.session_state.scenario_select]
    set_inputs(scenario.as_input(), DataSource.sample(scenario.name))


def on_rephrase() -> None:
    report: DecisionReport | None = st.session_state.report
    if report is None:
        return
    st.session_state.variation += 1
    new = build_report(report.advisory.weather, report.advisory.source, report.context, report.outlook,
                       variation=st.session_state.variation)
    history = st.session_state.history
    if history and history[-1] is report:
        history[-1] = new
    st.session_state.report = new
    st.session_state.advisory = new.advisory


def on_clear_history() -> None:
    st.session_state.history = []
    st.session_state.flash = "Advisory history cleared."


# ==========================================================================
# Generation
# ==========================================================================
def run_generation(values: dict) -> None:
    errors: dict[str, str] = {}
    try:
        weather = validate_weather_input(values)
    except WeatherInputError as exc:
        errors.update(exc.errors)
    try:
        context = validate_farm_context(farm_raw(), CROP_KEYS)
    except FarmContextError as exc:
        st.session_state.farm_errors = exc.errors
        errors.update({f"farm_{k}": v for k, v in exc.errors.items()})
    st.session_state.input_errors = errors
    if errors:
        return
    st.session_state.farm_errors = {}
    st.session_state.variation = 0
    source = resolve_source(weather.as_dict())
    bundle = st.session_state.forecast
    # A real forecast is attached unless the weather values are a fictional sample.
    outlook = bundle_to_outlook(bundle) if bundle is not None and source.kind != "sample" else None
    report = build_report(weather, source, context, outlook)
    st.session_state.report = report
    st.session_state.advisory = report.advisory
    st.session_state.history.append(report)
    del st.session_state.history[:-HISTORY_LIMIT]


# ==========================================================================
# Sidebar: farm profile and data sources
# ==========================================================================
def render_sidebar() -> None:
    with st.sidebar:
        st.markdown('<div class="sb-title">Farm profile</div><div class="sb-sub">Location and farm details make '
                    'the advice regional and crop-specific.</div>', unsafe_allow_html=True)
        st.text_input("Village, town or district", key="farm_location", placeholder="e.g. Nashik")
        st.selectbox("State", options=list(STATE_OPTIONS), key="farm_state", placeholder="Select your state")
        st.selectbox("Crop of interest", options=[RECOMMEND, *CROP_KEYS], key="farm_crop_choice",
                     format_func=lambda k: "Recommend suitable crops" if k == RECOMMEND
                     else f"{CROPS_BY_KEY[k].name} ({CROPS_BY_KEY[k].local_name})")
        st.selectbox("Soil type", options=list(SOIL_TYPES), key="farm_soil", format_func=SOIL_TYPES.get)
        st.selectbox("Irrigation", options=list(IRRIGATION), key="farm_irrigation", format_func=IRRIGATION.get)
        st.selectbox("Season", options=list(SEASONS), key="farm_season", format_func=SEASONS.get)
        st.button("Get weather & analyse", on_click=on_get_weather, type="primary", width="stretch",
                  icon=":material/travel_explore:")

        locations: list[Location] = st.session_state.locations
        bundle: ForecastBundle | None = st.session_state.forecast
        if locations:
            st.markdown('<div class="sb-group">Weather source · Open-Meteo</div>', unsafe_allow_html=True)
            st.selectbox("Matched location", options=list(range(len(locations))), key="location_index",
                         format_func=lambda i: locations[i].display_name)
            st.button("Use this location", on_click=on_change_location, width="stretch",
                      icon=":material/my_location:")
        if bundle is not None:
            options = (["current"] if bundle.current else []) + list(range(len(bundle.daily)))
            st.selectbox("Weather to analyse", options=options, key="forecast_day",
                         format_func=lambda o: "Current conditions" if o == "current"
                         else f"Forecast · {bundle.daily[o].day:%a %d %b}")
            if st.session_state.get("forecast_day") != "current":
                st.radio("Temperature basis", options=list(TEMPERATURE_BASES), horizontal=True, key="temp_basis",
                         format_func=lambda b: f"Daily {TEMPERATURE_BASES[b]}")
            st.button("Use this data & generate", on_click=on_use_forecast, width="stretch",
                      icon=":material/auto_awesome:")
            st.caption(f"Model data for {bundle.location.display_name} "
                       f"({bundle.location.latitude:.2f}, {bundle.location.longitude:.2f}).")
        if st.session_state.api_error:
            st.error(st.session_state.api_error, icon=":material/error:")

        st.markdown('<div class="sb-group">Sample scenarios</div>', unsafe_allow_html=True)
        st.selectbox("Scenario", options=[s.key for s in SCENARIOS], key="scenario_select",
                     format_func=lambda k: f"{SCENARIOS_BY_KEY[k].icon}  {SCENARIOS_BY_KEY[k].name}",
                     label_visibility="collapsed")
        st.caption(SCENARIOS_BY_KEY[st.session_state.scenario_select].description + " Illustrative values only.")
        st.button("Load scenario & generate", on_click=on_load_scenario, width="stretch",
                  icon=":material/science:")
        st.divider()
        st.caption("General educational guidance, not professional agronomic advice. Confirm decisions with your "
                   "Krishi Vigyan Kendra (KVK), state agricultural university or agriculture officer.")


# ==========================================================================
# Weather input form
# ==========================================================================
def render_input_form() -> bool:
    with st.form("weather_form", border=False):
        cols = st.columns(4)
        for col, p in zip(cols, PARAMETERS):
            bound = INPUT_BOUNDS[p]
            col.number_input(f"{bound.label} ({bound.unit})", key=INPUT_KEYS[p], value=None, step=0.5, format="%.1f",
                             placeholder=f"Enter {bound.label.lower()}",
                             help=f"{bound.help} Valid range: {bound.minimum:g} to {bound.maximum:g} {bound.unit}.")
        left, right = st.columns([3, 1], vertical_alignment="center")
        source = st.session_state.source
        left.caption(f"Source: **{source.label}**. Editing any value switches the source to manual input. "
                     "The farm profile in the sidebar is always applied.")
        submitted = right.form_submit_button("Generate Advisory", type="primary", width="stretch",
                                             icon=":material/auto_awesome:")
    errors = st.session_state.input_errors
    if errors:
        st.error("**Please correct the following inputs:**\n\n" + "\n".join(f"- {m}" for m in errors.values()),
                 icon=":material/error:")
    return submitted


def export_buttons(report: DecisionReport, key: str) -> None:
    c1, c2, c3 = st.columns(3)
    c1.download_button("Download PDF", data=build_pdf(report), file_name=pdf_filename(report),
                       mime="application/pdf", width="stretch", icon=":material/picture_as_pdf:",
                       key=f"pdf_{key}", type="primary")
    c2.download_button("Download text", data=build_full_text_report(report), file_name=full_report_filename(report),
                       mime="text/plain", width="stretch", icon=":material/description:", key=f"txt_{key}")
    c3.button("Rephrase (new template variation)", on_click=on_rephrase, width="stretch",
              icon=":material/autorenew:", key=f"rephrase_{key}",
              help="Same decisions, different template choices: demonstrates template-based variation.")


# ==========================================================================
# Pages
# ==========================================================================
def page_overview(report: DecisionReport | None) -> None:
    if report is None:
        st.markdown(ui.empty_state(), unsafe_allow_html=True)
        st.markdown(ui.section("Weather data", "Type values, or fetch them for your location from the sidebar."),
                    unsafe_allow_html=True)
        return
    st.markdown(ui.decision_hero(report), unsafe_allow_html=True)
    export_buttons(report, "overview")

    adv = report.advisory
    st.markdown(ui.section("Current conditions", adv.source.description[:1].upper() + adv.source.description[1:] + "."),
                unsafe_allow_html=True)
    st.markdown(ui.weather_tiles(adv), unsafe_allow_html=True)
    s = report.summary
    if s is not None:
        st.markdown(ui.grid([
            ui.info_tile("Rain · previous 24 h", charts_value(s.rain_previous_24h), "mm", "Model estimate", icon="⏪"),
            ui.info_tile("Rain · next 24 h", charts_value(s.rain_next_24h), "mm", "Forecast", icon="⏩"),
            ui.info_tile("Rain · next 7 days", charts_value(s.total_rain), "mm", f"{s.rainy_days} rainy days", icon="📅"),
            ui.info_tile("Soil moisture 3–9 cm", "–" if s.soil_moisture is None else f"{s.soil_moisture:.2f}", "m³/m³",
                         "Model estimate", icon="🌱"),
        ]), unsafe_allow_html=True)

    st.markdown(ui.section("Weather advisory", "Generated by the rule-based weather NLG engine."), unsafe_allow_html=True)
    st.markdown(ui.advisory_card(adv), unsafe_allow_html=True)
    left, right = st.columns([1, 1.2])
    left.markdown(ui.conditions_panel(adv), unsafe_allow_html=True)
    left.markdown(ui.concerns_panel(adv), unsafe_allow_html=True)
    right.markdown(ui.actions_panel(adv), unsafe_allow_html=True)

    if report.crops.available:
        top = [a for a in report.crops.assessments if a.category in (HIGH, MODERATE)][:4]
        if top:
            st.markdown(ui.section("Crops worth considering", "Open the Crops view for full details."),
                        unsafe_allow_html=True)
            st.markdown(ui.grid([ui.info_tile(a.crop.local_name, a.crop.name, "",
                                              f"{a.decision.label} · {'Highly' if a.category == HIGH else 'Moderately'} suitable",
                                              icon="🌾") for a in top]), unsafe_allow_html=True)
    st.markdown(ui.section("Weather data", "Adjust values and regenerate."), unsafe_allow_html=True)


def charts_value(v: float | None) -> str:
    return "–" if v is None else (str(int(v)) if float(v).is_integer() else f"{v:.1f}")


def page_report(report: DecisionReport | None) -> None:
    if report is None:
        st.info("Generate an advisory to see the detailed report.", icon=":material/info:")
        return
    export_buttons(report, "report")
    st.markdown(ui.report_document(report), unsafe_allow_html=True)


def _crop_paragraphs(report: DecisionReport) -> dict[str, str]:
    out = {}
    for key in ("crops", "avoid"):
        for block in report.section(key).blocks:
            for c in CROPS:
                if block.title.startswith(f"{c.name} (") and block.paragraphs:
                    out[c.key] = block.paragraphs[0]
    return out


def page_crops(report: DecisionReport | None) -> None:
    if report is None:
        st.info("Generate an advisory to see crop recommendations.", icon=":material/info:")
        return
    recs = report.crops
    if not recs.available:
        msg = AT.NO_CROP_LOCATION[0] if recs.reason == "location_missing" else AT.NO_CROP_OUTSIDE_INDIA[0]
        st.warning(msg, icon=":material/location_on:")
        return
    paragraphs = _crop_paragraphs(report)
    st.caption(f"Screened {len(recs.assessments)} crops for {report.context.place_label} in the "
               f"{report.context.season_name} season. Temperature ranges are indicative screening values; varieties "
               "and sowing windows are state-specific.")
    groups = [(HIGH, "Highly suitable", "Fit the season, region and expected temperatures."),
              (MODERATE, "Moderately suitable", "Possible, with limitations explained on each card."),
              (AVOID, "Avoid for now", "Out of season, unsuitable temperatures or frost risk.")]
    for category, title, sub in groups:
        items = recs.in_category(category)
        st.markdown(ui.section(f"{title} · {len(items)}", sub), unsafe_allow_html=True)
        if not items:
            st.caption("None in this group.")
            continue
        cards = []
        for a in items:
            para = paragraphs.get(a.crop.key) or ""
            cards.append(ui.crop_card(a, crop_details(a), para))
        st.markdown(ui.grid(cards, wide=True), unsafe_allow_html=True)


def page_nutrition(report: DecisionReport | None) -> None:
    if report is None:
        st.info("Generate an advisory to see nutrient and fertiliser guidance.", icon=":material/info:")
        return
    if not report.nutrient_crops:
        st.warning("Select a crop of interest, or choose your state so suitable crops can be identified.",
                   icon=":material/eco:")
        return
    nut = report.section("nutrients")
    st.info(nut.paragraphs[0], icon=":material/science:")
    st.markdown(ui.section("Nutrient recommendations vs. branded products",
                           "Nutrient cards explain what the crop needs. Product cards show fertiliser grades that "
                           "supply those nutrients, with manufacturer-verified examples only."), unsafe_allow_html=True)
    names = [c.name for c in report.nutrient_crops]
    chosen = st.segmented_control("Crop", options=names, default=names[0], key="nutrition_crop")
    crop = next(c for c in report.nutrient_crops if c.name == (chosen or names[0]))
    block = next((b for b in nut.blocks if b.title == crop.name), None)
    if block:
        st.markdown(f'<div class="card"><h3>{crop.name}</h3><p>{block.paragraphs[0]}</p></div>',
                    unsafe_allow_html=True)
    st.markdown(ui.section("Nutrients", "No application rates are given: rates require a soil test."),
                unsafe_allow_html=True)
    st.markdown(ui.grid([ui.nutrient_card(NUTRIENTS[n], crop.nutrient_notes.get(n, "")) for n in crop.nutrient_focus],
                        wide=True), unsafe_allow_html=True)
    st.markdown(ui.section("Suggested fertiliser products",
                           "Brands are listed alphabetically and are not ranked. Prices and availability are not "
                           "stated; check with a licensed dealer."), unsafe_allow_html=True)
    recs = report.products.get(crop.key, [])
    st.markdown(ui.grid([ui.product_card(r, crop.name, REF_URLS) for r in recs], wide=True), unsafe_allow_html=True)
    st.caption(nut.paragraphs[-1])


def page_forecast(report: DecisionReport | None) -> None:
    dark = appearance() == "dark"
    if report is None:
        st.info("Generate an advisory to see the weather analysis.", icon=":material/info:")
        return
    adv = report.advisory
    st.markdown(ui.section("Today at a glance", "Gauge bands show the configured (illustrative) classification "
                                                 "thresholds."), unsafe_allow_html=True)
    cols = st.columns(4)
    for col, p in zip(cols, PARAMETERS):
        col.plotly_chart(charts.gauge(p, getattr(adv.weather, p), getattr(adv.classification, p), dark=dark),
                         width="stretch", config={"displayModeBar": False}, key=f"gauge_{p}")
    st.plotly_chart(charts.classification_position_chart(adv, dark=dark), width="stretch",
                    config={"displayModeBar": False}, key="position_chart")

    o, s = report.outlook, report.summary
    st.markdown(ui.section("Seven-day outlook"), unsafe_allow_html=True)
    if o is None or s is None:
        st.info("No 7-day forecast is attached to this advisory. Use “Get weather & analyse” in the sidebar. "
                "Sample scenarios never use real forecasts.", icon=":material/cloud_off:")
        return
    st.markdown(ui.grid([
        ui.info_tile("Previous 24 h rain", charts_value(s.rain_previous_24h), "mm", "Model estimate, not a gauge reading"),
        ui.info_tile("Next 24 h rain", charts_value(s.rain_next_24h), "mm", "Forecast"),
        ui.info_tile("7-day rain", charts_value(s.total_rain), "mm", f"{s.rainy_days} rainy days (≥ 2.5 mm)"),
        ui.info_tile("Max / min temp", f"{charts_value(s.temp_max)} / {charts_value(s.temp_min)}", "°C",
                     f"Trend: {s.temperature_trend}"),
        ui.info_tile("Soil temperature 6 cm", charts_value(s.soil_temperature), "°C", "Model estimate"),
    ]), unsafe_allow_html=True)
    c1, c2 = st.columns(2)
    c1.plotly_chart(charts.temperature_chart(o, dark), width="stretch", config={"displayModeBar": False},
                    key="temp_chart")
    c2.plotly_chart(charts.rainfall_chart(o, dark), width="stretch", config={"displayModeBar": False},
                    key="rain_chart")
    st.plotly_chart(charts.humidity_wind_chart(o, dark), width="stretch", config={"displayModeBar": False},
                    key="hw_chart")
    tags = {"risk": "Risk", "favourable": "Favourable", "info": "Trend"}
    texts = {t.source: t.text for t in report.trace if t.section == "Outlook"}
    items = []
    for imp in s.implications:
        tone = "green" if imp.kind == "favourable" else "grey" if imp.kind == "info" else ui.PRIORITY_TONE[imp.priority]
        if imp.key in texts:
            items.append((texts[imp.key], tags[imp.kind], tone))
    st.markdown(ui.implication_list(items), unsafe_allow_html=True)
    st.caption(report.section("outlook").paragraphs[-1])
    st.dataframe(charts.outlook_dataframe(o), hide_index=True, width="stretch")


def page_engine(report: DecisionReport | None) -> None:
    st.markdown(
        "The application turns numbers into text through explicit, inspectable stages: **structured weather data → "
        "weather classification → agricultural rule engine → crop and nutrient decision logic → NLG template "
        "selection → natural-language advisory**.")
    if report is None:
        st.info("Generate an advisory to inspect the pipeline.", icon=":material/info:")
        return
    adv = report.advisory
    st.subheader("1 · Structured input")
    st.json({"weather": adv.weather.as_dict(), "source": adv.source.label,
             "farm": {"location": report.context.location, "state": report.context.state,
                      "crop": report.context.crop, "soil": report.context.soil,
                      "irrigation": report.context.irrigation, "season": report.context.season_name},
             "forecast_days": report.summary.horizon if report.summary else 0})

    st.subheader("2 · Weather classification")
    st.dataframe(pd.DataFrame([{
        "Parameter": INPUT_BOUNDS[p].label, "Value": f"{getattr(adv.weather, p):g} {INPUT_BOUNDS[p].unit}",
        "Category": getattr(adv.classification, p),
        "Thresholds (illustrative)": " | ".join(f"{c}: {r}" for c, r in DEFAULT_THRESHOLDS.bands_for(p).describe()),
    } for p in PARAMETERS]), hide_index=True, width="stretch")

    st.subheader("3 · Agricultural rule engine")
    rule_df = pd.DataFrame([{
        "Status": {"Fired": "✅ Fired", "Not triggered": "— Not triggered"}.get(e.status, f"⛔ {e.status}"),
        "Rule": e.rule.rule_id, "Priority": e.rule.priority, "IF (logic)": e.rule.logic, "Evidence": e.evidence,
        "THEN (actions)": ", ".join(e.rule.actions),
    } for e in adv.engine_result.evaluations])
    if st.toggle("Show only fired or suppressed rules", value=True, key="only_fired"):
        rule_df = rule_df[~rule_df["Status"].str.contains("Not triggered")]
    st.dataframe(rule_df, hide_index=True, width="stretch")
    t = adv.trace
    c1, c2, c3 = st.columns(3)
    c1.markdown("**Duplicate actions merged**\n\n" + ("\n".join(f"- {m}" for m in t.merged_duplicates) or "_None_"))
    c2.markdown("**Contradictions resolved**\n\n" + ("\n".join(f"- {m}" for m in t.resolved_conflicts) or "_None_"))
    c3.markdown("**Redundant content removed**\n\n" + (
        "\n".join(f"- {m}" for m in t.removed_subsumed + t.removed_duplicate_text) or "_None_"))

    st.subheader("4 · Crop and planting decision logic")
    d = report.decision
    st.markdown(f"Decision for **{d.crop.name if d.crop else 'no crop'}**: **{d.label}** "
                f"(confidence {d.confidence}). Any *blocks* factor → wait; any *caution* → precautions.")
    if d.factors:
        st.dataframe(pd.DataFrame([{"Factor": f.key, "Effect": f.effect,
                                    "Facts": ", ".join(f"{k}={v}" for k, v in f.facts.items())}
                                   for f in d.factors]), hide_index=True, width="stretch")
    if report.crops.available:
        st.dataframe(pd.DataFrame([{
            "Crop": a.crop.name, "Category": a.category, "Score": a.score, "Planting": a.decision.label,
            "Positive": ", ".join(r.key for r in a.positives), "Negative": ", ".join(r.key for r in a.negatives),
        } for a in report.crops.assessments]), hide_index=True, width="stretch")

    st.subheader("5 · NLG template selection and realisation")
    st.caption("Every sentence records the template it came from. Slots such as {temp} or {crop_l} are filled by "
               "lexicalisation; reasons and actions are aggregated into lists; connectives link sentences.")
    rows = [{"Stage": "Weather advisory", "Section": e.section, "Template ID": e.template_id, "Template": e.template,
             "Realised sentence": e.text} for e in adv.trace.sentences]
    rows += [{"Stage": "Detailed report", "Section": e.section, "Template ID": e.template_id, "Template": e.template,
              "Realised sentence": e.text} for e in report.trace]
    st.dataframe(pd.DataFrame(rows), hide_index=True, width="stretch", height=420)
    st.caption(f"Template-selection seed {report.seed} (derived from the input values, so output is reproducible).")


def history_label(i: int, r: DecisionReport) -> str:
    return f"#{i} · {r.generated_at:%H:%M:%S} · {r.advisory.source.label}"


def page_history() -> None:
    history: list[DecisionReport] = st.session_state.history
    if st.session_state.flash:
        st.success(st.session_state.flash, icon=":material/check_circle:")
        st.session_state.flash = None
    if not history:
        st.info("No advisories yet. Every advisory generated in this session is stored here.",
                icon=":material/history:")
        return
    top_left, top_right = st.columns([4, 1], vertical_alignment="center")
    top_left.markdown(f"**{len(history)}** advisories in this session (latest {HISTORY_LIMIT} kept).")
    top_right.button("Clear history", on_click=on_clear_history, width="stretch", icon=":material/delete:")
    st.dataframe(pd.DataFrame([{
        "#": i, "Time": f"{r.generated_at:%H:%M:%S}", "Source": r.advisory.source.label,
        "Place": r.context.place_label, "Temp (°C)": r.advisory.weather.temperature,
        "Rain (mm)": r.advisory.weather.rainfall, "Humidity (%)": r.advisory.weather.humidity,
        "Wind (km/h)": r.advisory.weather.wind_speed, "Decision": r.headline, "Weather alert": r.advisory.alert_level,
    } for i, r in enumerate(history, 1)]), hide_index=True, width="stretch")

    st.markdown(ui.section("Compare scenarios"), unsafe_allow_html=True)
    options = list(range(1, len(history) + 1))
    if st.session_state.get("compare_history_len") != len(history):
        st.session_state.compare_select = options[-2:]
        st.session_state.compare_history_len = len(history)
    chosen = st.multiselect("Select up to 4 advisories to compare", options=options, max_selections=4,
                            format_func=lambda i: history_label(i, history[i - 1]), key="compare_select")
    if chosen:
        st.plotly_chart(charts.comparison_chart([(f"#{i}", history[i - 1].advisory) for i in chosen],
                                                appearance() == "dark"), width="stretch", key="compare_chart")
        st.markdown(ui.grid([ui.compare_card(i, history[i - 1]) for i in chosen]), unsafe_allow_html=True)

    st.markdown(ui.section("Previous advisories"), unsafe_allow_html=True)
    for i in range(len(history), 0, -1):
        r = history[i - 1]
        with st.expander(f"{history_label(i, r)} — {r.headline}"):
            st.markdown(f"**{r.advisory.headline}**")
            st.write(r.summary_text)
            st.download_button("Download this advisory (text)", data=build_full_text_report(r),
                               file_name=full_report_filename(r), mime="text/plain",
                               key=f"download_history_{i}_{r.seed}", icon=":material/download:")


def page_about() -> None:
    st.markdown("""
#### What this application does
It combines weather data, the farmer's location and farm details, and a curated agricultural knowledge base to
decide whether planting is advisable, which crops suit the region and season, which nutrients those crops need
and which fertiliser grades (and verified products) supply them. A rule-based **Natural Language Generation**
engine then writes the decisions up as a readable advisory.

#### Why it is an NLP project
NLG is the branch of NLP that produces text from non-linguistic data. The system performs content determination
(rules decide *what* to say), document planning (an 11-section report), microplanning (template selection,
lexicalisation, aggregation, discourse connectives, redundancy and contradiction control) and surface realisation
(articles, plurals, units, punctuation). The **NLG Engine** view shows every stage and template.

#### Data and knowledge sources
* **Weather:** Open-Meteo numerical weather-model forecasts. Past-24-hour rainfall and soil moisture are model
  estimates, not observations. For official warnings, use IMD.
* **Crops:** FAO crop water needs and growing periods, Indian cropping seasons and major producing states (DES),
  ICAR institutes and state agricultural university guides.
* **Nutrients:** FAO *Plant Nutrition for Food Security*. No application rates are given without a soil test.
* **Products:** Manufacturer websites only (IFFCO, Coromandel, Mahadhan). Chambal (Uttam) and Zuari (Jai Kisaan)
  products were investigated but could not be verified, so they are not listed.

#### Important
Recommendations are general guidance, not professional agronomic advice or guaranteed outcomes. Planting
suitability depends on the crop variety, location, season, soil, irrigation and local practice. Confirm with your
KVK, state agricultural university or Soil Health Card.
""")
    st.markdown("**Classification thresholds (illustrative)**")
    st.dataframe(pd.DataFrame([
        {"Parameter": INPUT_BOUNDS[p].label, **{c: r for c, r in DEFAULT_THRESHOLDS.bands_for(p).describe()}}
        for p in PARAMETERS]).fillna("–"), hide_index=True, width="stretch")
    st.caption(f"Rule base: {len(RULES)} weather rules · {len(CROPS)} crops · {len(NUTRIENTS)} nutrients · "
               f"{len(BRANDED_PRODUCTS)} verified products.")
    st.markdown("**References**")
    st.markdown(ui.references_list(list(REFERENCES.values())), unsafe_allow_html=True)


# ==========================================================================
# Main
# ==========================================================================
def main() -> None:
    init_state()
    st.markdown(ui.css(appearance()), unsafe_allow_html=True)
    render_sidebar()
    st.markdown(ui.page_header("Automated Weather Advisory Text Generator", "Agricultural Decision Support",
                               "Planting decisions, crop choices and nutrient guidance from weather data, written "
                               "by a rule-based natural language generation engine."), unsafe_allow_html=True)
    page = st.segmented_control("Navigation", PAGES, default="Overview", key="nav",
                                label_visibility="collapsed") or "Overview"
    report: DecisionReport | None = st.session_state.report

    if page == "Overview":
        page_overview(report)
        with st.container():
            submitted = render_input_form()
        if submitted:
            st.session_state.auto_generate = False
            run_generation(current_inputs())
            st.rerun()
    elif page == "Report":
        page_report(report)
    elif page == "Crops":
        page_crops(report)
    elif page == "Nutrition":
        page_nutrition(report)
    elif page == "Forecast":
        page_forecast(report)
    elif page == "NLG Engine":
        page_engine(report)
    elif page == "History":
        page_history()
    else:
        page_about()

    if st.session_state.auto_generate:
        st.session_state.auto_generate = False
        run_generation(current_inputs())
        st.rerun()


main()
