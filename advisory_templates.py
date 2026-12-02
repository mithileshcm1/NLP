"""
advisory_templates.py - The linguistic resources of the NLG system.

This file holds everything that is *language* rather than *logic*:

* LEXICON           category -> noun phrase (lexicalisation)
* RULE_TEXTS        per-rule sentence templates, labels and headline fragments
* ACTIONS           recommended actions written as verb phrases, plus the
                    metadata used to remove duplicates and contradictions
* Discourse templates: overview sentence, connectives, priority intros,
                    headline prefixes, closing disclaimer.

Template slots use Python `str.format` syntax, e.g. "{temp}" or "{rain_np}".
Available slots (filled by nlp_engine.build_slots):

  {temp} {rain} {humidity} {wind}             formatted values with units
  {temp_np} {rain_np} {humidity_np} {wind_np} category noun phrases
  {temp_np_cap} ... same, first letter capitalised

Actions are stored as lowercase verb phrases in base form ("monitor soil
moisture ...") so the realiser can embed them in a sentence ("Farmers are
advised to monitor ...") *or* turn them into bullet points ("Monitor ...").
"""

from __future__ import annotations

from dataclasses import dataclass

# ==========================================================================
# Lexicon: category -> noun phrase
# ==========================================================================
LEXICON: dict[str, dict[str, str]] = {
    "temperature": {
        "Low": "low temperatures",
        "Moderate": "moderate temperatures",
        "High": "high temperatures",
        "Extreme": "extreme temperatures",
    },
    "rainfall": {
        "No Rain": "dry conditions",
        "Light": "limited rainfall",
        "Moderate": "moderate rainfall",
        "Heavy": "heavy rainfall",
    },
    "humidity": {
        "Low": "low humidity",
        "Moderate": "moderate humidity",
        "High": "high humidity",
        "Very High": "very high humidity",
    },
    "wind_speed": {
        "Calm": "calm winds",
        "Moderate": "moderate winds",
        "Strong": "strong winds",
        "Very Strong": "very strong winds",
    },
}

# Adjectives used in the value-bearing overview sentence.
OVERVIEW_ADJECTIVES: dict[str, dict[str, str]] = {
    "temperature": {"Low": "low", "Moderate": "moderate", "High": "high", "Extreme": "extreme"},
    "rainfall": {"No Rain": "negligible", "Light": "light", "Moderate": "moderate", "Heavy": "heavy"},
    "humidity": {"Low": "low", "Moderate": "moderate", "High": "high", "Very High": "very high"},
    "wind_speed": {"Calm": "calm", "Moderate": "moderate", "Strong": "strong", "Very Strong": "very strong"},
}


# ==========================================================================
# Per-rule wording
# ==========================================================================
@dataclass(frozen=True)
class RuleText:
    condition_label: str        # identified condition (what was detected)
    concern: str                # potential agricultural implication
    headline: str               # headline fragment
    sentences: tuple[str, ...]  # alternative observation + implication templates


RULE_TEXTS: dict[str, RuleText] = {
    "STORM_CONDITIONS": RuleText(
        "Rain combined with strong winds",
        "Possible storm damage, crop lodging and harm to farm structures",
        "Storm Damage Risk",
        (
            "{rain_np_cap} ({rain}) accompanied by {wind_np} ({wind}) suggests storm-like "
            "conditions that could cause crop lodging, branch breakage and damage to farm structures.",
            "The combination of {rain_np} and {wind_np} of {wind} raises the risk of storm damage, "
            "particularly the lodging of tall or nearly mature crops.",
        ),
    ),
    "HEAVY_RAIN_WATERLOGGING": RuleText(
        "Heavy rainfall",
        "Potential waterlogging, root damage and nutrient loss through runoff",
        "Waterlogging Risk",
        (
            "Heavy rainfall of {rain} may lead to waterlogging in poorly drained fields, which can "
            "damage roots and wash nutrients away through runoff.",
            "Rainfall of {rain} falls in the heavy range, so low-lying and poorly drained fields are "
            "at risk of waterlogging and soil erosion.",
        ),
    ),
    "EXTREME_HEAT": RuleText(
        "Extreme temperature",
        "Heat stress in crops and livestock that may affect flowering and yield",
        "Extreme Heat",
        (
            "A temperature of {temp} is in the extreme range and may cause heat stress in crops and "
            "livestock, which can affect flowering, fruit set and yield.",
            "Extreme heat, with temperatures reaching {temp}, could place crops and animals under "
            "severe heat stress.",
        ),
    ),
    "HEAT_WATER_STRESS": RuleText(
        "High temperature with limited rainfall",
        "Potential crop water stress as soil moisture is depleted",
        "Water Stress Risk",
        (
            "{temp_np_cap} and {rain_np} indicate a potential risk of water stress for crops.",
            "{temp_np_cap} and {rain_np} suggest that soil moisture may be used up faster than it "
            "is replenished, creating a risk of crop water stress.",
            "With {temp_np} and {rain_np}, crops may experience water stress, particularly on light "
            "soils or where moisture reserves are already low.",
        ),
    ),
    "HIGH_EVAPORATION": RuleText(
        "Hot, dry air with wind",
        "Rapid evaporation and crop water loss",
        "High Evaporation",
        (
            "The combination of {temp_np}, {humidity_np} ({humidity}) and {wind_np} is likely to "
            "increase evaporation, so soils and crops may dry out more quickly than usual.",
            "{temp_np_cap}, {humidity_np} and {wind_np} together create a high evaporative demand "
            "that can accelerate crop water loss.",
        ),
    ),
    "VERY_STRONG_WIND": RuleText(
        "Very strong winds",
        "Possible lodging, breakage and damage to greenhouses or shade nets",
        "Very Strong Winds",
        (
            "Very strong winds of {wind} could cause serious physical damage to crops, including "
            "lodging and stem breakage, and may damage greenhouses, shade nets and other structures.",
            "Wind speeds of {wind} are in the very strong range, posing a risk of crop lodging and "
            "damage to light farm structures.",
        ),
    ),
    "FROST_RISK": RuleText(
        "Near-freezing temperature",
        "Frost damage to sensitive crops, seedlings and blossoms",
        "Frost Risk",
        (
            "A temperature as low as {temp} indicates a risk of frost, which can damage sensitive "
            "crops, seedlings and blossoms.",
            "With the temperature at {temp}, frost may form, especially in low-lying areas, putting "
            "frost-sensitive crops at risk.",
        ),
    ),
    "FUNGAL_HIGH_RISK": RuleText(
        "Very high humidity with rainfall",
        "Conditions that strongly favour fungal diseases such as mildews and leaf spots",
        "High Disease Pressure",
        (
            "Very high humidity ({humidity}) together with rainfall creates conditions that may "
            "strongly favour the development and spread of fungal diseases such as mildews, blights "
            "and leaf spots.",
            "With {humidity_np} and wet weather, leaves are likely to stay wet for long periods, "
            "which may favour fungal diseases on susceptible crops.",
        ),
    ),
    "STRONG_WIND": RuleText(
        "Strong winds",
        "Potential physical damage and lodging of tall or weakly supported crops",
        "Strong Winds",
        (
            "Strong winds of {wind} may damage tall or weakly supported crops and can cause lodging.",
            "{wind_np_cap} ({wind}) pose a potential risk of physical damage to crops, especially "
            "tall, staked or climbing varieties.",
        ),
    ),
    "FUNGAL_RISK": RuleText(
        "High humidity",
        "Conditions that may favour certain fungal diseases",
        "Fungal Disease Watch",
        (
            "{humidity_np_cap} ({humidity}) combined with {temp_np} may favour the development of "
            "certain fungal diseases.",
            "Humid conditions, with relative humidity at {humidity}, can encourage fungal diseases on "
            "susceptible crops.",
        ),
    ),
    "HUMID_HEAT": RuleText(
        "Hot and humid conditions",
        "Heat stress risk for livestock and farm workers",
        "Humid Heat",
        (
            "The combination of {temp_np} and {humidity_np} increases the risk of heat stress for "
            "livestock and farm workers, because humid air makes it harder for the body to cool down.",
            "Hot, humid weather ({temp}, {humidity} humidity) may cause heat stress in animals and "
            "people working outdoors.",
        ),
    ),
    "COLD_STRESS": RuleText(
        "Low temperature",
        "Slower crop growth and delayed germination",
        "Cool Conditions",
        (
            "{temp_np_cap} ({temp}) may slow crop growth and delay germination, particularly for "
            "warm-season crops.",
            "Cool conditions, with temperatures around {temp}, can slow the development of "
            "warm-season crops.",
        ),
    ),
    "DRY_SPELL_WATCH": RuleText(
        "No rainfall",
        "Gradual decline in soil moisture if dry weather continues",
        "Dry Weather Watch",
        (
            "With {rain_np} and {humidity_np}, soil moisture may gradually decline if the dry "
            "weather continues.",
            "The absence of rainfall means that soil moisture could fall over the coming days, "
            "especially for shallow-rooted crops.",
        ),
    ),
    "LOW_HUMIDITY": RuleText(
        "Low humidity",
        "Faster crop water loss through transpiration",
        "Dry Air",
        (
            "{humidity_np_cap} ({humidity}) may increase transpiration, so crops can lose water more "
            "quickly.",
            "Dry air, with relative humidity at {humidity}, can raise crop water demand.",
        ),
    ),
    "MODERATE_RAIN_MOISTURE": RuleText(
        "Moderate rainfall",
        "Improved soil moisture that may reduce irrigation needs",
        "Useful Rainfall",
        (
            "Moderate rainfall of {rain} should improve soil moisture, which may reduce the immediate "
            "need for irrigation.",
            "Rainfall of {rain} is likely to replenish soil moisture and benefit most crops in the "
            "short term.",
        ),
    ),
    "FAVOURABLE_GROWING": RuleText(
        "Moderate, balanced weather",
        "Generally favourable conditions for crop growth",
        "Good Growing Weather",
        (
            "{temp_np_cap}, {rain_np} and {wind_np} indicate generally favourable conditions for "
            "crop growth.",
            "Overall, the combination of {temp_np} ({temp}) and {rain_np} ({rain}) is potentially "
            "favourable for crop growth and routine field work.",
        ),
    ),
    "SPRAY_WINDOW": RuleText(
        "Dry weather with low wind",
        "Suitable window for planned spraying operations",
        "Spraying Window",
        (
            "Dry weather and a low wind speed of {wind} provide a suitable window for planned "
            "spraying operations.",
            "With no rainfall and winds of only {wind}, spray drift and wash-off risks are low.",
        ),
    ),
}

# Moderate rainfall reads better as "moderate rainfall" than "limited
# rainfall" inside favourable sentences; Light is "light rainfall" there.
FAVOURABLE_RAIN_NP = {"Light": "light rainfall", "Moderate": "moderate rainfall"}


# ==========================================================================
# Action catalogue
# ==========================================================================
@dataclass(frozen=True)
class ActionTemplate:
    """A recommended action.

    variants        alternative verb-phrase templates (lowercase, base form)
    conflict_group  actions in the same group with a *different* stance
                    contradict each other; only the higher-priority one is kept
    stance          position the action takes inside its conflict group
    subsumed_by     more general actions that make this one redundant
    """

    variants: tuple[str, ...]
    conflict_group: str | None = None
    stance: str | None = None
    subsumed_by: tuple[str, ...] = ()


ACTIONS: dict[str, ActionTemplate] = {
    # --- water management ---------------------------------------------------
    "monitor_soil_moisture": ActionTemplate((
        "monitor soil moisture regularly",
        "check soil moisture levels frequently, especially in the root zone",
    )),
    "plan_irrigation": ActionTemplate((
        "consider irrigation based on crop requirements",
        "plan irrigation according to the water needs of each crop",
    ), conflict_group="irrigation", stance="irrigate"),
    "irrigate_cool_hours": ActionTemplate((
        "schedule any irrigation for the early morning or evening to reduce evaporation losses",
        "irrigate during cooler hours, such as early morning or evening, where irrigation is needed",
    ), conflict_group="irrigation", stance="irrigate"),
    "postpone_irrigation": ActionTemplate((
        "postpone irrigation until the soil begins to dry",
        "avoid unnecessary irrigation while the soil is moist",
    ), conflict_group="irrigation", stance="hold"),
    "apply_mulch": ActionTemplate((
        "use mulching to conserve soil moisture where practical",
        "apply mulch around plants to reduce moisture loss from the soil",
    )),
    "watch_wilting": ActionTemplate((
        "watch crops for early signs of wilting",
        "look out for leaf curling or wilting during the afternoon",
    )),
    "avoid_overhead_irrigation": ActionTemplate((
        "avoid overhead irrigation that keeps foliage wet",
        "prefer drip or furrow irrigation over sprinklers to keep leaves dry",
    ), subsumed_by=("postpone_irrigation",)),  # no irrigation at all already covers it
    # --- drainage and rain ---------------------------------------------------
    "check_drainage": ActionTemplate((
        "check field drainage channels and clear any blockages",
        "ensure that drainage channels are open so excess water can leave the field",
    )),
    "check_drainage_low_lying": ActionTemplate((
        "check drainage in low-lying parts of the field",
        "make sure low-lying areas can drain freely",
    ), subsumed_by=("check_drainage",)),
    "postpone_fertiliser": ActionTemplate((
        "postpone fertiliser application until the heavy rain has passed",
        "delay fertiliser and manure application to reduce nutrient loss through runoff",
    ), conflict_group="fertiliser", stance="hold"),
    "protect_harvested_produce": ActionTemplate((
        "move harvested produce and stored grain to dry, covered storage",
        "keep harvested produce and inputs such as seed and fertiliser under cover",
    )),
    "time_spraying_dry_spells": ActionTemplate((
        "time any spraying for dry intervals so products are not washed off",
        "avoid spraying shortly before rain is expected",
    ), conflict_group="spraying", stance="time"),
    # --- field operations ----------------------------------------------------
    "avoid_field_operations": ActionTemplate((
        "avoid using heavy machinery on wet or storm-affected fields",
        "postpone non-essential field operations until conditions improve",
    ), conflict_group="field_work", stance="hold"),
    "continue_routine_operations": ActionTemplate((
        "continue routine field operations such as weeding and fertiliser application as planned",
        "carry on with planned field work, including weeding and nutrient management",
    ), conflict_group="field_work", stance="go"),
    "use_window_for_sowing": ActionTemplate((
        "make use of the conditions for planned sowing or transplanting",
        "consider carrying out planned sowing or transplanting while conditions are suitable",
    ), conflict_group="field_work", stance="go"),
    "harvest_mature_crops": ActionTemplate((
        "harvest mature crops early where this is practical, to limit storm losses",
        "consider bringing forward the harvest of crops that are already mature",
    )),
    # --- wind ----------------------------------------------------------------
    "secure_structures": ActionTemplate((
        "secure greenhouses, shade nets, polytunnels and other light structures",
        "fasten or reinforce greenhouse covers, shade nets and storage sheds",
    )),
    "check_crop_supports": ActionTemplate((
        "check crop support structures such as stakes, trellises and props",
        "inspect and strengthen stakes and trellises for tall or climbing crops",
    )),
    "avoid_spraying_wind": ActionTemplate((
        "avoid spraying pesticides or fertilisers in windy conditions to prevent drift",
        "postpone spraying until winds ease, as drift reduces effectiveness and can harm nearby crops",
    ), conflict_group="spraying", stance="avoid"),
    "check_windbreaks": ActionTemplate((
        "maintain windbreaks or shade nets to reduce drying of crops",
        "check that windbreaks and shelter belts are intact",
    )),
    "use_spray_window": ActionTemplate((
        "use the calm, dry conditions for planned pesticide or foliar applications, following label instructions",
        "carry out planned spraying while winds are low, following product label instructions",
    ), conflict_group="spraying", stance="go"),
    # --- heat ---------------------------------------------------------------
    "avoid_midday_work": ActionTemplate((
        "avoid strenuous field work during the hottest part of the day",
        "plan field work for the early morning or late afternoon",
    )),
    "livestock_shade_water": ActionTemplate((
        "provide shade and a steady supply of clean drinking water for livestock",
        "make sure animals have access to shade, ventilation and fresh water",
    )),
    "watch_heat_symptoms": ActionTemplate((
        "watch crops for signs of heat stress such as leaf scorch or flower drop",
        "inspect crops for heat damage, including scorched leaves and dropped flowers",
    )),
    "worker_heat_safety": ActionTemplate((
        "ensure farm workers take regular breaks in the shade and drink enough water",
        "schedule rest breaks and drinking water for people working outdoors",
    )),
    # --- cold ---------------------------------------------------------------
    "protect_from_frost": ActionTemplate((
        "cover frost-sensitive crops and nursery seedlings overnight",
        "protect sensitive crops and seedlings with covers or mulch during cold nights",
    )),
    "evening_light_irrigation": ActionTemplate((
        "consider light irrigation in the evening, a practice commonly used to reduce frost damage",
        "consider a light evening irrigation, which can help moderate ground temperatures",
    ), conflict_group="irrigation", stance="irrigate"),
    "protect_livestock_cold": ActionTemplate((
        "keep livestock sheltered from cold winds overnight",
        "provide dry bedding and shelter for animals during cold nights",
    )),
    "monitor_cold_sensitive": ActionTemplate((
        "monitor the growth of cold-sensitive crops",
        "keep an eye on cold-sensitive crops for slowed growth or discolouration",
    )),
    "delay_warm_season_sowing": ActionTemplate((
        "consider delaying the sowing of warm-season crops until temperatures rise",
        "wait for warmer conditions before sowing warm-season crops",
    )),
    # --- disease ------------------------------------------------------------
    "scout_fungal_disease": ActionTemplate((
        "monitor crops closely for early signs of fungal disease, such as leaf spots or mildew",
        "inspect leaves regularly for spots, mould or mildew",
    )),
    "improve_air_circulation": ActionTemplate((
        "improve air circulation by avoiding overcrowding and removing weeds",
        "reduce canopy humidity by thinning dense growth and controlling weeds",
    )),
    "follow_disease_guidance": ActionTemplate((
        "follow local agricultural guidance on preventive disease management",
        "consult local extension services about suitable preventive disease control",
    )),
}


# ==========================================================================
# Discourse-level templates
# ==========================================================================

# Overview: introduces all four values (first mention of each entity).
OVERVIEW_TEMPLATES = (
    "{subject_cap} {verb} {temp_desc}, {rain_desc}, {humidity_desc} and {wind_desc}.",
    "According to {subject}, the weather is characterised by {temp_desc}, {rain_desc}, "
    "{humidity_desc} and {wind_desc}.",
)

# Connectives that link successive condition sentences into a paragraph.
ADDITIVE_CONNECTIVES = ("In addition,", "Furthermore,", "At the same time,", "Moreover,")
CONTRASTIVE_CONNECTIVES = ("On a more positive note,", "On the positive side,")

NO_CONCERN_SENTENCE = (
    "No significant weather-related concerns were identified for these conditions under the "
    "configured rules."
)
NO_ACTION_SENTENCE = (
    "Farmers can continue with routine operations while keeping an eye on changes in the weather."
)

# Action paragraph: one intro per priority, depending on its position.
PRIORITY_INTROS: dict[str, dict[str, tuple[str, ...]]] = {
    "High": {
        "first": (
            "As a priority, farmers are advised to {actions}.",
            "Farmers are strongly advised to {actions}.",
        ),
        "continue": (
            "It is equally important to {actions}.",
            "They should also {actions}.",
        ),
    },
    "Medium": {
        "first": (
            "Farmers are advised to {actions}.",
            "It is advisable to {actions}.",
        ),
        "subsequent": (
            "It is also advisable to {actions}.",
            "Farmers should also {actions}.",
        ),
        "continue": (
            "They should also {actions}.",
            "It would also help to {actions}.",
        ),
    },
    "Low": {
        "first": (
            "Farmers can {actions}.",
            "Where practical, farmers may {actions}.",
        ),
        "subsequent": (
            "Where practical, farmers may also {actions}.",
            "As lower-priority measures, farmers can {actions}.",
        ),
        "continue": (
            "They may also {actions}.",
            "It may also be useful to {actions}.",
        ),
    },
}
# "High" is always the first group if present, so it needs no "subsequent".
PRIORITY_INTROS["High"]["subsequent"] = PRIORITY_INTROS["High"]["first"]

# Maximum number of actions aggregated into one sentence.
MAX_ACTIONS_PER_SENTENCE = 3

# Headline construction.
HEADLINE_PREFIX = {
    "High": "Weather Alert",
    "Medium": "Weather Advisory",
    "Low": "Weather Watch",
    "Favourable": "Favourable Conditions",
    "None": "Weather Update",
}
NO_CONCERN_HEADLINE = "No Significant Concerns"

DISCLAIMER_TEMPLATES = (
    "This advisory was generated automatically from {source} using rule-based logic and "
    "illustrative thresholds. The recommendations are general guidance, not guaranteed outcomes: "
    "actual needs depend on crop type, growth stage, soil conditions and location, so please "
    "follow local agricultural guidance before making major decisions.",
)
