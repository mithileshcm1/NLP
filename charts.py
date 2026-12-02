"""
charts.py - Plotly figures styled to match the Apple-inspired design system.

All charts take `dark` so they stay legible in light and dark appearance.
Forecast charts use the API-independent WeatherOutlook.
"""

from __future__ import annotations

import pandas as pd
import plotly.graph_objects as go
from plotly.subplots import make_subplots

from config import DEFAULT_THRESHOLDS, INPUT_BOUNDS, PARAMETERS, Thresholds
from forecast_analysis import imd_category
from nlp_engine import Advisory
from ui_components import CATEGORY_TONE, GAUGE_MAX, TONE_HEX
from weather_outlook import WeatherOutlook

FONT_FAMILY = "-apple-system, BlinkMacSystemFont, SF Pro Text, Helvetica Neue, Segoe UI, Roboto, Arial, sans-serif"
IMD_TONE = {"No rain": "grey", "Very light rain": "blue", "Light rain": "blue", "Moderate rain": "green",
            "Heavy rain": "amber", "Very heavy rain": "red", "Extremely heavy rain": "red", "Unknown": "grey"}


def _c(dark: bool) -> dict:
    return TONE_HEX["dark" if dark else "light"]


def _layout(fig: go.Figure, dark: bool, height: int, title: str = "", **kw) -> go.Figure:
    text = "#F5F5F7" if dark else "#1D1D1F"
    muted = "#A1A1A6" if dark else "#6E6E73"
    grid = "rgba(255,255,255,0.08)" if dark else "rgba(0,0,0,0.06)"
    fig.update_layout(
        height=height, margin=dict(l=8, r=8, t=46 if title else 16, b=8),
        font=dict(family=FONT_FAMILY, color=text, size=12.5),
        title=dict(text=title, font=dict(size=15, color=text), x=0, xanchor="left") if title else None,
        paper_bgcolor="rgba(0,0,0,0)", plot_bgcolor="rgba(0,0,0,0)",
        legend=dict(orientation="h", y=-0.18, font=dict(color=muted)), hoverlabel=dict(font_family=FONT_FAMILY),
        **kw,
    )
    fig.update_xaxes(gridcolor=grid, zeroline=False, linecolor=grid, tickfont=dict(color=muted))
    fig.update_yaxes(gridcolor=grid, zeroline=False, linecolor=grid, tickfont=dict(color=muted))
    return fig


def gauge(parameter: str, value: float, category: str, thresholds: Thresholds = DEFAULT_THRESHOLDS,
          dark: bool = False) -> go.Figure:
    """Gauge whose coloured bands are the classification thresholds."""
    c = _c(dark)
    bands = thresholds.bands_for(parameter)
    bound = INPUT_BOUNDS[parameter]
    low = min(-10.0, value) if parameter == "temperature" else 0.0
    high = max(GAUGE_MAX[parameter], value * 1.1)
    edges = [low, *bands.cut_points, high]
    steps = []
    for i, cat in enumerate(bands.categories):
        start, end = max(edges[i], low), min(edges[i + 1], high)
        if end > start:
            steps.append({"range": [start, end], "color": c[CATEGORY_TONE[parameter][cat]] + "2E"})
    colour = c[CATEGORY_TONE[parameter][category]]
    fig = go.Figure(go.Indicator(
        mode="gauge+number", value=value,
        number={"suffix": f" {bound.unit}", "font": {"size": 24, "color": colour}},
        title={"text": f"{bound.label}<br><span style='font-size:0.78em;color:{colour}'>{category}</span>",
               "font": {"size": 14}},
        gauge={"axis": {"range": [low, high], "tickcolor": "#8E8E93", "tickwidth": 1},
               "bar": {"color": colour, "thickness": 0.25}, "bgcolor": "rgba(0,0,0,0)",
               "borderwidth": 0, "steps": steps},
    ))
    _layout(fig, dark, 240)
    fig.update_layout(margin=dict(l=24, r=24, t=70, b=8))
    return fig


def classification_position_chart(advisory: Advisory, thresholds: Thresholds = DEFAULT_THRESHOLDS,
                                  dark: bool = False) -> go.Figure:
    """Where each value sits on its 4-level category scale."""
    c = _c(dark)
    rows = []
    for p in PARAMETERS:
        bands = thresholds.bands_for(p)
        value, cat = getattr(advisory.weather, p), getattr(advisory.classification, p)
        idx = bands.index_of(cat)
        cuts = bands.cut_points
        lo = cuts[idx - 1] if idx > 0 else cuts[0] - (cuts[1] - cuts[0])
        hi = cuts[idx] if idx < 3 else cuts[2] + (cuts[2] - cuts[1])
        frac = 0.5 if hi == lo else min(max((value - lo) / (hi - lo), 0.05), 0.95)
        rows.append((INPUT_BOUNDS[p].label, idx + frac, cat, c[CATEGORY_TONE[p][cat]]))
    df = pd.DataFrame(rows, columns=["Parameter", "Level", "Category", "Colour"])
    fig = go.Figure(go.Bar(x=df["Level"], y=df["Parameter"], orientation="h", marker_color=df["Colour"],
                           marker_line_width=0, text=df["Category"], textposition="outside",
                           hovertemplate="%{y}: %{text}<extra></extra>"))
    _layout(fig, dark, 250, "Position on the four-level category scale")
    fig.update_xaxes(range=[0, 4.7], tickvals=[0.5, 1.5, 2.5, 3.5], ticktext=["Level 1", "Level 2", "Level 3", "Level 4"])
    fig.update_yaxes(autorange="reversed")
    return fig


def outlook_dataframe(outlook: WeatherOutlook) -> pd.DataFrame:
    return pd.DataFrame([{
        "Date": d.day, "Max temp (°C)": d.temp_max, "Min temp (°C)": d.temp_min, "Rainfall (mm)": d.rainfall,
        "IMD category": imd_category(d.rainfall), "Rain probability (%)": d.rain_probability,
        "Humidity (%)": d.humidity, "Max wind (km/h)": d.wind_max,
    } for d in outlook.days])


def temperature_chart(outlook: WeatherOutlook, dark: bool = False) -> go.Figure:
    c = _c(dark)
    df = outlook_dataframe(outlook)
    fig = go.Figure()
    fig.add_scatter(x=df["Date"], y=df["Max temp (°C)"], name="Maximum", mode="lines+markers",
                    line=dict(color=c["red"], width=2.5, shape="spline"))
    fig.add_scatter(x=df["Date"], y=df["Min temp (°C)"], name="Minimum", mode="lines+markers",
                    line=dict(color=c["blue"], width=2.5, shape="spline"), fill="tonexty",
                    fillcolor=(c["blue"] + "14"))
    _layout(fig, dark, 300, "Temperature trend (°C)", hovermode="x unified")
    return fig


def rainfall_chart(outlook: WeatherOutlook, dark: bool = False) -> go.Figure:
    c = _c(dark)
    df = outlook_dataframe(outlook)
    colours = [c[IMD_TONE.get(cat, "grey")] for cat in df["IMD category"]]
    fig = make_subplots(specs=[[{"secondary_y": True}]])
    fig.add_bar(x=df["Date"], y=df["Rainfall (mm)"], name="Rainfall (mm)", marker_color=colours, marker_line_width=0,
                customdata=df["IMD category"], hovertemplate="%{y} mm · %{customdata}<extra></extra>")
    if df["Rain probability (%)"].notna().any():
        fig.add_scatter(x=df["Date"], y=df["Rain probability (%)"], name="Probability (%)", mode="lines+markers",
                        line=dict(color=c["grey"], width=1.8, dash="dot"), secondary_y=True)
    _layout(fig, dark, 300, "Rainfall forecast (bar colour = IMD category)", hovermode="x unified")
    fig.update_yaxes(title_text="mm", secondary_y=False, rangemode="tozero")
    fig.update_yaxes(title_text="%", secondary_y=True, range=[0, 100], showgrid=False)
    return fig


def humidity_wind_chart(outlook: WeatherOutlook, dark: bool = False) -> go.Figure:
    c = _c(dark)
    df = outlook_dataframe(outlook)
    fig = make_subplots(specs=[[{"secondary_y": True}]])
    fig.add_scatter(x=df["Date"], y=df["Humidity (%)"], name="Humidity (%)", mode="lines+markers",
                    line=dict(color=c["blue"], width=2.5, shape="spline"))
    fig.add_bar(x=df["Date"], y=df["Max wind (km/h)"], name="Max wind (km/h)", marker_color=c["green"] + "88",
                marker_line_width=0, secondary_y=True)
    _layout(fig, dark, 300, "Humidity and wind trends", hovermode="x unified")
    fig.update_yaxes(title_text="%", secondary_y=False, range=[0, 100])
    fig.update_yaxes(title_text="km/h", secondary_y=True, rangemode="tozero", showgrid=False)
    return fig


def comparison_chart(entries: list[tuple[str, Advisory]], dark: bool = False) -> go.Figure:
    """One small bar chart per parameter, one bar per compared advisory."""
    c = _c(dark)
    palette = [c["green"], c["blue"], c["amber"], c["red"], c["grey"]]
    fig = make_subplots(rows=1, cols=4, subplot_titles=[
        f"{INPUT_BOUNDS[p].label} ({INPUT_BOUNDS[p].unit})" for p in PARAMETERS])
    for i, (label, adv) in enumerate(entries):
        colour = palette[i % len(palette)]
        for col, p in enumerate(PARAMETERS, start=1):
            fig.add_bar(x=[label], y=[getattr(adv.weather, p)], name=label, marker_color=colour, marker_line_width=0,
                        showlegend=(col == 1), legendgroup=label, text=[getattr(adv.classification, p)],
                        textposition="outside",
                        hovertemplate=f"{label}<br>%{{y}} {INPUT_BOUNDS[p].unit} (%{{text}})<extra></extra>",
                        row=1, col=col)
    _layout(fig, dark, 340, barmode="group", uniformtext_minsize=8, uniformtext_mode="hide")
    fig.update_xaxes(showticklabels=False)
    fig.update_yaxes(rangemode="tozero")
    return fig
