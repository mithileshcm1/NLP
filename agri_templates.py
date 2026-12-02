"""
agri_templates.py - Linguistic resources for the detailed agricultural report.

Like advisory_templates.py, this file holds only language. Each entry is a
tuple of alternative templates; report_nlg.py picks one with a seeded random
generator and fills its slots. Slots use str.format syntax.

Common slots: {crop} crop display name, {crop_l} lower-case crop name,
{place}, {season}, and factor-specific values (already formatted with units).
"""

from __future__ import annotations

# ---------------------------------------------------------------- report title
TITLE = "Agricultural Advisory for {place}"

# ------------------------------------------------------------------- decision
DECISION_OPENERS = {
    "START": (
        "Planting {crop_l} can be considered now.",
        "Conditions currently support planting {crop_l}.",
    ),
    "PRECAUTIONS": (
        "Planting {crop_l} can be considered, provided the precautions below are followed.",
        "{crop} can be planted now, but only with the precautions described below.",
    ),
    "WAIT": (
        "It is advisable to wait before planting {crop_l}.",
        "Planting {crop_l} should be postponed for now.",
    ),
    "INSUFFICIENT": (
        "There is not enough information to make a reliable planting recommendation.",
        "A responsible planting decision cannot be made with the information currently available.",
    ),
}
DECISION_HEADLINES = {
    "START": "Start planting {crop_l}",
    "PRECAUTIONS": "Plant {crop_l} with precautions",
    "WAIT": "Wait before planting {crop_l}",
    "INSUFFICIENT": "Insufficient information to decide",
}
INSUFFICIENT_DETAIL = (
    "The decision needs {missing}. Once this is available the system can weigh temperature, rainfall, "
    "soil moisture, wind and the crop's requirements together.",
)
CONFIDENCE_SENTENCE = (
    "Confidence in this assessment is {confidence_l}, because it relies on {basis}.",
)
SUPPORT_INTRO = ("Several factors are favourable.", "Some factors work in favour of planting.")
CAUTION_INTRO = ("However, some points need attention.", "There are also points that need care.")
BLOCK_INTRO = ("The main reasons to wait are as follows.", "The following factors argue against planting now.")
UNKNOWN_INTRO = ("Some information is missing.",)
DECISION_CLOSING = (
    "Planting suitability also depends on the variety, local sowing windows and field conditions, so "
    "confirm the timing with your nearest Krishi Vigyan Kendra (KVK) or agriculture officer.",
)

FACTOR_TEMPLATES: dict[str, tuple[str, ...]] = {
    "SEASON_MATCH": (
        "{crop} is normally grown in the {season} season, which matches the current season.",
        "The current {season} season is a normal growing season for {crop_l}.",
    ),
    "SEASON_MISMATCH": (
        "{crop} is usually grown in the {crop_seasons} season, not in the current {season} season.",
        "The current {season} season is outside the usual {crop_seasons} season for {crop_l}.",
    ),
    "TEMP_OPTIMAL": (
        "The mean temperature expected over the coming days, about {mean}, lies within the indicative "
        "{lo}–{hi} range used for {crop_l}.",
        "Expected mean temperatures of about {mean} fall inside the indicative {lo}–{hi} range for {crop_l}.",
    ),
    "TEMP_MARGINAL": (
        "The expected mean temperature of about {mean} is slightly {direction} the indicative {lo}–{hi} range "
        "for {crop_l}, so germination and early growth may be slower.",
    ),
    "TEMP_UNSUITABLE": (
        "The expected mean temperature of about {mean} is well {direction} the indicative {lo}–{hi} range for "
        "{crop_l}.",
    ),
    "HEAT_AHEAD": (
        "Daily maximum temperatures may reach {temp_max}, above the {limit} level at which {crop_l} can suffer "
        "heat stress.",
    ),
    "FROST_AHEAD": (
        "Night temperatures may fall to {temp_min} on {nights}, which could cause frost damage to young plants.",
    ),
    "HEAVY_RAIN_TOLERANT": (
        "Heavy rain of up to {max_rain} in a day is forecast. {crop} tolerates wet fields, but bunds and "
        "drainage should be checked.",
    ),
    "HEAVY_RAIN": (
        "Heavy rain of up to {max_rain} in a day is forecast, which could waterlog fields and damage "
        "germinating seed.",
        "The forecast includes heavy rain (up to {max_rain} in a day), so newly sown fields could become "
        "waterlogged.",
    ),
    "WET_WEEK": (
        "About {total} of rain is forecast over {rainy_days} rainy days. Even without a single very heavy day, "
        "this could saturate the soil and waterlog low-lying parts of the field.",
    ),
    "WET_WEEK_TOLERANT": (
        "About {total} of rain is forecast over {rainy_days} rainy days, which suits {crop_l} if bunds hold the "
        "water and excess can drain.",
    ),
    "RAIN_SUPPORTS": (
        "About {total} of rain is forecast over {rainy_days} rainy days, which could support germination and "
        "early growth.",
        "The expected {total} of rain across {rainy_days} rainy days should help sowing, provided fields "
        "drain well.",
    ),
    "DRY_IRRIGATED": (
        "Little rain ({total}) is expected over the week, so sowing will rely on pre-sowing irrigation, which "
        "you have reported as available.",
    ),
    "DRY_LOW_NEED": (
        "Little rain ({total}) is expected. {crop} needs relatively little water, but a pre-sowing irrigation "
        "may still be needed if the soil is dry.",
    ),
    "DRY_RAINFED": (
        "Little rain ({total}) is expected and the field {irrigation_phrase}, so the soil may not hold enough "
        "moisture for seeds to germinate.",
    ),
    "SOIL_MOISTURE_UNKNOWN": (
        "Soil-moisture estimates are not available, so check the soil by hand before sowing.",
    ),
    "SOIL_DRY": (
        "Model estimates suggest the topsoil is dry (about {sm} m³/m³ at 3–9 cm depth).",
    ),
    "SOIL_WET": (
        "Model estimates suggest the topsoil is very wet (about {sm} m³/m³ at 3–9 cm depth).",
    ),
    "SOIL_MOIST": (
        "Model estimates suggest the topsoil currently holds moisture (about {sm} m³/m³ at 3–9 cm depth).",
    ),
    "SOIL_TYPE_UNKNOWN": (
        "Your soil type was not provided, so soil suitability could not be checked.",
    ),
    "SOIL_POOR_MATCH": ("{soil} soils are generally not well suited to {crop_l}.",),
    "SOIL_GOOD_MATCH": ("{soil} soils are generally suitable for {crop_l}.",),
    "WIND_AHEAD": (
        "Winds of up to {max_wind} are forecast on {days}, which may damage young plants.",
    ),
    "HUMID_DISEASE": (
        "Average humidity of about {humidity} could encourage seedling diseases.",
    ),
    "NOT_MAJOR_STATE": (
        "{state} is not among the major producing states for {crop_l} in national statistics, so check local "
        "suitability and varieties with your KVK.",
    ),
}

# --------------------------------------------------------------- crop reasons
CROP_CATEGORY_OPENERS = {
    "highly": (
        "{crop} appears highly suitable for {place} at this time.",
        "{crop} is a strong candidate for {place} under current conditions.",
    ),
    "moderately": (
        "{crop} is moderately suitable for {place} at present.",
        "{crop} could be grown in {place}, with some limitations.",
    ),
    "avoid": (
        "{crop} is best avoided for now.",
        "{crop} is not recommended at this time.",
    ),
}
CROP_REASON_TEMPLATES: dict[tuple[str, bool], tuple[str, ...]] = {
    ("SEASON", True): ("it is a normal {season} crop",),
    ("SEASON", False): ("it is grown in the {crop_seasons} season rather than the current {season} season",),
    ("REGION", True): ("{state} is one of its major producing states",),
    ("REGION", False): ("{state} is not among its major producing states",),
    ("TEMPERATURE", True): ("the expected temperature (about {mean}) suits it",),
    ("TEMPERATURE", False): ("the expected temperature (about {mean}) is {fit_phrase} its indicative "
                             "{lo}–{hi} range",),
    ("WATER", True): ("its water needs can be met under your conditions",),
    ("WATER", False): ("it needs plenty of water, which is hard to provide under rainfed conditions",),
    ("WATERLOGGING", False): ("it is sensitive to the waterlogging that the forecast heavy rain could cause",),
    ("FROST", False): ("it is sensitive to the frost forecast in the coming nights",),
    ("SOIL", True): ("{soil} soils suit it",),
    ("SOIL", False): ("{soil} soils are not ideal for it",),
}
CROP_WHY_POSITIVE = ("This is because {reasons}.", "In its favour, {reasons}.")
CROP_WHY_NEGATIVE = ("On the other hand, {reasons}.", "However, {reasons}.")
CROP_WHY_AVOID = ("This is mainly because {reasons}.",)
CROP_TIMING = {
    "START": ("Planting can begin now if field conditions are right.",),
    "PRECAUTIONS": ("Planting is possible now with precautions.",),
    "WAIT": ("Even so, it is better to wait before planting.", "For now, sowing should wait for better conditions."),
    "INSUFFICIENT": ("The timing of planting could not be assessed without a forecast.",),
}
NO_CROP_LOCATION = (
    "Crop recommendations depend on the region, so please select your state (and enter your village or "
    "district) to see crops suited to your area.",
)
NO_CROP_OUTSIDE_INDIA = (
    "The crop knowledge base in this tool covers Indian states only, so regional crop recommendations are "
    "not available for locations outside India. Please consult your local agricultural extension service.",
)
NO_HIGH_CROPS = (
    "None of the crops in the knowledge base is rated highly suitable under the current conditions.",
)
AVOID_INTRO = (
    "The following crops are not recommended for planting at this time.",
)
NO_AVOID = ("No crop in the knowledge base needs to be avoided purely because of season or temperature.",)

# ------------------------------------------------------------------- outlook
OUTLOOK_RAIN = {
    "rain": (
        "Over the next {horizon} days, about {total} of rain is forecast across {rainy_days} rainy "
        "{rainy_word}, with the wettest day on {wettest_day} ({max_rain}, classed by IMD as {imd}).",
    ),
    "dry": (
        "Little or no rain is forecast for the next {horizon} days (about {total} in total), and the longest "
        "dry spell lasts {dry_spell} days.",
    ),
}
OUTLOOK_TEMP = (
    "Daytime maximum temperatures range up to {temp_max}, with night-time minimums down to {temp_min}; the "
    "trend in maximum temperature is {trend}.",
)
OUTLOOK_HUMIDITY_WIND = (
    "Average humidity is about {humidity} ({hum_trend}), and the strongest winds reach about {max_wind} "
    "({wind_trend}).",
)
OUTLOOK_24H = (
    "Model estimates show about {prev} of rain in the previous 24 hours, and about {next} is forecast for the "
    "next 24 hours.",
)
OUTLOOK_24H_MISSING = ("Rainfall totals for the previous and next 24 hours are not available.",)
OBSERVATION_NOTE = (
    "All values come from the {provider} weather model. The previous-24-hour figure is a model estimate, not "
    "a rain-gauge observation, and forecasts become less certain further ahead. For official forecasts and "
    "warnings, refer to the India Meteorological Department (IMD).",
)
IMPLICATION_TEMPLATES: dict[str, tuple[str, ...]] = {
    "WATERLOGGING_AHEAD": (
        "The rain expected around {wettest} could cause waterlogging in low-lying or poorly drained fields, so "
        "sowing just before it is risky.",
    ),
    "SOWING_RAIN_SUPPORT": (
        "The expected rainfall could provide useful soil moisture for sowing, provided fields drain well.",
    ),
    "DRY_SPELL_AHEAD": (
        "A dry spell of about {dry_spell} days means rainfed sowing would depend on stored soil moisture.",
    ),
    "IRRIGATION_DEMAND": (
        "With {hot_days} hot {hot_word} (up to {temp_max}) and little rain, crop water demand will rise and "
        "irrigation needs will increase.",
    ),
    "WIND_YOUNG_PLANTS": (
        "Strong winds on {wind_days} {wind_word} (up to {max_wind}) could damage young plants and make spraying "
        "ineffective.",
    ),
    "FROST_NIGHTS": (
        "Cold nights down to {temp_min} could bring frost to sensitive seedlings.",
    ),
    "TEMPERATURE_TREND": (
        "Temperatures are {trend} through the week, which should be considered when timing sowing.",
    ),
}
NO_OUTLOOK = (
    "No 7-day forecast is available for this advisory. Fetch an Open-Meteo forecast for your location to "
    "include the weekly outlook.",
)

# ----------------------------------------------------------------- irrigation
IRRIGATION_TEMPLATES = {
    "rainfed_dry": (
        "Your field is rainfed and little rain is expected, so avoid sowing until adequate soil moisture is "
        "available, and conserve existing moisture with mulching or shallow tillage.",
    ),
    "rainfed_wet": (
        "Your field is rainfed; the expected rainfall of about {total} should supply moisture, so focus on "
        "drainage rather than water supply.",
    ),
    "rainfed_moderate": (
        "Your field is rainfed. Expected rainfall of about {total} may be enough for sowing but not for the "
        "whole crop, so plan moisture conservation.",
    ),
    "irrigated_dry": (
        "Little rain is expected, so plan irrigation. Irrigate in the early morning or evening to reduce "
        "evaporation losses, and give a pre-sowing irrigation if the soil is dry.",
    ),
    "irrigated_wet": (
        "With about {total} of rain forecast, postpone irrigation and check whether rain meets the crop's needs "
        "before irrigating again.",
    ),
    "irrigated_moderate": (
        "Rain of about {total} is forecast. Irrigate only if the soil dries out between rain events.",
    ),
    "heat": (
        "Hot days up to {temp_max} will raise crop water demand, so check soil moisture more often.",
    ),
    "crop_need": (
        "For {crop_l}, FAO gives an indicative seasonal water need of {need_lo}–{need_hi} mm "
        "(sensitivity to drought: {drought}).",
    ),
    "crop_need_qualitative": (
        "{crop} has a {level} water requirement and is often grown on stored soil moisture.",
    ),
    "soil_moisture": (
        "The model estimate of topsoil moisture is about {sm} m³/m³; confirm it in the field by checking whether "
        "the soil forms a ball when pressed.",
    ),
    "no_forecast": (
        "Without a forecast, irrigation advice is limited to the current conditions; check soil moisture "
        "regularly and irrigate according to crop stage.",
    ),
}

# ------------------------------------------------------------------ nutrients
NUTRIENT_CROP_INTRO = (
    "For {crop_l}, the nutrients to plan for are {nutrients}.",
    "The key nutrients for {crop_l} are {nutrients}.",
)
NUTRIENT_SENTENCE = (
    "{name} ({symbol}) is {role}, and it matters because {why}. It is usually applied {timing}. Typical "
    "methods are to {methods}. As a precaution, {precautions}.",
)
NUTRIENT_CROP_NOTE = ("For {crop_l} specifically, {note}",)
LEGUME_NOTE = (
    "{crop} is a legume that fixes atmospheric nitrogen with root-nodule bacteria, so high nitrogen doses are "
    "unnecessary; seed inoculation with Rhizobium is commonly recommended.",
)
SOIL_TEST_UNKNOWN = (
    "No soil test results were provided, so this section gives general educational guidance only. Exact "
    "application rates per acre or hectare require a soil test. Get a Soil Health Card from your local soil "
    "testing laboratory or agriculture office and follow its crop-specific recommendations, or the package "
    "of practices of your state agricultural university.",
)
SOIL_TEST_KNOWN_TYPE = (
    "Knowing that your soil is {soil} helps, but it does not replace a soil test. Exact application rates "
    "require soil test values, for example from a Soil Health Card, together with your state's package of "
    "practices.",
)
OVERUSE_NOTE = (
    "Apply only the nutrients your soil actually lacks: unnecessary fertiliser raises costs, can harm soil "
    "health and pollutes water.",
)

# ------------------------------------------------------------------- products
PRODUCT_DISTINCTION = (
    "The nutrient recommendations above say what the crop needs. The products below are examples of "
    "fertiliser grades that supply those nutrients. Brands are listed alphabetically and are not ranked, and "
    "only products whose composition was confirmed on the manufacturer's website are named. Check the label, "
    "the price and local availability with a licensed dealer.",
)
PRODUCT_SENTENCE = (
    "{type_name} ({composition}) can supply {covers}. {reason}",
    "For {covers}, consider {article} {type_name_l} ({composition}). {reason}",
)
PRODUCT_BRANDS = ("Verified products of this grade include {brands}.",)
PRODUCT_GENERIC = (
    "No branded product of this grade could be verified for this tool, so choose any product that meets the "
    "Fertiliser (Control) Order specification from a licensed dealer.",
)

# ---------------------------------------------------------------- precautions
PRECAUTION_GENERAL = (
    "Treat this advisory as general guidance, not a guaranteed outcome or professional agronomic "
    "advice. Actual decisions depend on your crop variety, soil, irrigation and local conditions.",
)

# -------------------------------------------------------- seven-day actions
DAY_ACTION_TEMPLATES: dict[str, tuple[str, ...]] = {
    "heavy_rain": ("Heavy rain is expected: keep drainage channels open, postpone sowing and fertiliser "
                   "application, and protect harvested produce.",),
    "moderate_rain": ("Moderate rain is expected: avoid spraying and fertiliser top-dressing just before rain, "
                      "and check field drainage.",),
    "light_rain": ("Light rain is expected: use the moisture for sowing or transplanting where planned, and "
                   "time any spraying for dry intervals.",),
    "hot": ("Hot weather is expected: irrigate in the early morning or evening, mulch where possible, and provide "
            "shade and water for livestock.",),
    "windy": ("Strong winds are expected: avoid spraying, and stake or support young and tall plants.",),
    "frost": ("Frost risk on cold nights: cover sensitive seedlings and consider a light evening irrigation.",),
    "dry": ("Dry weather is expected: monitor soil moisture, carry out field preparation, and plan irrigation "
            "if needed.",),
}
DAY_FIRST_ACTION = {
    "START": "Prepare the seedbed and begin sowing {crop_l} while conditions are suitable.",
    "PRECAUTIONS": "Prepare the field and sow {crop_l} only where the precautions above can be met.",
    "WAIT": "Keep seed and inputs ready but delay sowing {crop_l}; reassess as the forecast changes.",
    "INSUFFICIENT": "Collect the missing information listed above before deciding on sowing.",
}

# ---------------------------------------------------------------- assessment
ASSESSMENT_OPENERS = (
    "This advisory covers {place} during the {season} season{season_note}.",
)
ASSESSMENT_DECISION = {
    "START": ("The overall planting outlook is favourable for {crop_l}.",),
    "PRECAUTIONS": ("Planting {crop_l} is possible, with precautions.",),
    "WAIT": ("The overall recommendation is to wait before planting {crop_l}.",),
    "INSUFFICIENT": ("A firm planting recommendation cannot yet be made because information is missing.",),
}
ASSESSMENT_CROPS = (
    "The most suitable crops from the knowledge base are {crops}.",
    "Crops that fit the current season and region best include {crops}.",
)
ASSESSMENT_RISKS = (
    "The main weather concerns are {risks}.",
)
ASSESSMENT_NO_RISKS = (
    "No major weather risks were identified for the coming days.",
)
ASSESSMENT_DATA = (
    "The assessment combines {source} with the farm details you provided.",
)
SOURCE_PHRASES = {
    "forecast": "Open-Meteo weather-model forecasts for {place}",
    "current": "the latest Open-Meteo weather-model data for {place}",
    "manual": "manually entered weather values",
    "sample": "an illustrative sample scenario (not real observations)",
}
