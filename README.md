# 🌾 Automated Weather Advisory Text Generator

**Domain:** Agriculture & Environment  **NLP technique:** Rule-based, template-driven Natural Language Generation (NLG)
**Stack:** Python · Streamlit · Plotly · Pandas · Open-Meteo API

This application turns four structured weather values (temperature, rainfall, humidity and wind speed) into a readable, prioritised agricultural advisory written in natural English. The values can be typed in, taken from sample scenarios, or fetched from the free [Open-Meteo](https://open-meteo.com/) weather API.

---

## Contents
1. [Introduction](#1-introduction)
2. [Problem statement](#2-problem-statement)
3. [Objectives](#3-objectives)
4. [Existing system and proposed system](#4-existing-system-and-proposed-system)
5. [Technologies used](#5-technologies-used)
6. [NLP concepts implemented](#6-nlp-concepts-implemented)
7. [System architecture](#7-system-architecture)
8. [Working methodology](#8-working-methodology)
9. [NLG pipeline explanation](#9-nlg-pipeline-explanation)
10. [Weather classification and rule engine](#10-weather-classification-and-rule-engine)
11. [Installation](#11-installation)
12. [Running the application](#12-running-the-application)
13. [Sample inputs and generated outputs](#13-sample-inputs-and-generated-outputs)
14. [Limitations](#14-limitations)
15. [Future enhancements](#15-future-enhancements)

---

## 1. Introduction
Farmers make many decisions based on the weather, such as when to irrigate, spray, fertilise or harvest. Weather services publish numbers like *38 °C, 2 mm, 35 %, 12 km/h*, but a number on its own says little about what a farmer should do next. This project builds an **NLG system** that reads those numbers, reasons about their agricultural meaning with explainable rules, and writes an advisory such as:

> *High temperatures and limited rainfall indicate a potential risk of water stress for crops. … As a priority, farmers are advised to monitor soil moisture regularly, consider irrigation based on crop requirements and schedule any irrigation for the early morning or evening to reduce evaporation losses.*

## 2. Problem statement
Raw weather data is hard for non-specialists to interpret and act on. Writing advisories by hand does not scale across many locations and days, and fixed, pre-written messages cannot describe the many combinations in which weather conditions occur. We need a system that **automatically produces coherent, specific and non-contradictory advisory text from numerical weather data**, and that can explain how each sentence was produced.

## 3. Objectives
- Accept and validate four weather parameters and convert them into a standard internal representation.
- Classify each parameter into four categories using configurable, documented thresholds.
- Detect agricultural risks and favourable conditions with a rule engine that evaluates **combinations** of parameters.
- Generate natural-language advisories with dynamic templates, aggregation and discourse connectives.
- Remove duplicate recommendations and resolve contradictory ones.
- Present the result in a clear dashboard with charts, history, comparison and a text export.
- Make every step explainable and covered by automated tests.

## 4. Existing system and proposed system
| | Existing approach | Proposed system |
|---|---|---|
| Output | Raw numbers or generic icons | A complete advisory paragraph with a headline |
| Interpretation | Done by the farmer | Rule engine maps values to risks and opportunities |
| Combinations | Each parameter shown separately | Rules combine parameters (e.g. heat **and** low rain) |
| Text | Hand-written or fixed messages | Generated dynamically from templates and the actual values |
| Consistency | May repeat or contradict itself | Duplicates merged, conflicts resolved by priority |
| Transparency | Opaque | Every rule, template and decision is shown in the UI |

## 5. Technologies used
| Technology | Purpose |
|---|---|
| **Python 3.10+** (tested on 3.14) | Core language |
| **Streamlit** | Web dashboard (frontend) |
| **Plotly** | Gauges, forecast and comparison charts |
| **Pandas** | Tabular data for history, rules and the forecast |
| **Requests** | HTTP client for Open-Meteo |
| **Open-Meteo API** | Free geocoding and weather-forecast data (no API key) |
| **pytest** + Streamlit **AppTest** | Unit and end-to-end UI tests |

The project uses no machine-learning models, paid services or API keys.

## 6. NLP concepts implemented

### Why this is an NLP project
Natural Language Processing has two directions. **Natural Language Understanding** turns text into structured meaning. **Natural Language Generation (NLG)** does the reverse: it turns non-linguistic data into human language. This project is an NLG system. Its input contains no words at all, only four numbers, and its output is grammatical, cohesive English text whose content and wording depend on that input.

The system follows the standard NLG architecture described by Reiter & Dale (*Building Natural Language Generation Systems*, 2000):

| NLG task | Where it is implemented | What it does here |
|---|---|---|
| **Content determination** | `weather_rules.py`, `AdvisoryGenerator._select_actions` | Rules decide which messages (risks, favourable notes, actions) are worth saying |
| **Document planning** | `nlp_engine.py` | Orders messages: overview → risks by priority → favourable notes → actions by priority → disclaimer |
| **Lexicalisation** | `LEXICON`, `describe_*()` | Maps categories to words, e.g. Light rain → "limited rainfall" (risk context) or "light rainfall" (favourable context) |
| **Referring expressions** | Overview sentence + `*_np` slots | Values are introduced once with numbers ("a high temperature of 38 °C"); later sentences mostly use descriptive noun phrases ("high temperatures") |
| **Aggregation** | `_actions_paragraph`, `join_list` | Several actions are merged into one sentence ("monitor …, consider … and schedule …"), at most three per sentence |
| **Discourse structuring** | `ADDITIVE_CONNECTIVES`, `CONTRASTIVE_CONNECTIVES` | "In addition", "Furthermore", "On a more positive note" link sentences into a paragraph |
| **Context-sensitive templates** | `PRIORITY_INTROS` | The opening of each action sentence depends on its position ("Farmers are advised to …" first, "It is also advisable to …" later) |
| **Surface realisation** | `capitalise_first`, `lower_first`, `indefinite_article`, `format_number`, `ensure_full_stop` | Capitalisation, *a/an*, list punctuation (commas or semicolons), number formatting ("38" not "38.0") |
| **Redundancy control** | `_select_actions`, `normalise` | Duplicate actions are merged, subsumed actions removed and repeated sentences filtered out |
| **Paraphrase / variation** | Seeded template selection | Each rule has 2–3 alternative templates; a seed derived from the input keeps output reproducible, and **Rephrase** picks another variation |

### Template-based generation
A **template** is a sentence with slots, for example:

```text
"{temp_np_cap} and {rain_np} indicate a potential risk of water stress for crops."
```

At generation time, slots are filled with lexicalised content (`temp_np_cap` → "High temperatures", `rain_np` → "limited rainfall"). Templates are stored apart from the logic in `advisory_templates.py`, so the wording can change without touching the rules. Actions are written as **verb phrases in base form** ("monitor soil moisture regularly"). The realiser can therefore either embed them in a sentence ("Farmers are advised to monitor …") or turn them into bullet points ("Monitor soil moisture regularly."). The same content is realised in two different surface forms.

### Rule-based text generation
**Decisions about content are made by explicit IF-THEN rules**, not by statistical models. Each rule has readable logic, a priority and a list of actions, and the UI shows which rules fired and why. Because no step is a black box, the system suits an academic demonstration and domains where advice must be justified.

## 7. System architecture

```mermaid
flowchart LR
    subgraph Input
        A1[Manual input]
        A2[Sample scenarios<br/>sample_data.py]
        A3[Open-Meteo API<br/>weather_api.py]
    end
    A1 & A2 & A3 --> B[Stage 1: Validation &<br/>standardisation<br/>weather_rules.py]
    B --> C[Stage 2: Classification<br/>config.py thresholds]
    C --> D[Stage 3: Rule engine<br/>17 rules + suppression]
    D --> E[Stage 4: NLG<br/>nlp_engine.py +<br/>advisory_templates.py]
    E --> F[Advisory object]
    F --> G[Streamlit UI<br/>app.py, ui_components.py, charts.py]
    F --> H[Text export<br/>report_export.py]
```

### Project structure
```text
NLP/
├── app.py                  # Streamlit app: layout, callbacks, tabs
├── config.py               # Thresholds, categories, input bounds (configurable)
├── weather_rules.py        # Stage 1-3: validation, classification, rule engine
├── advisory_templates.py   # Linguistic resources: lexicon, templates, actions
├── nlp_engine.py           # Stage 4: the NLG pipeline and data-source wording
├── sample_data.py          # 8 illustrative weather scenarios
├── weather_api.py          # Open-Meteo geocoding + forecast client
├── report_export.py        # Plain-text advisory report
├── ui_components.py        # CSS and HTML building blocks (all text escaped)
├── charts.py               # Plotly gauges, forecast and comparison charts
├── .streamlit/config.toml  # Agricultural colour theme
├── requirements.txt
├── README.md
└── tests/
    ├── test_classification.py  # validation + thresholds
    ├── test_rules.py           # rule detection, combinations, suppression
    ├── test_nlg.py             # generation, duplicates, contradictions, export
    ├── test_weather_api.py     # Open-Meteo client with a fake HTTP layer
    └── test_app.py             # end-to-end UI tests with Streamlit AppTest
```

The layers are separated deliberately: **logic** lives in `weather_rules.py`, **language** in `advisory_templates.py`, **generation** in `nlp_engine.py` and **presentation** in `app.py`. None of the NLP modules import Streamlit, so they can be tested and reused on their own.

## 8. Working methodology
1. **Choose input.** Type values, load a sample scenario, or search a place and fetch an Open-Meteo forecast from the sidebar.
2. **Generate.** Press **Generate Advisory** (scenarios and forecasts generate automatically after loading).
3. **Validate.** Missing, non-numeric or out-of-range values return specific messages, e.g. *"Humidity must be between 0 and 100 % (received 150)."*
4. **Analyse.** Each value is classified, and the category is shown on colour-coded metric cards and gauges.
5. **Reason.** The rule engine evaluates all 17 rules and applies suppression between overlapping rules.
6. **Generate text.** The NLG pipeline writes the headline, the conditions paragraph, the prioritised actions paragraph and the disclaimer.
7. **Review and use.** Read the advisory, inspect the pipeline tab, compare scenarios in history, rephrase, or download the `.txt` report.

### Application features
| Tab / area | Features |
|---|---|
| **Input form** | 4 inputs with units, defaults, range help and validation messages; data-source label |
| **Sidebar** | 8 sample scenarios; Open-Meteo place search → location → current conditions or one of 7 forecast days, with a choice of daily max, mean or min temperature |
| **📝 Advisory** | Headline with alert level, natural-language advisory (the focal point), disclaimer, metric cards, identified conditions, potential concerns, favourable conditions, actions grouped High/Medium/Low, **Download (.txt)**, **Rephrase** |
| **📊 Weather Summary** | Plotly gauges whose coloured bands are the thresholds, a category-position chart, the 7-day Open-Meteo forecast chart and table |
| **🧠 NLG Pipeline & Rules** | Output of every stage: standardised input, classification table, rule table (fired, suppressed, not triggered), merged duplicates, resolved conflicts, and each sentence's template ID, raw template and realised text |
| **🕘 History** | Session history table, comparison of up to 4 advisories (chart + cards), full view and download of each past advisory, **Clear history** |
| **ℹ️ About** | NLP explanation, data-source notes, threshold table |

## 9. NLG pipeline explanation
Below, the brief's example input is traced through the pipeline: **38 °C, 2 mm, 35 %, 12 km/h**.

**Stage 1: Input processing** (`validate_weather_input`)
Values are checked for presence, numeric type, finiteness and physical range, then rounded to one decimal place:
`WeatherInput(temperature=38.0, rainfall=2.0, humidity=35.0, wind_speed=12.0)`.

**Stage 2: Condition analysis** (`classify_weather`)
Temperature → **High**, Rainfall → **Light**, Humidity → **Low**, Wind → **Moderate**.

**Stage 3: Rule engine** (`evaluate_rules`)
- `HEAT_WATER_STRESS` fires: Temperature is High/Extreme **AND** Rainfall is No Rain/Light.
- `HIGH_EVAPORATION` fires: Temperature High/Extreme **AND** Humidity Low **AND** Wind Moderate or stronger.
- `LOW_HUMIDITY` also fires but is **suppressed** by both rules above, because they already cover dry air.

**Stage 4: NLG** (`AdvisoryGenerator.generate`)
1. *Content determination:* the two active rules request 8 actions. `monitor_soil_moisture` and `irrigate_cool_hours` are requested twice and **merged**, leaving 6 unique actions, all at High priority.
2. *Document planning:* overview → water-stress sentence → evaporation sentence → High-priority actions → disclaimer.
3. *Microplanning:* the template `"{temp_np_cap} and {rain_np} indicate a potential risk of water stress for crops."` is filled; the second risk sentence gets the connective "In addition,"; the 6 actions are aggregated into two sentences of 3.
4. *Surface realisation:* "a high temperature of 38 °C" (article + number formatting); items containing commas are separated with semicolons.

**Result:**
> **Weather Alert: Water Stress Risk and High Evaporation**
>
> According to the entered weather data, the weather is characterised by a high temperature of 38 °C, light rainfall of 2 mm, low relative humidity of 35% and moderate winds of 12 km/h. High temperatures and limited rainfall indicate a potential risk of water stress for crops. In addition, the combination of high temperatures, low humidity (35%) and moderate winds is likely to increase evaporation, so soils and crops may dry out more quickly than usual.
>
> As a priority, farmers are advised to monitor soil moisture regularly, consider irrigation based on crop requirements and schedule any irrigation for the early morning or evening to reduce evaporation losses. They should also use mulching to conserve soil moisture where practical; postpone spraying until winds ease, as drift reduces effectiveness and can harm nearby crops; and maintain windbreaks or shade nets to reduce drying of crops.

(The exact wording may differ slightly, because the template choice is seeded by the input values.)

### Avoiding duplicates and contradictions
| Mechanism | Example |
|---|---|
| **Rule suppression** | `STORM_CONDITIONS` suppresses `STRONG_WIND` and `MODERATE_RAIN_MOISTURE`; `FROST_RISK` suppresses `COLD_STRESS` |
| **Action merging** | The same action requested by two rules appears once, at the higher priority |
| **Conflict groups** | Actions carry a `conflict_group` and a `stance` (e.g. irrigation: *irrigate* vs *hold*). With 42 °C **and** 70 mm of rain, "postpone irrigation" (from the heavy-rain rule) is kept and "irrigate in cooler hours" is dropped. The decision is recorded in the trace |
| **Subsumption** | "Check drainage in low-lying areas" is dropped when "check field drainage channels" is already selected; "avoid overhead irrigation" is dropped when irrigation is postponed |
| **Text-level filter** | Normalised sentences and actions are compared, and repeats are removed |

A test checks 320 input combinations and asserts that no conflict group ever contains two different stances.

## 10. Weather classification and rule engine

### Classification thresholds (illustrative, editable in `config.py`)
| Parameter | Category 1 | Category 2 | Category 3 | Category 4 |
|---|---|---|---|---|
| Temperature | Low < 15 °C | Moderate 15–30 °C | High 30–40 °C | Extreme ≥ 40 °C |
| Rainfall (daily) | No Rain < 1 mm | Light 1–15 mm | Moderate 15–50 mm | Heavy ≥ 50 mm |
| Humidity | Low < 40 % | Moderate 40–70 % | High 70–85 % | Very High ≥ 85 % |
| Wind speed | Calm < 10 km/h | Moderate 10–25 km/h | Strong 25–40 km/h | Very Strong ≥ 40 km/h |

Additional raw-value thresholds: frost risk at **≤ 4 °C**, spraying window below **15 km/h**.

> ⚠️ These thresholds are **illustrative values chosen for demonstration**, not universal agronomic standards. Real services calibrate them per crop, region, season and growth stage. To re-tune the system, edit `config.py` or pass a custom `Thresholds` object to `AdvisoryGenerator`.

### Rule base (17 rules)
| Rule | Priority | IF |
|---|---|---|
| STORM_CONDITIONS | High | Rain Moderate/Heavy AND Wind Strong/Very Strong |
| HEAVY_RAIN_WATERLOGGING | High | Rain Heavy |
| EXTREME_HEAT | High | Temperature Extreme |
| HEAT_WATER_STRESS | High | Temperature High/Extreme AND Rain No Rain/Light |
| HIGH_EVAPORATION | High | Temperature High/Extreme AND Humidity Low AND Wind ≥ Moderate |
| VERY_STRONG_WIND | High | Wind Very Strong |
| FROST_RISK | High | Temperature ≤ frost threshold |
| FUNGAL_HIGH_RISK | High | Humidity Very High AND some rain AND Temperature Moderate/High |
| STRONG_WIND | Medium | Wind Strong |
| FUNGAL_RISK | Medium | Humidity High/Very High AND Temperature Moderate/High |
| HUMID_HEAT | Medium | Temperature High/Extreme AND Humidity High/Very High |
| COLD_STRESS | Medium | Temperature Low |
| DRY_SPELL_WATCH | Low | No Rain AND Temperature Low/Moderate AND Humidity Low/Moderate |
| LOW_HUMIDITY | Low | Humidity Low AND Temperature not Low |
| MODERATE_RAIN_MOISTURE | Low (favourable) | Rain Moderate |
| FAVOURABLE_GROWING | Low (favourable) | Temperature Moderate AND Rain Light/Moderate AND Humidity Moderate/High AND Wind Calm/Moderate |
| SPRAY_WINDOW | Low (favourable) | No Rain AND Wind < 15 km/h AND Temperature Moderate AND Humidity not Very High |

The **alert level** is the highest priority among the active risk rules. It is *Favourable* when only favourable rules fire, and *None* when no rule fires.

### Data sources and honesty
- **Sample scenarios** are invented, illustrative values, and the advisory says so ("not real observations").
- **Open-Meteo** data are numerical weather-model forecasts and model-based current conditions, not station observations. The advisory names the place, date and temperature basis and states that the values are model estimates.
- For "current conditions", rainfall uses **today's forecast precipitation total**, because the current precipitation value covers only 15 minutes.
- Every advisory ends with a disclaimer: recommendations are general guidance, not guaranteed outcomes, and depend on crop type, growth stage, soil, location and local agricultural guidance.

## 11. Installation
Prerequisites: Python 3.10 or newer, and internet access for installing packages (and for Open-Meteo).

```powershell
# Windows PowerShell, from the project folder
python -m venv .venv
.\.venv\Scripts\python.exe -m pip install -r requirements.txt
```

```bash
# macOS / Linux
python3 -m venv .venv
.venv/bin/python -m pip install -r requirements.txt
```

## 12. Running the application
```powershell
.\.venv\Scripts\python.exe -m streamlit run app.py
```
Then open http://localhost:8501 in a browser. (On macOS/Linux: `.venv/bin/python -m streamlit run app.py`.)

**Run the tests:**
```powershell
.\.venv\Scripts\python.exe -m pytest -q
```
The suite has 122 tests and runs fully offline: Open-Meteo calls are replaced by a fake HTTP layer, and the UI is driven by Streamlit's AppTest. The live API was also checked manually (Pune, India).

## 13. Sample inputs and generated outputs
These are actual outputs of the system (using the default template variation).

### Hot and Dry Weather: 38 °C · 2 mm · 35 % · 12 km/h
Classes: High / Light / Low / Moderate. Rules: `HEAT_WATER_STRESS`, `HIGH_EVAPORATION`.
> **Weather Alert: Water Stress Risk and High Evaporation**
> According to the 'Hot and Dry Weather' sample scenario, the weather is characterised by a high temperature of 38 °C, light rainfall of 2 mm, low relative humidity of 35% and moderate winds of 12 km/h. High temperatures and limited rainfall indicate a potential risk of water stress for crops. In addition, the combination of high temperatures, low humidity (35%) and moderate winds is likely to increase evaporation, so soils and crops may dry out more quickly than usual. …

### Moderate Weather: 25 °C · 8 mm · 60 % · 8 km/h
Classes: Moderate / Light / Moderate / Calm. Rules: `FAVOURABLE_GROWING`.
> **Favourable Conditions: Good Growing Weather**
> The 'Moderate Weather' sample scenario describes a moderate temperature of 25 °C, light rainfall of 8 mm, moderate relative humidity of 60% and calm winds of 8 km/h. Moderate temperatures, light rainfall and calm winds indicate generally favourable conditions for crop growth.
>
> Where practical, farmers may continue routine field operations such as weeding and fertiliser application as planned and consider carrying out planned sowing or transplanting while conditions are suitable.

### Mixed Weather Conditions: 33 °C · 28 mm · 82 % · 32 km/h
Classes: High / Moderate / High / Strong. Rules: `STORM_CONDITIONS` (High), `FUNGAL_RISK` (Medium), `HUMID_HEAT` (Medium); `STRONG_WIND` and `MODERATE_RAIN_MOISTURE` suppressed.
> **Weather Alert: Storm Damage Risk and Fungal Disease Watch (+1 more concern)**
> The 'Mixed Weather Conditions' sample scenario describes a high temperature of 33 °C, moderate rainfall of 28 mm, high relative humidity of 82% and strong winds of 32 km/h. Moderate rainfall (28 mm) accompanied by strong winds (32 km/h) suggests storm-like conditions that could cause crop lodging, branch breakage and damage to farm structures. Furthermore, humid conditions, with relative humidity at 82%, can encourage fungal diseases on susceptible crops. Moreover, the combination of high temperatures and high humidity increases the risk of heat stress for livestock and farm workers, because humid air makes it harder for the body to cool down.
>
> Farmers are strongly advised to secure greenhouses, shade nets, polytunnels and other light structures; consider bringing forward the harvest of crops that are already mature; and avoid using heavy machinery on wet or storm-affected fields. They should also check field drainage channels and clear any blockages. It is also advisable to inspect leaves regularly for spots, mould or mildew; reduce canopy humidity by thinning dense growth and controlling weeds; and make sure animals have access to shade, ventilation and fresh water. It would also help to ensure farm workers take regular breaks in the shade and drink enough water.

### All built-in scenarios
| Scenario | Input (°C · mm · % · km/h) | Generated headline |
|---|---|---|
| Hot and Dry Weather | 38 · 2 · 35 · 12 | Weather Alert: Water Stress Risk and High Evaporation |
| Heavy Rainfall | 26 · 85 · 92 · 18 | Weather Alert: Waterlogging Risk and High Disease Pressure |
| High Humidity | 29 · 6 · 90 · 6 | Weather Alert: High Disease Pressure |
| Strong Winds | 24 · 4 · 55 · 38 | Weather Advisory: Strong Winds |
| Moderate Weather | 25 · 8 · 60 · 8 | Favourable Conditions: Good Growing Weather |
| Mixed Weather Conditions | 33 · 28 · 82 · 32 | Weather Alert: Storm Damage Risk and Fungal Disease Watch (+1 more concern) |
| Cold Night / Frost Risk | 3 · 0 · 75 · 5 | Weather Alert: Frost Risk |
| Extreme Heatwave | 43 · 0 · 20 · 22 | Weather Alert: Extreme Heat and Water Stress Risk (+1 more concern) |

## 14. Limitations
- Thresholds and rules are illustrative and general. They do not account for crop type, growth stage, soil type, region or season.
- Only four parameters are used. Factors such as soil moisture, evapotranspiration, sunshine, multi-day rainfall totals and gusts are not modelled.
- Each advisory covers one set of values (one day or one moment). There is no reasoning about trends across several days.
- Template-based text is controlled and reliable but less varied than human writing. New situations need new rules and templates.
- Output is in English only.
- Open-Meteo values are model estimates and can differ from local conditions. The live API needs an internet connection.
- History is stored per browser session and is lost when the session ends.

## 15. Future enhancements
- Crop- and growth-stage-specific rule sets (e.g. separate profiles for rice, wheat and tomato).
- Multi-day reasoning over the full 7-day forecast ("dry spell expected for the next 5 days").
- Multilingual generation (e.g. Hindi, Marathi, Swahili) by adding a lexicon and templates per language.
- Text-to-speech or SMS delivery for farmers with limited internet access.
- Extra inputs: soil moisture, evapotranspiration (ET₀), wind gusts and UV index (several are available from Open-Meteo).
- An editable threshold panel in the UI, and persistent history in a database.
- A user study comparing generated advisories with expert-written ones (readability, usefulness).

---

### Disclaimer
This is an academic demonstration of rule-based Natural Language Generation. Its advisories are general guidance, not professional agronomic advice, and outcomes are not guaranteed. Always consult local agricultural extension services.

### Acknowledgements
Weather data: [Open-Meteo.com](https://open-meteo.com/) (free, open-source weather API, CC BY 4.0). NLG architecture: E. Reiter & R. Dale, *Building Natural Language Generation Systems*, Cambridge University Press, 2000.
