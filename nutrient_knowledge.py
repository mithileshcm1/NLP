"""
nutrient_knowledge.py - Educational information on plant nutrients.

Content is general agronomy (FAO Plant Nutrition for Food Security,
reference FAO_PNFS). It deliberately contains NO application rates: rates
depend on crop, variety, yield target, soil test values and the state
package of practices, and must come from a Soil Health Card or local
agricultural university / KVK recommendation.

Field grammar (so report_nlg.py can embed them in sentences):
  role        noun phrase       "{name} is {role}"
  why_needed  clause            "it matters because {why_needed}"
  timing      adverbial phrase  "It is usually applied {timing}"
  methods     verb phrase       "Typical methods are to {methods}"
  precautions clause            "As a precaution, {precautions}"
"""

from __future__ import annotations

from dataclasses import dataclass


@dataclass(frozen=True)
class NutrientInfo:
    key: str
    name: str
    symbol: str
    category: str          # primary / secondary / micronutrient
    role: str
    why_needed: str
    timing: str
    methods: str
    precautions: str
    deficiency_signs: str


NUTRIENTS: dict[str, NutrientInfo] = {n.key: n for n in (
    NutrientInfo(
        "N", "Nitrogen", "N", "primary",
        "a building block of proteins and chlorophyll that drives leaf and shoot growth",
        "most non-legume crops need it in larger amounts than any other nutrient",
        "partly at sowing and the rest as top-dressings during active growth, because nitrogen is easily lost "
        "by leaching, runoff and volatilisation",
        "band or broadcast part of the dose at sowing, then top-dress near the root zone and incorporate it "
        "or irrigate lightly",
        "do not apply it just before heavy rain or on dry surface soil; excess nitrogen causes lodging, pest "
        "attack and water pollution",
        "pale or yellow older leaves and stunted growth",
    ),
    NutrientInfo(
        "P", "Phosphorus", "P", "primary",
        "central to energy transfer, root development, flowering and seed formation",
        "young roots need it early and legumes need it for nodulation",
        "as a basal dose at or before sowing, because phosphorus moves very little in soil",
        "place it in bands or furrows near the seed rather than broadcasting it on the surface",
        "keep phosphatic fertiliser out of direct contact with seed; repeated excess only builds up unused soil "
        "phosphorus",
        "purplish or dark leaves and poor root growth",
    ),
    NutrientInfo(
        "K", "Potassium", "K", "primary",
        "a regulator of water use, enzyme activity and sugar movement inside the plant",
        "it strengthens stems, improves drought and disease tolerance and supports grain and fruit filling",
        "as a basal dose, with split doses on light, sandy soils where potassium leaches",
        "broadcast and incorporate it before sowing, or band it at sowing",
        "apply it according to a soil test, because many soils already supply part of the crop's potassium",
        "scorching along the edges of older leaves and weak stems",
    ),
    NutrientInfo(
        "Ca", "Calcium", "Ca", "secondary",
        "a structural part of cell walls that growing tips, roots and fruits depend on",
        "developing pods and fruits cannot draw it from older leaves",
        "before or around flowering for groundnut, and through the season for vegetables",
        "apply gypsum or calcium-bearing fertilisers such as SSP to the soil, or use foliar sprays in some "
        "vegetables",
        "lime acid soils only on soil-test advice; uneven watering can cause calcium disorders even when soil "
        "calcium is adequate",
        "blossom-end rot in tomato and empty pods in groundnut",
    ),
    NutrientInfo(
        "Mg", "Magnesium", "Mg", "secondary",
        "the central atom of chlorophyll and an activator of many enzymes",
        "photosynthesis depends on it, and deficiency appears on light, acid or heavily potassium-fertilised soils",
        "as a basal soil application or a foliar spray once deficiency is confirmed",
        "apply magnesium sulphate (or dolomite on acid soils) to the soil, or spray it on the leaves",
        "high potassium doses can induce magnesium deficiency",
        "yellowing between the veins of older leaves, sometimes reddening (for example in cotton)",
    ),
    NutrientInfo(
        "S", "Sulphur", "S", "secondary",
        "a component of some amino acids, proteins and oils",
        "oilseeds and pulses need it to form oil and protein, and it influences pungency in onion",
        "as a basal dose together with the sowing fertiliser",
        "use sulphur-containing fertilisers such as 20-20-0-13 or SSP, or mix elemental sulphur products into "
        "the soil",
        "elemental sulphur must be oxidised by soil microbes before plants can use it, so apply it early",
        "yellowing of the youngest leaves",
    ),
    NutrientInfo(
        "Zn", "Zinc", "Zn", "micronutrient",
        "an activator of enzymes and growth hormones that also supports chlorophyll formation",
        "zinc deficiency is one of the most widespread micronutrient problems in Indian soils, especially for "
        "rice, wheat and maize",
        "as a basal soil application on deficient soils, or as a foliar spray when symptoms appear",
        "mix zinc sulphate with soil or sand and broadcast it before sowing, or spray a dilute solution",
        "do not mix zinc sulphate directly with phosphatic fertilisers, and apply it only where a soil test or "
        "symptoms show a need",
        "stunted plants with small, bronzed leaves",
    ),
    NutrientInfo(
        "B", "Boron", "B", "micronutrient",
        "a nutrient needed for cell-wall formation, pollen germination and seed and fruit set",
        "flowering crops such as oilseeds, cotton and vegetables are sensitive to boron shortage",
        "as a basal soil application or a foliar spray before flowering",
        "apply a boron fertiliser to the soil or spray a soluble boron product",
        "the range between deficiency and toxicity is narrow, so never exceed label or soil-test advice",
        "deformed growing points, poor flowering and hollow or cracked fruits",
    ),
    NutrientInfo(
        "Fe", "Iron", "Fe", "micronutrient",
        "a nutrient required for chlorophyll formation and electron transport",
        "deficiency is common on calcareous, high-pH soils even when total soil iron is high",
        "as a foliar spray when chlorosis appears",
        "spray ferrous sulphate or chelated iron on the leaves, since soil application often fails on high-pH soils",
        "confirm the cause of yellowing first, because iron chlorosis is easily confused with nitrogen or zinc "
        "deficiency",
        "yellowing between the veins of the youngest leaves",
    ),
)}
