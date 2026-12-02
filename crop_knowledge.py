"""
crop_knowledge.py - Curated crop knowledge base for Indian field crops.

Sources (see references.py):
* water need (mm per season) and drought sensitivity: FAO Irrigation Water
  Management Training Manual 3, Table 14 (FAO_IWM3). Values marked
  `water_source="qualitative"` are not in that table and are described in
  words only.
* growing period (days): FAO_IWM3 Table 6 where available.
* temperature ranges: INDICATIVE optimum mean-temperature ranges used by this
  tool, based on general crop-requirement sources such as FAO ECOCROP. They
  are screening values, not precise physiological limits.
* seasons and major producing states: Indian cropping calendar and
  Agricultural Statistics at a Glance (DES). Lists are not exhaustive.

This is educational screening information. Varieties, sowing windows and
practices are state-specific; always confirm with the state agricultural
university, KVK or Department of Agriculture.
"""

from __future__ import annotations

from dataclasses import dataclass


@dataclass(frozen=True)
class CropProfile:
    key: str
    name: str
    local_name: str
    group: str                          # cereal / millet / pulse / oilseed / fibre / vegetable
    seasons: tuple[str, ...]            # kharif / rabi / zaid
    season_note: str
    temp_optimum: tuple[float, float]   # indicative optimum mean temperature (°C)
    heat_sensitive_above: float         # daily max above which heat stress is a concern (°C)
    frost_sensitive: bool
    water_need: tuple[int, int] | None  # mm per growing season (FAO_IWM3) or None
    water_level: str                    # low / medium / high
    drought_sensitivity: str
    water_source: str                   # "FAO_IWM3" or "qualitative"
    growing_days: tuple[int, int] | None
    waterlogging_tolerance: str         # tolerant / moderate / sensitive
    suitable_soils: tuple[str, ...]     # keys from agri_context.SOIL_TYPES
    poor_soils: tuple[str, ...]
    soil_note: str
    rainfall_note: str
    precautions: tuple[str, ...]
    major_states: tuple[str, ...]
    nutrient_focus: tuple[str, ...]     # keys into nutrient_knowledge.NUTRIENTS
    nutrient_notes: dict[str, str]      # crop-specific remarks per nutrient
    legume: bool
    references: tuple[str, ...]


CROPS: tuple[CropProfile, ...] = (
    CropProfile(
        "rice", "Rice", "Dhan / paddy", "cereal", ("kharif",),
        "Mainly a kharif crop; some eastern and southern states also grow rabi/boro or summer rice under irrigation.",
        (20, 35), 38, False, (450, 700), "high", "high", "FAO_IWM3", (90, 150), "tolerant",
        ("alluvial", "clay", "loamy"), ("sandy",),
        "Grows best on clayey or loamy soils that hold standing water; light sandy soils lose water quickly.",
        "Needs plentiful, well-distributed rainfall or assured irrigation. FAO's 450-700 mm covers crop "
        "evapotranspiration only; puddled paddy fields need extra water for land preparation and percolation.",
        ("Do not transplant into fields that cannot hold water if irrigation is unavailable.",
         "Watch for blast and other fungal diseases during long humid spells."),
        ("West Bengal", "Uttar Pradesh", "Punjab", "Andhra Pradesh", "Telangana", "Odisha", "Chhattisgarh",
         "Tamil Nadu", "Bihar", "Assam"),
        ("N", "P", "K", "Zn"),
        {"N": "Apply in splits (basal and top-dressings) because flooded soils lose nitrogen easily.",
         "Zn": "Zinc deficiency is common in lowland rice soils; a soil test shows whether zinc is needed."},
        False, ("FAO_IWM3", "ICAR_IIRR", "DES", "FAO_PNFS"),
    ),
    CropProfile(
        "wheat", "Wheat", "Gehun", "cereal", ("rabi",),
        "A rabi crop sown as temperatures fall after the monsoon and harvested in spring.",
        (15, 25), 32, False, (450, 650), "medium", "low-medium", "FAO_IWM3", (120, 150), "sensitive",
        ("alluvial", "loamy", "black"), ("sandy",),
        "Well-drained loam or clay-loam soils; alluvial soils of the Indo-Gangetic plains are typical.",
        "Grown mostly under irrigation in winter; heavy rain at sowing can delay field preparation.",
        ("Late sowing exposes grain filling to rising spring temperatures, which can reduce yield.",
         "Avoid waterlogging after irrigation or rain, especially in the first weeks."),
        ("Uttar Pradesh", "Madhya Pradesh", "Punjab", "Haryana", "Rajasthan", "Bihar", "Gujarat"),
        ("N", "P", "K", "Zn", "S"),
        {"N": "Usually split between sowing and the first irrigations.",
         "Zn": "Zinc deficiency occurs in some wheat soils; follow soil-test advice."},
        False, ("FAO_IWM3", "ICAR_IIWBR", "DES", "FAO_PNFS"),
    ),
    CropProfile(
        "maize", "Maize", "Makka", "cereal", ("kharif", "rabi", "zaid"),
        "Grown in kharif across most states; rabi and spring maize are grown where irrigation is available.",
        (18, 32), 38, True, (500, 800), "medium", "medium-high", "FAO_IWM3", (125, 180), "sensitive",
        ("alluvial", "loamy", "red", "black"), ("clay",),
        "Deep, well-drained loamy soils; maize is sensitive to waterlogging, especially when young.",
        "Needs moisture at tasselling and silking; standing water for even a few days can damage seedlings.",
        ("Ensure field drainage before sowing in the rainy season.",
         "Protect young plants from waterlogging and from lodging in strong winds."),
        ("Karnataka", "Madhya Pradesh", "Maharashtra", "Bihar", "Tamil Nadu", "Telangana", "Rajasthan",
         "Uttar Pradesh", "Andhra Pradesh"),
        ("N", "P", "K", "Zn"),
        {"N": "Maize has a high nitrogen demand; split applications match uptake.",
         "Zn": "Maize is sensitive to zinc deficiency on low-zinc soils."},
        False, ("FAO_IWM3", "ICAR", "DES", "FAO_PNFS"),
    ),
    CropProfile(
        "sorghum", "Sorghum", "Jowar", "millet", ("kharif", "rabi"),
        "Kharif jowar is widespread; rabi jowar is important on the moisture-retentive black soils of the Deccan.",
        (25, 35), 40, True, (450, 650), "low", "low", "FAO_IWM3", (120, 130), "moderate",
        ("black", "red", "loamy", "alluvial"), (),
        "Adapted to a wide range of soils, including black soils that store moisture for rabi crops.",
        "Relatively drought tolerant; suited to rainfed areas with moderate rainfall.",
        ("Use locally recommended varieties for the season (kharif and rabi types differ).",),
        ("Maharashtra", "Karnataka", "Rajasthan", "Madhya Pradesh", "Tamil Nadu", "Telangana"),
        ("N", "P"),
        {"N": "Moderate nitrogen needs; responsive where moisture is adequate."},
        False, ("FAO_IWM3", "ICAR", "DES", "FAO_PNFS"),
    ),
    CropProfile(
        "pearl_millet", "Pearl millet", "Bajra", "millet", ("kharif", "zaid"),
        "Mainly kharif; summer bajra is grown under irrigation in parts of Gujarat and Rajasthan.",
        (25, 35), 42, True, (450, 650), "low", "low", "FAO_IWM3", (105, 140), "sensitive",
        ("sandy", "loamy", "red", "alluvial"), ("clay",),
        "Suited to light, sandy and well-drained soils of arid and semi-arid areas; not to waterlogged land.",
        "One of the most drought-tolerant cereals; suited to low and erratic rainfall.",
        ("Avoid low-lying fields where water stagnates.",),
        ("Rajasthan", "Uttar Pradesh", "Haryana", "Gujarat", "Madhya Pradesh", "Maharashtra"),
        ("N", "P"),
        {"N": "Low to moderate requirement; apply according to rainfall and soil test."},
        False, ("FAO_IWM3", "ICAR", "DES", "FAO_PNFS"),
    ),
    CropProfile(
        "groundnut", "Groundnut", "Moongphali", "oilseed", ("kharif", "rabi", "zaid"),
        "Kharif groundnut is rainfed in most areas; rabi and summer crops are grown with irrigation in some states.",
        (22, 32), 38, True, (500, 700), "medium", "low-medium", "FAO_IWM3", (130, 140), "sensitive",
        ("red", "sandy", "loamy", "alluvial"), ("clay",),
        "Light, well-drained sandy loam or red soils; loose soil helps pegs enter the ground.",
        "Needs moisture at flowering and pegging; excess water and heavy soils hinder pod development.",
        ("Avoid heavy clay soils that crust and harden around pods.",
         "Ensure good drainage; waterlogging favours root and pod rots."),
        ("Gujarat", "Rajasthan", "Tamil Nadu", "Andhra Pradesh", "Karnataka", "Madhya Pradesh", "Maharashtra"),
        ("P", "K", "Ca", "S", "B"),
        {"N": "As a legume it fixes nitrogen; only a small starter dose is usually advised.",
         "Ca": "Calcium in the pegging zone is needed for pod filling; gypsum is commonly applied around "
               "flowering/pegging.",
         "S": "Sulphur supports oil formation."},
        True, ("FAO_IWM3", "ICAR_DGR", "DES", "FAO_PNFS"),
    ),
    CropProfile(
        "soybean", "Soybean", "Soyabean", "oilseed", ("kharif",),
        "A kharif crop sown after the monsoon is established, mainly in central India.",
        (20, 32), 38, True, (450, 700), "medium", "low-medium", "FAO_IWM3", (135, 150), "sensitive",
        ("black", "loamy", "alluvial"), ("sandy",),
        "Well-drained loam and black soils; seeds and seedlings are sensitive to waterlogging.",
        "Sow only after sufficient monsoon rain has wetted the soil; standing water after sowing harms emergence.",
        ("Use seed treatment and Rhizobium inoculation as recommended locally.",
         "Make drainage channels in heavy soils before sowing."),
        ("Madhya Pradesh", "Maharashtra", "Rajasthan", "Karnataka", "Telangana"),
        ("P", "K", "S"),
        {"N": "As a legume, soybean fixes nitrogen with Rhizobium; high nitrogen doses are unnecessary.",
         "S": "Sulphur is important for oilseeds and protein formation."},
        True, ("FAO_IWM3", "ICAR", "DES", "FAO_PNFS"),
    ),
    CropProfile(
        "cotton", "Cotton", "Kapas", "fibre", ("kharif",),
        "A long-duration kharif crop; sown with pre-monsoon irrigation in the north-west and with monsoon rain elsewhere.",
        (21, 32), 40, True, (700, 1300), "high", "low", "FAO_IWM3", (180, 195), "sensitive",
        ("black", "alluvial", "loamy"), ("sandy",),
        "Deep black (regur) soils are classic cotton soils; alluvial soils are used with irrigation.",
        "Relatively drought tolerant once established but has a long season; waterlogging harms roots.",
        ("Avoid sowing into waterlogged fields.",
         "Follow local advice on pink bollworm and sucking-pest management."),
        ("Gujarat", "Maharashtra", "Telangana", "Rajasthan", "Haryana", "Karnataka", "Madhya Pradesh",
         "Punjab", "Andhra Pradesh"),
        ("N", "P", "K", "Mg", "B", "S"),
        {"Mg": "Magnesium deficiency can cause leaf reddening in cotton.",
         "B": "Boron supports flowering and boll retention."},
        False, ("FAO_IWM3", "ICAR", "DES", "FAO_PNFS"),
    ),
    CropProfile(
        "chickpea", "Chickpea", "Chana", "pulse", ("rabi",),
        "A rabi pulse, often grown on residual soil moisture after the monsoon.",
        (15, 28), 33, True, None, "low", "low-medium", "qualitative", None, "sensitive",
        ("black", "loamy", "alluvial"), ("clay",),
        "Well-drained loam and black soils; excess moisture and waterlogging cause root diseases.",
        "Low water need; frequently grown without irrigation on stored soil moisture.",
        ("Frost and very cold nights at flowering can cause flower drop.",
         "Avoid heavy irrigation; over-wet soils favour wilt and root rot."),
        ("Madhya Pradesh", "Maharashtra", "Rajasthan", "Uttar Pradesh", "Gujarat", "Karnataka",
         "Andhra Pradesh"),
        ("P", "S", "Zn"),
        {"N": "As a legume, only a small starter dose of nitrogen is usually advised.",
         "P": "Phosphorus supports root growth and nodulation."},
        True, ("ICAR_IIPR", "DES", "FAO_PNFS"),
    ),
    CropProfile(
        "mustard", "Rapeseed-mustard", "Sarson", "oilseed", ("rabi",),
        "A rabi oilseed sown in October-November in north and central India.",
        (10, 25), 30, True, None, "low", "medium", "qualitative", None, "sensitive",
        ("alluvial", "loamy", "sandy"), ("clay",),
        "Light to medium, well-drained loam and sandy-loam soils.",
        "Low to moderate water need; usually one or two irrigations where available.",
        ("Frost at flowering or pod formation can damage the crop.",
         "Watch for aphids during cool, cloudy spells."),
        ("Rajasthan", "Uttar Pradesh", "Haryana", "Madhya Pradesh", "West Bengal", "Gujarat", "Assam"),
        ("N", "P", "S", "B"),
        {"S": "Oilseed crops such as mustard have a high sulphur requirement for oil formation.",
         "B": "Boron deficiency can reduce seed set."},
        False, ("ICAR", "DES", "FAO_PNFS"),
    ),
    CropProfile(
        "tomato", "Tomato", "Tamatar", "vegetable", ("kharif", "rabi", "zaid"),
        "Grown in different seasons depending on the region; nursery raising and transplanting are common.",
        (20, 27), 32, True, (400, 800), "medium", "medium-high", "FAO_IWM3", (135, 180), "sensitive",
        ("loamy", "red", "alluvial"), ("clay",),
        "Well-drained, fertile loam soils; heavy, poorly drained soils increase disease risk.",
        "Needs regular moisture; very heavy rain promotes diseases and fruit cracking.",
        ("Fruit set is poor during very hot days.",
         "Humid weather favours late blight and other diseases; monitor closely."),
        ("Andhra Pradesh", "Madhya Pradesh", "Karnataka", "Gujarat", "Odisha", "West Bengal",
         "Maharashtra", "Tamil Nadu", "Telangana"),
        ("N", "P", "K", "Ca", "B"),
        {"Ca": "Calcium supply and even watering help prevent blossom-end rot.",
         "K": "Potassium supports fruit quality."},
        False, ("FAO_IWM3", "ICAR", "DES", "FAO_PNFS"),
    ),
    CropProfile(
        "onion", "Onion", "Pyaz", "vegetable", ("kharif", "rabi"),
        "Rabi onion is the main crop; kharif and late-kharif crops are grown in parts of Maharashtra, "
        "Karnataka and other states.",
        (13, 27), 35, True, (350, 550), "medium", "medium-high", "FAO_IWM3", (150, 210), "sensitive",
        ("loamy", "alluvial", "red"), ("clay",),
        "Friable, well-drained loam soils; waterlogging causes bulb rots.",
        "Needs regular light irrigation; heavy rain near harvest damages bulbs.",
        ("Avoid planting in low-lying fields during heavy rain spells.",),
        ("Maharashtra", "Madhya Pradesh", "Karnataka", "Gujarat", "Rajasthan", "Bihar", "Andhra Pradesh"),
        ("N", "P", "K", "S"),
        {"S": "Sulphur influences pungency and bulb quality."},
        False, ("FAO_IWM3", "ICAR", "DES", "FAO_PNFS"),
    ),
)

CROPS_BY_KEY: dict[str, CropProfile] = {c.key: c for c in CROPS}
CROP_KEYS: tuple[str, ...] = tuple(CROPS_BY_KEY)


def crop_label(key: str) -> str:
    crop = CROPS_BY_KEY[key]
    return f"{crop.name} ({crop.local_name})"
