"""
fertilizer_products.py - Fertiliser product types and VERIFIED branded products.

Two layers are kept separate on purpose:

1. FertilizerType   a fertiliser grade defined by its nutrient content (e.g.
                    DAP 18-46-0). Grades are standardised under the Fertiliser
                    (Control) Order, 1985 (reference FCO).
2. BrandedProduct   a specific product of a manufacturer, listed ONLY when its
                    name and composition were confirmed on the manufacturer's
                    own website (see references.py). No prices or availability
                    are stated, and brands are listed alphabetically, not ranked.

Where no branded product could be verified (e.g. MOP, gypsum, magnesium
sulphate, boron-only products), the type is recommended generically.

Brands investigated but NOT listed:
* Chambal Fertilisers ("Uttam" brand): the official website did not provide
  product pages with compositions that could be verified.
* Zuari Agro Chemicals ("Jai Kisaan" brand): public company filings state the
  brand was transferred to Paradeep Phosphates, so product details could not be
  attributed reliably.
"""

from __future__ import annotations

from dataclasses import dataclass

from crop_knowledge import CropProfile


@dataclass(frozen=True)
class FertilizerType:
    key: str
    name: str
    composition: str            # as declared (percent by weight)
    nutrients: tuple[str, ...]  # nutrient keys supplied
    purpose: str
    timing: str
    references: tuple[str, ...]


@dataclass(frozen=True)
class BrandedProduct:
    brand: str                  # manufacturer / brand owner
    product: str                # product name as marketed
    type_key: str
    composition: str            # as stated by the manufacturer
    notes: str
    reference: str              # key in references.REFERENCES


FERTILIZER_TYPES: dict[str, FertilizerType] = {t.key: t for t in (
    FertilizerType("urea", "Urea (neem coated)", "46% N", ("N",),
                   "Nitrogen source for top-dressing non-legume crops.",
                   "In splits: part at sowing and the rest at active growth stages.", ("FCO", "IFFCO_PRODUCTS")),
    FertilizerType("dap", "DAP 18-46-0", "18% N, 46% P₂O₅", ("N", "P"),
                   "Concentrated phosphorus source with some nitrogen for basal application.",
                   "Basal, at or just before sowing, placed near (not touching) the seed.", ("FCO", "IFFCO_PRODUCTS")),
    FertilizerType("nps_20_20_0_13", "NP(S) 20-20-0-13 (ammonium phosphate sulphate)",
                   "20% N, 20% P₂O₅, 13% S", ("N", "P", "S"),
                   "Supplies nitrogen, phosphorus and sulphur; suited to sulphur-demanding crops such as oilseeds.",
                   "Basal application.", ("FCO", "IFFCO_PRODUCTS", "COROMANDEL_2020013")),
    FertilizerType("npk_10_26_26", "NPK 10-26-26", "10% N, 26% P₂O₅, 26% K₂O", ("N", "P", "K"),
                   "Complex fertiliser for crops that need phosphorus and potassium at sowing.",
                   "Basal application.", ("FCO", "IFFCO_PRODUCTS", "COROMANDEL_ULTRA")),
    FertilizerType("npk_12_32_16", "NPK 12-32-16", "12% N, 32% P₂O₅, 16% K₂O", ("N", "P", "K"),
                   "Complex fertiliser with higher phosphorus; the manufacturer notes it suits soils prone to leaching.",
                   "Basal application.", ("FCO", "IFFCO_PRODUCTS")),
    FertilizerType("ssp", "Single superphosphate (SSP)", "16% P₂O₅, 11% S, 19% Ca (as declared by Coromandel)",
                   ("P", "S", "Ca"),
                   "Phosphorus source that also supplies sulphur and calcium; useful for oilseeds and pulses.",
                   "Basal application.", ("FCO", "COROMANDEL_SSP")),
    FertilizerType("mop", "Muriate of potash (MOP)", "60% K₂O", ("K",),
                   "Potassium source.", "Basal; split on light soils.", ("FCO",)),
    FertilizerType("zinc_sulphate", "Zinc sulphate monohydrate", "33% Zn, 15% S (as declared by Coromandel)",
                   ("Zn", "S"), "Corrects zinc deficiency.",
                   "Basal soil application on deficient soils or foliar spray on symptoms.", ("COROMANDEL_CARAT",)),
    FertilizerType("sulphur_boron", "Sulphur + boron granules", "80% elemental S, 1.2% B (as declared by Coromandel)",
                   ("S", "B"), "Supplies sulphur and boron together for crops that need both.",
                   "At land preparation / first fertiliser application.", ("COROMANDEL_BOSMAX",)),
    FertilizerType("elemental_sulphur", "Elemental sulphur (bentonite)", "90% S (as stated by Mahadhan)", ("S",),
                   "Sulphur source where basal fertilisers supply none.", "Basal, early, so soil microbes can "
                   "oxidise it.", ("MAHADHAN_BENSULF",)),
    FertilizerType("gypsum", "Agricultural gypsum (calcium sulphate)", "Calcium and sulphur (grade varies)",
                   ("Ca", "S"), "Calcium for the pod zone of groundnut; also supplies sulphur.",
                   "Around flowering / pegging for groundnut, as advised locally.", ("ICAR_DGR", "FAO_PNFS")),
    FertilizerType("magnesium_sulphate", "Magnesium sulphate", "Magnesium and sulphur (grade varies)", ("Mg", "S"),
                   "Corrects confirmed magnesium deficiency.", "Soil or foliar application when deficiency is "
                   "confirmed.", ("FAO_PNFS",)),
    FertilizerType("boron", "Boron fertiliser (e.g. borax or soluble boron)", "Boron (grade varies)", ("B",),
                   "Corrects confirmed boron deficiency.", "Basal or foliar before flowering, strictly at label "
                   "rates.", ("FAO_PNFS",)),
)}

BRANDED_PRODUCTS: tuple[BrandedProduct, ...] = (
    BrandedProduct("IFFCO", "Neem Coated Urea", "urea", "46% N",
                   "IFFCO advises applying urea in splits and away from the seed.", "IFFCO_PRODUCTS"),
    BrandedProduct("IFFCO", "DAP 18-46-0", "dap", "18% N, 46% P₂O₅", "", "IFFCO_PRODUCTS"),
    BrandedProduct("Coromandel International", "Gromor 20-20-0-13", "nps_20_20_0_13", "20% N, 20% P₂O₅, 13% S",
                   "Manufacturer describes it as suited to sulphur-deficient soils and oilseed crops.",
                   "COROMANDEL_2020013"),
    BrandedProduct("IFFCO", "NP(S) 20-20-0-13", "nps_20_20_0_13", "20% N, 20% P₂O₅, 13% S",
                   "Manufacturer describes it for soils with low phosphorus and sulphur and high potassium.",
                   "IFFCO_PRODUCTS"),
    BrandedProduct("Mahadhan (Deepak Fertilisers group)", "Mahadhan 20:20:0:13", "nps_20_20_0_13",
                   "20% N, 20% P₂O₅, 13% S", "", "MAHADHAN_2020013"),
    BrandedProduct("Coromandel International", "Gromor Ultra 10-26-26", "npk_10_26_26",
                   "10% N, 26% P₂O₅, 26% K₂O", "", "COROMANDEL_ULTRA"),
    BrandedProduct("IFFCO", "NPK 10-26-26", "npk_10_26_26", "10% N, 26% P₂O₅, 26% K₂O", "", "IFFCO_PRODUCTS"),
    BrandedProduct("Mahadhan (Deepak Fertilisers group)", "Mahadhan 10:26:26", "npk_10_26_26",
                   "10% N, 26% P₂O₅, 26% K₂O", "", "MAHADHAN_102626"),
    BrandedProduct("IFFCO", "NPK 12-32-16", "npk_12_32_16", "12% N, 32% P₂O₅, 16% K₂O",
                   "Manufacturer states it is effective in soils with leaching conditions.", "IFFCO_PRODUCTS"),
    BrandedProduct("Coromandel International", "Gromor SSP", "ssp", "16% P₂O₅, 11% S, 19% Ca", "", "COROMANDEL_SSP"),
    BrandedProduct("Coromandel International", "Carat", "zinc_sulphate", "33% Zn, 15% S (zinc sulphate monohydrate)",
                   "Label gives soil and foliar dosages; follow the label and soil-test advice.", "COROMANDEL_CARAT"),
    BrandedProduct("Coromandel International", "Bosmax", "sulphur_boron", "80% elemental S, 1.2% B", "",
                   "COROMANDEL_BOSMAX"),
    BrandedProduct("Mahadhan (Deepak Fertilisers group)", "Mahadhan Bensulf", "elemental_sulphur", "90% S", "",
                   "MAHADHAN_BENSULF"),
)


def brands_for(type_key: str) -> list[BrandedProduct]:
    """Verified branded products of a type, sorted alphabetically (no ranking)."""
    return sorted((p for p in BRANDED_PRODUCTS if p.type_key == type_key), key=lambda p: (p.brand, p.product))


@dataclass(frozen=True)
class ProductRecommendation:
    type: FertilizerType
    reason: str                       # why this type matches the crop's nutrient need
    covers: tuple[str, ...]           # nutrient keys this recommendation addresses
    brands: tuple[BrandedProduct, ...]
    alternative_note: str = ""

    @property
    def generic_only(self) -> bool:
        return not self.brands


def recommend_products(crop: CropProfile, soil: str = "unknown") -> list[ProductRecommendation]:
    """Match fertiliser TYPES to the crop's nutrient focus, then attach verified brands.

    Only nutrients listed in crop.nutrient_focus are addressed, so no product is
    suggested for a nutrient the crop profile does not call for.
    """
    need = set(crop.nutrient_focus)
    covered: set[str] = set()
    out: list[ProductRecommendation] = []

    lname = crop.name[:1].lower() + crop.name[1:]

    def add(type_key: str, reason: str, note: str = "", force: tuple[str, ...] = ()) -> None:
        """Add a type if it supplies a still-uncovered need (or a forced nutrient)."""
        t = FERTILIZER_TYPES[type_key]
        covers = tuple(n for n in t.nutrients if n in need and (n not in covered or n in force))
        if not covers:
            return
        covered.update(covers)
        out.append(ProductRecommendation(t, reason, covers, tuple(brands_for(type_key)), note))

    # 1. Basal phosphorus carrier, chosen to match the other nutrients needed.
    if "P" in need:
        if crop.legume:
            add("ssp", f"{crop.name} is a legume: a phosphorus source without much nitrogen suits it, and SSP "
                       "also supplies sulphur and calcium.")
        elif "S" in need and crop.group == "oilseed":
            add("nps_20_20_0_13", f"{crop.name} needs nitrogen, phosphorus and sulphur at sowing; this grade "
                                  "supplies all three.")
        elif "K" in need:
            note = ("On light, sandy soils prone to leaching, NPK 12-32-16 is an alternative the manufacturer "
                    "describes for leaching conditions." if soil == "sandy" else "")
            add("npk_10_26_26", f"{crop.name} needs phosphorus and potassium at sowing; this complex supplies both "
                                "with a small amount of nitrogen.", note)
        else:
            add("dap", f"{crop.name} needs phosphorus at sowing; DAP is a concentrated basal phosphorus source.")

    # 2. Nitrogen top-dressing for non-legumes.
    # (Basal complexes contain only part of the nitrogen, so urea is still matched.)
    if "N" in need and not crop.legume:
        add("urea", f"{crop.name} takes up most of its nitrogen during active growth, so split top-dressings "
                    "of urea are commonly used.", force=("N",))
    # 3. Potassium if the basal carrier did not cover it.
    if "K" in need:
        add("mop", f"{crop.name} needs potassium that the basal fertiliser above does not supply.")
    # 4. Micronutrients and secondary nutrients.
    if "Zn" in need:
        add("zinc_sulphate", f"Zinc is a common need for {lname}; apply it only if a soil test or symptoms "
                             "show deficiency.")
    if "Ca" in need and crop.key == "groundnut":
        add("gypsum", "Groundnut pods take calcium directly from the soil around them; gypsum is the usual source.")
    if {"S", "B"} <= need:
        add("sulphur_boron", f"{crop.name} needs both sulphur and boron; this product supplies the two together.")
    if "S" in need:
        add("elemental_sulphur", f"{crop.name} needs sulphur that the basal fertiliser does not supply.")
    if "B" in need:
        add("boron", f"Boron is important for flowering and seed or fruit set in {lname}.")
    if "Mg" in need:
        add("magnesium_sulphate", f"{crop.name} can show magnesium deficiency; correct it only when confirmed.")
    return out
