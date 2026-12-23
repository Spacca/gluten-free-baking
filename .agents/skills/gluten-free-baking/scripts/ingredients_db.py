#!/usr/bin/env python3
"""First-principles physicochemical ingredient database for baking simulation.

All constants are derived strictly from manufacturer nutrition/ingredient specs
(Damhert Nutrition NV), standard food composition data (USDA), and peer-reviewed
baking literature (e.g., Martinez & Gomez 2017; Ziobro et al. 2015; Gupta et al.
2014; Salehi 2019; Itthivadhanapong et al. 2016) -- never fitted to personal
recipe outcomes.

Standard library only.
"""

from __future__ import annotations

import argparse
import json
import sys
from dataclasses import asdict, dataclass
from typing import Any


@dataclass(frozen=True)
class Ingredient:
    """Physicochemical profile per 100 g of ingredient (as-is weight)."""

    key: str
    name: str
    kind: str  # flour_mix, flour, starch, protein, egg, dairy, fat, sweetener, hydrocolloid, liquid, leavener, salt, acid, flavor
    water_pct: float = 0.0
    protein_pct: float = 0.0
    starch_pct: float = 0.0
    sugar_pct: float = 0.0  # sucrose / reducing sugars
    reducing_sugar_pct: float = 0.0  # Maillard-active dextrose/lactose/fructose
    polyol_pct: float = 0.0
    fat_pct: float = 0.0
    solid_fat_frac: float = 0.0  # fraction of fat solid at 20 C (0=oil, 1=butter/coconut)
    fiber_pct: float = 0.0
    salt_pct: float = 0.0
    hydrocolloid_pct: float = 0.0  # built-in or pure hydrocolloid (g per 100 g)
    hydrocolloid_type: str = ""  # guar, xanthan, hpmc, psyllium, lbg
    is_gluten_containing: bool = False
    is_dry_base: bool = False  # counted in flour/dry structural base (baker's 100%)
    wac_g_per_g: float = 0.0  # dough-phase water absorption (g water / g ingredient; farinograph/dough basis)
    pasting_temp_c: float | None = None  # starch gelatinization/pasting onset (C)
    peak_viscosity_cp: float | None = None  # RVA peak viscosity (cP)
    protein_network_factor: float = 0.0  # 0=none, 1.0=wheat gluten/egg white, 0.85=WPI, 0.45=yolk/casein, 0.25=cereal/legume
    glass_support_factor: float = 0.0  # amorphous cooling-matrix support (sucrose=1.0, erythritol=0.0)
    solubility_20c_g_per_100g_w: float | None = None
    solubility_45c_g_per_100g_w: float | None = None
    solubility_95c_g_per_100g_w: float | None = None
    notes: str = ""


INGREDIENTS: dict[str, Ingredient] = {
    # --- Damhert Base Mixes (Damhert Nutrition NV label + Martinez & Gomez 2017 wheat starch) ---
    "damhert_white": Ingredient(
        key="damhert_white",
        name="Damhert Gluten Free White Bread Mix",
        kind="flour_mix",
        water_pct=11.0,
        protein_pct=1.3,
        starch_pct=77.1,  # 81.8 g carb - 4.7 g sugars
        sugar_pct=4.7,
        reducing_sugar_pct=4.2,  # dextrose + lactose from skimmed milk powder
        fat_pct=0.2,
        fiber_pct=0.3,
        salt_pct=1.8,
        hydrocolloid_pct=1.5,  # built-in guar gum (2nd ingredient after GF wheat starch)
        hydrocolloid_type="guar",
        is_dry_base=True,
        wac_g_per_g=0.80,  # wheat starch 0.626 + built-in guar hydration boost
        pasting_temp_c=57.4,
        peak_viscosity_cp=5697.0,
        protein_network_factor=0.25,
        notes="GF wheat starch, guar gum, skimmed milk powder, dextrose, salt (1.8%), sugar, lupin flour.",
    ),
    "damhert_brown": Ingredient(
        key="damhert_brown",
        name="Damhert Gluten Free Brown Bread Mix",
        kind="flour_mix",
        water_pct=11.0,
        protein_pct=2.0,
        starch_pct=77.6,  # 80.4 g carb - 2.8 g sugars
        sugar_pct=2.8,
        reducing_sugar_pct=2.6,
        fat_pct=0.3,
        fiber_pct=1.0,
        salt_pct=1.6,
        hydrocolloid_pct=1.5,
        hydrocolloid_type="guar",
        is_dry_base=True,
        wac_g_per_g=0.85,
        pasting_temp_c=57.4,
        peak_viscosity_cp=5697.0,
        protein_network_factor=0.25,
        notes="GF wheat starch, lupin flour, guar gum, dextrose, skimmed milk powder, salt (1.6%), caramel.",
    ),
    # --- Pure Starches (Martinez & Gomez 2017 Table 2) ---
    "potato_starch": Ingredient(
        key="potato_starch",
        name="Potato Starch (Fecola di patate)",
        kind="starch",
        water_pct=14.7,
        protein_pct=0.0,
        starch_pct=85.0,
        is_dry_base=True,
        wac_g_per_g=0.171,
        pasting_temp_c=65.3,
        peak_viscosity_cp=12143.0,
        protein_network_factor=0.0,
        notes="Very high swelling & peak viscosity (12,143 cP); forms contracting closed-cell gel when overused.",
    ),
    "corn_starch": Ingredient(
        key="corn_starch",
        name="Corn Starch (Amido di mais)",
        kind="starch",
        water_pct=10.5,
        protein_pct=0.3,
        starch_pct=88.0,
        is_dry_base=True,
        wac_g_per_g=1.337,
        pasting_temp_c=75.2,
        peak_viscosity_cp=4988.0,
        protein_network_factor=0.0,
        notes="Higher pasting temp (75.2 C) and lower swelling peak (4,988 cP) than potato starch.",
    ),
    "wheat_starch_gf": Ingredient(
        key="wheat_starch_gf",
        name="Gluten-Free Wheat Starch",
        kind="starch",
        water_pct=11.1,
        protein_pct=0.3,
        starch_pct=88.0,
        is_dry_base=True,
        wac_g_per_g=0.626,
        pasting_temp_c=57.4,
        peak_viscosity_cp=5697.0,
        protein_network_factor=0.0,
    ),
    "tapioca_starch": Ingredient(
        key="tapioca_starch",
        name="Tapioca Starch",
        kind="starch",
        water_pct=12.0,
        protein_pct=0.2,
        starch_pct=87.0,
        is_dry_base=True,
        wac_g_per_g=0.45,
        pasting_temp_c=63.0,
        peak_viscosity_cp=7800.0,
        protein_network_factor=0.0,
        notes="Chewy/elastic gel; can increase contraction if excessive in foams.",
    ),
    # --- GF Flours & Nut Meals ---
    "rice_flour_white": Ingredient(
        key="rice_flour_white",
        name="Fine White Rice Flour",
        kind="flour",
        water_pct=8.7,
        protein_pct=7.8,
        starch_pct=79.0,
        fat_pct=1.4,
        fiber_pct=2.4,
        is_dry_base=True,
        wac_g_per_g=0.95,
        pasting_temp_c=70.2,
        peak_viscosity_cp=3082.0,
        protein_network_factor=0.25,
        notes="Martinez & Gomez 2017: 7.8% protein, low swelling peak (3,082 cP), pasting 70.2 C (centrifugal WAC 1.29, dough absorption ~0.95).",
    ),
    "rice_flour_brown": Ingredient(
        key="rice_flour_brown",
        name="Brown Rice Flour",
        kind="flour",
        water_pct=10.0,
        protein_pct=7.5,
        starch_pct=72.0,
        fat_pct=2.8,
        fiber_pct=4.6,
        is_dry_base=True,
        wac_g_per_g=1.05,
        pasting_temp_c=71.0,
        peak_viscosity_cp=2900.0,
        protein_network_factor=0.25,
    ),
    "maize_flour": Ingredient(
        key="maize_flour",
        name="Maize Flour (Fine Cornmeal)",
        kind="flour",
        water_pct=9.4,
        protein_pct=6.1,
        starch_pct=74.0,
        fat_pct=3.6,
        fiber_pct=7.3,
        is_dry_base=True,
        wac_g_per_g=1.05,
        pasting_temp_c=73.55,
        peak_viscosity_cp=3535.0,
        protein_network_factor=0.20,
    ),
    "almond_flour": Ingredient(
        key="almond_flour",
        name="Blanched Almond Flour",
        kind="flour",
        water_pct=4.5,
        protein_pct=21.2,
        starch_pct=2.0,
        sugar_pct=4.4,
        fat_pct=50.0,
        solid_fat_frac=0.05,
        fiber_pct=10.5,
        is_dry_base=True,
        wac_g_per_g=0.80,
        pasting_temp_c=None,
        peak_viscosity_cp=None,
        protein_network_factor=0.20,
        notes="High lipid & fiber; tenderizes and reduces starch retrogradation, dilutes salt/guar.",
    ),
    "buckwheat_flour": Ingredient(
        key="buckwheat_flour",
        name="Buckwheat Flour",
        kind="flour",
        water_pct=11.0,
        protein_pct=12.6,
        starch_pct=65.0,
        fat_pct=3.1,
        fiber_pct=10.0,
        is_dry_base=True,
        wac_g_per_g=1.10,
        pasting_temp_c=70.0,
        peak_viscosity_cp=3200.0,
        protein_network_factor=0.35,
    ),
    "sorghum_flour": Ingredient(
        key="sorghum_flour",
        name="Whole Sorghum Flour",
        kind="flour",
        water_pct=10.5,
        protein_pct=10.6,
        starch_pct=70.0,
        fat_pct=3.3,
        fiber_pct=6.7,
        is_dry_base=True,
        wac_g_per_g=1.00,
        pasting_temp_c=73.0,
        peak_viscosity_cp=3400.0,
        protein_network_factor=0.25,
    ),
    "oat_flour_gf": Ingredient(
        key="oat_flour_gf",
        name="Certified GF Oat Flour",
        kind="flour",
        water_pct=9.5,
        protein_pct=13.2,
        starch_pct=60.0,
        fat_pct=6.9,
        fiber_pct=10.0,
        is_dry_base=True,
        wac_g_per_g=1.15,
        pasting_temp_c=64.0,
        peak_viscosity_cp=3600.0,
        protein_network_factor=0.30,
    ),
    "chickpea_flour": Ingredient(
        key="chickpea_flour",
        name="Chickpea Flour",
        kind="flour",
        water_pct=10.0,
        protein_pct=20.0,
        starch_pct=50.6,
        fat_pct=3.2,
        fiber_pct=12.0,
        is_dry_base=True,
        wac_g_per_g=1.15,
        pasting_temp_c=71.0,
        peak_viscosity_cp=2600.0,
        protein_network_factor=0.40,
    ),
    "red_lentil_flour": Ingredient(
        key="red_lentil_flour",
        name="Red Lentil Flour",
        kind="flour",
        water_pct=10.0,
        protein_pct=24.6,
        starch_pct=52.0,
        fat_pct=1.1,
        fiber_pct=10.8,
        is_dry_base=True,
        wac_g_per_g=1.20,
        pasting_temp_c=72.0,
        peak_viscosity_cp=2500.0,
        protein_network_factor=0.45,
    ),
    "chestnut_flour": Ingredient(
        key="chestnut_flour",
        name="Chestnut Flour",
        kind="flour",
        water_pct=9.0,
        protein_pct=6.0,
        starch_pct=52.0,
        sugar_pct=24.0,
        reducing_sugar_pct=6.0,
        fat_pct=3.7,
        fiber_pct=10.5,
        is_dry_base=True,
        wac_g_per_g=0.95,
        pasting_temp_c=66.0,
        peak_viscosity_cp=3100.0,
        protein_network_factor=0.15,
    ),
    "cocoa_powder": Ingredient(
        key="cocoa_powder",
        name="Unsweetened Cocoa Powder",
        kind="flour",
        water_pct=3.0,
        protein_pct=19.6,
        starch_pct=12.0,
        fat_pct=13.7,
        fiber_pct=33.2,
        is_dry_base=True,
        wac_g_per_g=1.50,
        protein_network_factor=0.15,
    ),
    # --- Wheat Reference Flours (strictly for independent textbook benchmark checks) ---
    "wheat_flour_cake": Ingredient(
        key="wheat_flour_cake",
        name="Wheat Cake / Pastry Flour (Reference Control)",
        kind="flour",
        water_pct=12.5,
        protein_pct=8.5,
        starch_pct=75.0,
        fat_pct=1.0,
        fiber_pct=2.2,
        is_gluten_containing=True,
        is_dry_base=True,
        wac_g_per_g=0.60,
        pasting_temp_c=62.0,
        peak_viscosity_cp=3400.0,
        protein_network_factor=1.0,
    ),
    "wheat_flour_bread": Ingredient(
        key="wheat_flour_bread",
        name="Wheat Bread Flour (Reference Control)",
        kind="flour",
        water_pct=13.0,
        protein_pct=12.5,
        starch_pct=71.0,
        fat_pct=1.2,
        fiber_pct=2.5,
        is_gluten_containing=True,
        is_dry_base=True,
        wac_g_per_g=0.65,
        pasting_temp_c=62.0,
        peak_viscosity_cp=3200.0,
        protein_network_factor=1.0,
    ),
    # --- Functional Proteins ---
    "whey_protein_isolate": Ingredient(
        key="whey_protein_isolate",
        name="Whey Protein Isolate (Unflavored)",
        kind="protein",
        water_pct=4.5,
        protein_pct=88.0,
        sugar_pct=1.0,
        reducing_sugar_pct=1.0,
        fat_pct=1.0,
        salt_pct=0.5,
        is_dry_base=True,
        wac_g_per_g=1.40,
        protein_network_factor=0.85,
        notes="Heat-setting globular dairy protein (gelation ~72-78 C); reinforces gas cells & browning.",
    ),
    "egg_white_powder": Ingredient(
        key="egg_white_powder",
        name="Dried Egg Albumin Powder",
        kind="protein",
        water_pct=6.0,
        protein_pct=82.0,
        salt_pct=3.0,
        is_dry_base=True,
        wac_g_per_g=1.80,
        protein_network_factor=1.0,
    ),
    # --- Eggs ---
    "egg_whole": Ingredient(
        key="egg_whole",
        name="Whole Egg (shelled)",
        kind="egg",
        water_pct=75.8,
        protein_pct=12.6,
        fat_pct=9.5,
        solid_fat_frac=0.25,
        salt_pct=0.0,
        protein_network_factor=0.82,
        notes="Coagulates 62-70 C; albumin provides foam & gel scaffold, yolk provides lecithin.",
    ),
    "egg_white": Ingredient(
        key="egg_white",
        name="Egg White (Albumin)",
        kind="egg",
        water_pct=87.6,
        protein_pct=10.9,
        salt_pct=0.0,
        protein_network_factor=1.0,
        notes="Primary foam & heat-setting elastic protein network (~62-65 C).",
    ),
    "egg_yolk": Ingredient(
        key="egg_yolk",
        name="Egg Yolk",
        kind="egg",
        water_pct=52.3,
        protein_pct=15.9,
        fat_pct=26.5,
        solid_fat_frac=0.30,
        salt_pct=0.0,
        protein_network_factor=0.50,
        notes="Strong natural emulsifier (lecithin); sets ~65-70 C.",
    ),
    # --- Dairy & Liquids ---
    "water": Ingredient(
        key="water",
        name="Water",
        kind="liquid",
        water_pct=100.0,
    ),
    "milk_whole": Ingredient(
        key="milk_whole",
        name="Whole Milk",
        kind="dairy",
        water_pct=87.5,
        protein_pct=3.3,
        sugar_pct=4.8,
        reducing_sugar_pct=4.8,
        fat_pct=3.5,
        solid_fat_frac=0.55,
        salt_pct=0.0,
        protein_network_factor=0.35,
    ),
    "milk_skim": Ingredient(
        key="milk_skim",
        name="Skim Milk",
        kind="dairy",
        water_pct=90.8,
        protein_pct=3.4,
        sugar_pct=5.0,
        reducing_sugar_pct=5.0,
        fat_pct=0.2,
        salt_pct=0.0,
        protein_network_factor=0.35,
    ),
    "yogurt_whole": Ingredient(
        key="yogurt_whole",
        name="Whole Plain Yogurt (3.5-5% fat)",
        kind="dairy",
        water_pct=85.0,
        protein_pct=3.8,
        sugar_pct=4.7,
        reducing_sugar_pct=4.7,
        fat_pct=4.0,
        solid_fat_frac=0.55,
        salt_pct=0.0,
        protein_network_factor=0.35,
    ),
    "yogurt_greek": Ingredient(
        key="yogurt_greek",
        name="Greek Yogurt (10% fat)",
        kind="dairy",
        water_pct=77.0,
        protein_pct=9.0,
        sugar_pct=3.8,
        reducing_sugar_pct=3.8,
        fat_pct=10.0,
        solid_fat_frac=0.55,
        salt_pct=0.0,
        protein_network_factor=0.45,
    ),
    "skimmed_milk_powder": Ingredient(
        key="skimmed_milk_powder",
        name="Skimmed Milk Powder",
        kind="dairy",
        water_pct=3.5,
        protein_pct=35.5,
        sugar_pct=52.0,
        reducing_sugar_pct=52.0,
        fat_pct=0.8,
        salt_pct=1.3,
        wac_g_per_g=1.20,
        protein_network_factor=0.40,
    ),
    # --- Fats ---
    "oil_neutral": Ingredient(
        key="oil_neutral",
        name="Neutral Vegetable Oil (Sunflower/Canola)",
        kind="fat",
        fat_pct=100.0,
        solid_fat_frac=0.0,
        notes="Liquid lipid; coats starch to retard staling, softens crumb, weakens foam if excessive.",
    ),
    "olive_oil": Ingredient(
        key="olive_oil",
        name="Extra Virgin Olive Oil",
        kind="fat",
        fat_pct=100.0,
        solid_fat_frac=0.0,
    ),
    "butter_unsalted": Ingredient(
        key="butter_unsalted",
        name="Unsalted Butter",
        kind="fat",
        water_pct=16.5,
        protein_pct=0.8,
        fat_pct=82.0,
        solid_fat_frac=0.90,
        notes="Plastic solid fat at cool temps; essential for laminated pastry and controlled cookie spread.",
    ),
    "coconut_oil": Ingredient(
        key="coconut_oil",
        name="Coconut Oil (Solid <24 C)",
        kind="fat",
        fat_pct=100.0,
        solid_fat_frac=0.85,
    ),
    # --- Sweeteners & Polyols ---
    "sucrose": Ingredient(
        key="sucrose",
        name="Granulated / Powdered Sucrose",
        kind="sweetener",
        sugar_pct=100.0,
        reducing_sugar_pct=0.0,
        glass_support_factor=1.0,
        solubility_20c_g_per_100g_w=204.0,
        solubility_45c_g_per_100g_w=248.0,
        solubility_95c_g_per_100g_w=450.0,
        notes="High Tg (~62 C) amorphous glass support on cooling; delays starch gelatinization & egg coagulation.",
    ),
    "brown_sugar": Ingredient(
        key="brown_sugar",
        name="Brown Sugar",
        kind="sweetener",
        water_pct=2.0,
        sugar_pct=97.0,
        reducing_sugar_pct=4.0,
        glass_support_factor=0.92,
        solubility_20c_g_per_100g_w=200.0,
        solubility_45c_g_per_100g_w=245.0,
        solubility_95c_g_per_100g_w=440.0,
    ),
    "dextrose": Ingredient(
        key="dextrose",
        name="Dextrose (Glucose Monohydrate)",
        kind="sweetener",
        water_pct=9.0,
        sugar_pct=91.0,
        reducing_sugar_pct=91.0,
        glass_support_factor=0.55,
        solubility_20c_g_per_100g_w=91.0,
        solubility_45c_g_per_100g_w=185.0,
        solubility_95c_g_per_100g_w=500.0,
    ),
    "honey": Ingredient(
        key="honey",
        name="Honey",
        kind="sweetener",
        water_pct=17.5,
        sugar_pct=82.0,
        reducing_sugar_pct=76.0,
        glass_support_factor=0.35,
        solubility_20c_g_per_100g_w=350.0,
        solubility_45c_g_per_100g_w=400.0,
        solubility_95c_g_per_100g_w=500.0,
    ),
    "erythritol": Ingredient(
        key="erythritol",
        name="Erythritol (Powdered or Granulated)",
        kind="sweetener",
        polyol_pct=100.0,
        reducing_sugar_pct=0.0,
        glass_support_factor=0.0,
        solubility_20c_g_per_100g_w=37.0,
        solubility_45c_g_per_100g_w=68.0,
        solubility_95c_g_per_100g_w=190.0,
        notes="Low MW (122), very low Tg (-42 C), non-hygroscopic, crystallizes on cooling (>37 g/100g water at 20 C); provides zero amorphous glass structure.",
    ),
    "allulose": Ingredient(
        key="allulose",
        name="Allulose",
        kind="sweetener",
        sugar_pct=100.0,
        reducing_sugar_pct=85.0,  # browns rapidly via Maillard
        glass_support_factor=0.55,
        solubility_20c_g_per_100g_w=291.0,
        solubility_45c_g_per_100g_w=350.0,
        solubility_95c_g_per_100g_w=500.0,
        notes="High solubility and partial glass/moisture retention; browns faster than sucrose.",
    ),
    "xylitol": Ingredient(
        key="xylitol",
        name="Xylitol",
        kind="sweetener",
        polyol_pct=100.0,
        reducing_sugar_pct=0.0,
        glass_support_factor=0.20,
        solubility_20c_g_per_100g_w=169.0,
        solubility_45c_g_per_100g_w=280.0,
        solubility_95c_g_per_100g_w=500.0,
    ),
    # --- Hydrocolloids (User Pantry; dough-phase water absorption per Gupta et al. 2014 & farinograph data) ---
    "guar_gum": Ingredient(
        key="guar_gum",
        name="Guar Gum",
        kind="hydrocolloid",
        fiber_pct=85.0,
        hydrocolloid_pct=100.0,
        hydrocolloid_type="guar",
        wac_g_per_g=4.0,
        notes="Cold-hydrating thickener; already present in Damhert mixes.",
    ),
    "xanthan_gum": Ingredient(
        key="xanthan_gum",
        name="Xanthan Gum",
        kind="hydrocolloid",
        fiber_pct=80.0,
        hydrocolloid_pct=100.0,
        hydrocolloid_type="xanthan",
        wac_g_per_g=4.5,
        notes="High shear-thinning viscosity; synergistic viscosity spike with Damhert's guar gum.",
    ),
    "hpmc": Ingredient(
        key="hpmc",
        name="HPMC (Hydroxypropyl Methylcellulose)",
        kind="hydrocolloid",
        fiber_pct=85.0,
        hydrocolloid_pct=100.0,
        hydrocolloid_type="hpmc",
        wac_g_per_g=3.0,
        notes="Thermogelling (~60-75 C): forms interfacial films around gas cells during baking.",
    ),
    "psyllium_powder": Ingredient(
        key="psyllium_powder",
        name="Finely Ground Psyllium Husk Powder",
        kind="hydrocolloid",
        water_pct=9.8,
        fiber_pct=82.0,
        hydrocolloid_pct=100.0,
        hydrocolloid_type="psyllium",
        wac_g_per_g=3.5,
        notes="Gupta et al. 2014: +2.6-3.5 g dough water/g psyllium; >=5% makes pizza/bread gummy and tight.",
    ),
    "locust_bean_gum": Ingredient(
        key="locust_bean_gum",
        name="Locust Bean Gum (Carruba)",
        kind="hydrocolloid",
        fiber_pct=85.0,
        hydrocolloid_pct=100.0,
        hydrocolloid_type="lbg",
        wac_g_per_g=3.5,
    ),
    # --- Leaveners, Salt, Acids, Flavors ---
    "baking_powder": Ingredient(
        key="baking_powder",
        name="Gluten-Free Baking Powder",
        kind="leavener",
        starch_pct=30.0,
        salt_pct=20.0,  # sodium-equivalent impact from sodium bicarbonate/acid salts
    ),
    "baking_soda": Ingredient(
        key="baking_soda",
        name="Baking Soda (Sodium Bicarbonate)",
        kind="leavener",
        salt_pct=68.0,
    ),
    "yeast_idy": Ingredient(
        key="yeast_idy",
        name="Instant Dry Yeast (IDY)",
        kind="leavener",
        water_pct=5.0,
        protein_pct=40.0,
    ),
    "yeast_ady": Ingredient(
        key="yeast_ady",
        name="Active Dry Yeast (ADY)",
        kind="leavener",
        water_pct=7.0,
        protein_pct=38.0,
    ),
    "yeast_fresh": Ingredient(
        key="yeast_fresh",
        name="Fresh Compressed Yeast",
        kind="leavener",
        water_pct=70.0,
        protein_pct=12.0,
    ),
    "salt": Ingredient(
        key="salt",
        name="Table / Sea Salt (NaCl)",
        kind="salt",
        salt_pct=100.0,
    ),
    "lemon_juice": Ingredient(
        key="lemon_juice",
        name="Fresh Lemon Juice",
        kind="acid",
        water_pct=91.0,
        sugar_pct=2.5,
    ),
    "cream_of_tartar": Ingredient(
        key="cream_of_tartar",
        name="Cream of Tartar",
        kind="acid",
    ),
    "vinegar": Ingredient(
        key="vinegar",
        name="Vinegar",
        kind="acid",
        water_pct=95.0,
    ),
    "vanilla_extract": Ingredient(
        key="vanilla_extract",
        name="Vanilla Extract",
        kind="flavor",
        water_pct=60.0,
    ),
    "citrus_zest": Ingredient(
        key="citrus_zest",
        name="Grated Citrus Zest",
        kind="flavor",
        water_pct=80.0,
        fiber_pct=10.0,
    ),
}

ALIASES: dict[str, str] = {
    "damhert-white": "damhert_white",
    "damhert": "damhert_white",
    "damhert-brown": "damhert_brown",
    "fecola": "potato_starch",
    "fecola_di_patate": "potato_starch",
    "maizena": "corn_starch",
    "cornstarch": "corn_starch",
    "amido_di_mais": "corn_starch",
    "rice_flour": "rice_flour_white",
    "farina_di_riso": "rice_flour_white",
    "farina_di_mandorle": "almond_flour",
    "wpi": "whey_protein_isolate",
    "whey": "whey_protein_isolate",
    "eggs": "egg_whole",
    "egg": "egg_whole",
    "uova": "egg_whole",
    "albumi": "egg_white",
    "tuorli": "egg_yolk",
    "milk": "milk_whole",
    "latte": "milk_whole",
    "yogurt": "yogurt_whole",
    "oil": "oil_neutral",
    "olio": "oil_neutral",
    "evoo": "olive_oil",
    "butter": "butter_unsalted",
    "burro": "butter_unsalted",
    "sugar": "sucrose",
    "zucchero": "sucrose",
    "eritritolo": "erythritol",
    "guar": "guar_gum",
    "xanthan": "xanthan_gum",
    "psyllium": "psyllium_powder",
    "carruba": "locust_bean_gum",
    "lbg": "locust_bean_gum",
    "bp": "baking_powder",
    "lievito": "baking_powder",
    "idy": "yeast_idy",
    "ady": "yeast_ady",
    "fresh_yeast": "yeast_fresh",
    "sale": "salt",
    "acqua": "water",
    "vanilla": "vanilla_extract",
    "zest": "citrus_zest",
}


def resolve_ingredient(name: str) -> Ingredient:
    """Resolve a canonical key or alias to an Ingredient dataclass."""
    norm = name.strip().lower().replace(" ", "_").replace("-", "_")
    if norm in INGREDIENTS:
        return INGREDIENTS[norm]
    alias_key = ALIASES.get(norm) or ALIASES.get(name.strip().lower())
    if alias_key and alias_key in INGREDIENTS:
        return INGREDIENTS[alias_key]
    known = ", ".join(sorted(INGREDIENTS))
    raise KeyError(f"Unknown ingredient '{name}'. Known keys: {known}")


def list_ingredients() -> dict[str, dict[str, Any]]:
    """Return all ingredient definitions as plain dicts."""
    return {k: asdict(v) for k, v in INGREDIENTS.items()}


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description="Inspect first-principles baking ingredient database.")
    parser.add_argument("--json", action="store_true", help="Print full database as JSON.")
    parser.add_argument("--get", type=str, help="Inspect a single ingredient by key or alias.")
    args = parser.parse_args(argv)

    if args.get:
        ing = resolve_ingredient(args.get)
        print(json.dumps(asdict(ing), indent=2))
        return 0
    if args.json:
        print(json.dumps(list_ingredients(), indent=2))
        return 0

    print(f"{'Key':<22} {'Kind':<12} {'H2O%':>5} {'Prot%':>5} {'Strch%':>6} {'Fat%':>5} {'Salt%':>5} {'WAC':>5} {'Tp(C)':>6} {'Peak(cP)':>9}")
    print("-" * 98)
    for k, v in INGREDIENTS.items():
        tp = f"{v.pasting_temp_c:.1f}" if v.pasting_temp_c is not None else "-"
        pv = f"{v.peak_viscosity_cp:.0f}" if v.peak_viscosity_cp is not None else "-"
        print(
            f"{k:<22} {v.kind:<12} {v.water_pct:5.1f} {v.protein_pct:5.1f} "
            f"{v.starch_pct:6.1f} {v.fat_pct:5.1f} {v.salt_pct:5.2f} "
            f"{v.wac_g_per_g:5.2f} {tp:>6} {pv:>9}"
        )
    return 0


if __name__ == "__main__":
    sys.exit(main())
