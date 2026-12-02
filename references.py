"""
references.py - Bibliography used by the knowledge bases and the report.

Every agricultural statement in crop_knowledge.py, nutrient_knowledge.py and
fertilizer_products.py points to one or more keys in REFERENCES. URLs were
checked while building the project (December 2026).
"""

from __future__ import annotations

from dataclasses import dataclass


@dataclass(frozen=True)
class Reference:
    key: str
    title: str
    publisher: str
    url: str
    note: str = ""


REFERENCES: dict[str, Reference] = {r.key: r for r in (
    Reference("FAO_IWM3", "Irrigation Water Management, Training Manual No. 3: Irrigation Water Needs, "
              "Chapter 3 (Tables 6 and 14)", "FAO", "https://www.fao.org/4/s2022e/s2022e07.htm",
              "Indicative crop water needs, drought sensitivity and growing periods."),
    Reference("FAO_PNFS", "Plant Nutrition for Food Security: A guide for integrated nutrient management "
              "(Fertilizer and Plant Nutrition Bulletin 16)", "FAO", "https://www.fao.org/4/a0443e/a0443e.pdf",
              "Roles of plant nutrients, nutrient sources and the need for local, soil-test-based rates."),
    Reference("FAO_ECOCROP", "ECOCROP crop environmental requirements (via GAEZ)", "FAO",
              "https://www.fao.org/land-water/resources/tools/databases/ecocrop/en",
              "General temperature and rainfall ranges for crops."),
    Reference("IMD_RAIN", "Rainfall intensity categories (24-hour totals)", "India Meteorological Department",
              "https://mausam.imd.gov.in/chennai/mcdata/heavy_rainfall.pdf",
              "Light 2.5-15.5 mm, moderate 15.6-64.4 mm, heavy 64.5-115.5 mm, very heavy 115.6-204.4 mm, "
              "extremely heavy >= 204.5 mm."),
    Reference("ICAR", "Indian Council of Agricultural Research", "ICAR", "https://www.icar.org.in/"),
    Reference("ICAR_IIRR", "ICAR-Indian Institute of Rice Research, Hyderabad", "ICAR", "https://icar-iirr.org/"),
    Reference("ICAR_IIWBR", "ICAR-Indian Institute of Wheat and Barley Research, Karnal", "ICAR",
              "https://iiwbr.org.in/"),
    Reference("ICAR_IIPR", "ICAR-Indian Institute of Pulses Research, Kanpur", "ICAR",
              "https://www.icar-iipr.org.in/"),
    Reference("ICAR_DGR", "ICAR-Directorate of Groundnut Research, Junagadh", "ICAR",
              "https://icar-iigr.org.in/"),
    Reference("KVK", "Krishi Vigyan Kendra (KVK) portal", "ICAR", "https://kvk.icar.gov.in/",
              "Find the district KVK for location-specific advice."),
    Reference("TNAU", "TNAU Agritech Portal", "Tamil Nadu Agricultural University",
              "https://agritech.tnau.ac.in/",
              "Crop production guides of a state agricultural university (region-specific)."),
    Reference("SHC", "Soil Health Card portal", "Department of Agriculture & Farmers Welfare, Government of India",
              "https://soilhealth.dac.gov.in/",
              "Soil test results for 12 parameters (N, P, K, S, Zn, Fe, Cu, Mn, B, pH, EC, OC) with "
              "fertiliser recommendations."),
    Reference("SHC_NIC", "Soil Health Card portal (project description)", "National Informatics Centre",
              "https://www.nic.gov.in/project/soil-health-card-portal/"),
    Reference("DES", "Agricultural Statistics at a Glance", "Directorate of Economics & Statistics, DA&FW",
              "https://desagri.gov.in/",
              "Source for major crop-producing states."),
    Reference("FCO", "Fertiliser (Control) Order, 1985", "Government of India (copy hosted by FAOLEX)",
              "https://faolex.fao.org/docs/pdf/ind129935.pdf",
              "Legal specifications of fertiliser grades sold in India."),
    Reference("OPEN_METEO", "Open-Meteo Weather Forecast API", "Open-Meteo", "https://open-meteo.com/en/docs",
              "Numerical weather-model forecasts; past values are model estimates, not gauge observations."),
    # Manufacturer product pages
    Reference("IFFCO_PRODUCTS", "IFFCO fertiliser products (Neem Coated Urea, DAP 18-46-0, NPK 10-26-26, "
              "NPK 12-32-16, NP(S) 20-20-0-13)", "IFFCO", "https://www.iffco.in/en/urea-fertilizer"),
    Reference("COROMANDEL_2020013", "Gromor 20-20-0-13", "Coromandel International",
              "https://www.coromandel.biz/gromor-20-20-0-13/"),
    Reference("COROMANDEL_SSP", "Gromor SSP", "Coromandel International", "https://www.coromandel.biz/gromor-ssp/"),
    Reference("COROMANDEL_ULTRA", "Gromor Ultra 10-26-26 (product sheet)", "Coromandel International",
              "https://www.coromandel.biz/wp-content/uploads/2025/03/gromor-ultra-10.pdf"),
    Reference("COROMANDEL_15", "Gromor 15-15-15-09 (product sheet)", "Coromandel International",
              "https://www.coromandel.biz/wp-content/uploads/2025/02/gromor-15.pdf"),
    Reference("COROMANDEL_CARAT", "Carat (Zinc 33%)", "Coromandel International", "https://www.coromandel.biz/carat/"),
    Reference("COROMANDEL_BOSMAX", "Bosmax (Sulphur + Boron)", "Coromandel International",
              "https://www.coromandel.biz/bosmax/"),
    Reference("MAHADHAN_2020013", "Mahadhan 20:20:0:13 (product sheet)", "Mahadhan (Deepak Fertilisers group)",
              "https://mahadhan.co.in/wp-content/uploads/2017/04/Mahadhan_20_20_0_13.pdf"),
    Reference("MAHADHAN_102626", "Mahadhan 10:26:26 (product sheet)", "Mahadhan (Deepak Fertilisers group)",
              "https://mahadhan.co.in/wp-content/uploads/2017/04/Mahadhan_10_26_26.pdf"),
    Reference("MAHADHAN_BENSULF", "Mahadhan Jyoti newsletter: Bensulf (90% sulphur)",
              "Mahadhan (Deepak Fertilisers group)",
              "https://mahadhan.co.in/wp-content/uploads/2020/07/Mahadhan_Jyoti_No_18.pdf"),
)}


def cite(*keys: str) -> list[Reference]:
    """Return Reference objects for keys, raising KeyError for unknown keys."""
    return [REFERENCES[k] for k in keys]
