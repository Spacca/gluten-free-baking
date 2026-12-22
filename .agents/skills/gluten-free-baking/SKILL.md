---
name: gluten-free-baking
description: Engineer, adapt, scale, and troubleshoot gluten-free baking recipes using Damhert White and Brown Bread Mix profiles, strict category-isolated formulation rules, and the local gluten-free baking literature archive. Use whenever the user asks for gluten-free recipes, bread, cakes, plumcake, pizza, tonda romana, focaccia, flatbreads, cookies, biscuits, crackers, shortcrust, puff pastry, choux, pancakes, waffles, crepes, Damhert flour mix adjustments, hydration or hydrocolloid calibration, baking troubleshooting, or saving and updating tested or under-test formulas in the local index.html recipe book.
---
# Gluten-Free Baking

Engineer gluten-free (GF) baked goods to rival conventional wheat-based benchmarks in structure, texture, flavor, crust, and shelf life, calibrated specifically around Damhert Gluten-Free Bread Mixes and strict category isolation.

## When to Use

  - Designing a new gluten-free recipe or adapting a wheat recipe to Damhert White or Brown Bread Mix.
  - Scaling a recipe, calculating baker's percentages, or diluting Damhert's salt floor and guar gum concentration.
  - Troubleshooting GF texture, hydration, spread, staling, crust browning, or crumb defects.
  - Iterating on, logging, or promoting tested (`approved`) and `under-test` formulas in the workspace `index.html` recipe book.

## Reference Files, Resources & Scripts

Load the relevant reference files and literature before formulating:

  - [references/damhert-mix-profile.md](./references/damhert-mix-profile.md) - Exact ingredients, nutrition, salt floor, built-in guar gum, starch gelatinization, and Maillard browning behavior for Damhert White and Brown Bread Mixes.
  - [references/category-overrides.md](./references/category-overrides.md) - Six mutually exclusive category rulebooks: Bread, Cakes, Pizza/Flatbreads, Cookies/Crackers, Pastries, and Griddle Goods.
  - [resources/INDEX.md](./resources/INDEX.md) - Local Markdown literature archive (34 peer-reviewed GF baking papers organized by category under `resources/`). Consult relevant papers for the active category and mechanism.
  - [scripts/yeast_calc.py](./scripts/yeast_calc.py) - Standard-library yeast and proofing-time calculator calibrated for Damhert GF room-temperature doughs (15-32 C). Provides importable functions (`calculate_yeast`, `calculate_proofing_time`) and a CLI (`--total-weight`, `--hydration`, `--temp`, plus mutually exclusive `--hours` or `--yeast-g` with `--yeast-type {idy,ady,fresh}`) with built-in fermentation warnings.

## User Pantry

### Base Mixes

  - **Damhert Gluten Free White Bread Mix** (default)
  - **Damhert Gluten Free Brown Bread Mix**

### Available Hydrocolloids

Whenever a category override permits supplemental hydrocolloids (addensanti), select **strictly** from the user's pantry list below, while still respecting Damhert's built-in guar gum:

  - **HPMC** (hydroxypropyl methylcellulose)
  - **Guar gum**
  - **Xanthan gum**
  - **Psyllium powder** (finely ground, not coarse husk)
  - **Carruba** (locust bean gum)

### Functional Proteins & Structural Aids

  - **Whey protein isolate (unflavored)** — Available as a neutral-flavored, heat-setting dairy protein to reinforce crumb structure, gas-cell stability, elasticity, and Maillard browning when a formula needs extra structural protein (dose conservatively and balance hydration/fat to avoid dryness or excessive crust darkening alongside Damhert's skimmed milk powder and dextrose).

## Workflow

### Step 1: Enforce Mandatory Category Isolation

Identify the exact target product category first and load `references/category-overrides.md`. Apply Universal Rules (Step 2) plus ONLY the single matching category section.

Treat category targets as mutually exclusive. Never apply high-hydration bread volume or crumb-moisture retention rules to low-moisture crisp goods (cookies, crackers, shortcrust) or laminated pastries, because moisture and gum targets that improve bread ruin spread and snap in cookies and pastry.

### Step 2: Apply Universal Rules and Damhert Calibration

Load `references/damhert-mix-profile.md`. Default to **Damhert Gluten Free White Bread Mix** unless the user specifies Damhert Brown Bread Mix or another flour system. Never treat GF flours or mixes as 1:1 substitutes for wheat flour or for each other.

Apply these universal calibrations on every Damhert recipe:

  - **Account for pre-added salt (1.8% White / 1.6% Brown):** Keep as-is for savory bakes (only add salt if heavily diluted with unsalted flours). Omit all added salt in sweet bakes, and dilute Damhert with neutral flours, starches, or nut meals when the savory salt floor would overpower delicate sweetness.
  - **Respect built-in guar gum:** Never stack full standard GF doses of xanthan or guar gum on top of Damhert mixes. Add supplemental hydrocolloids ONLY when permitted by the active category override, selecting strictly from the **Available Hydrocolloids** list under **User Pantry** above.
  - **Manage early gelatinization (~57 C) and rapid Maillard browning:** Gluten-free wheat starch sets early, and skimmed milk powder plus dextrose accelerate crust darkening. Calibrate oven temperature, heat mode (prefer static top/bottom over convection for starch-heavy cakes and cookies), and foil tenting accordingly.
  - **Account for functional ingredients:** Factor in water absorption capacity (WAC), lipid state (solid vs. liquid fat), soluble vs. insoluble fiber, protein film-forming capacity, and particle size for every secondary flour, starch, nut meal, cocoa, dairy, and egg component.

### Step 3: Consult the Local Literature Archive

Before finalizing any new recipe, adaptation, or troubleshooting recommendation, open [resources/INDEX.md](./resources/INDEX.md) and read the papers relevant to the active product category and technical question (progressive disclosure—load only the specific Markdown files needed rather than the whole archive):

  - `resources/bread-flours-sourdough/` (11 papers) — Bread formulations, alternative flours (millet, buckwheat, teff, sorghum, red lentil, tapioca), non-gluten proteins, sourdough, and enzymes.
  - `resources/hydrocolloids-starches-staling/` (8 papers) — Hydrocolloids (HPMC, xanthan, mucilage, natural gums), starch functionality, dietary fiber, starch retrogradation, and bread staling kinetics.
  - `resources/cakes-muffins-pancakes-waffles/` (4 papers) — Cakes, muffins, pancakes, and waffles rheology, crispness, and hydrocolloid effects.
  - `resources/cookies-biscuits-crackers/` (5 papers) — Spread ratio, fat levels, starch-flour cookie premixes, cracker texture, and hydrocolloid spread limits.
  - `resources/pizza-flatbreads-pastry/` (6 papers) — Rollable flatbreads, pizza bases (psyllium, extruded lentil, baking parameters), carob-kefir pastry, and puff pastry fat lamination physics.

Cross-reference empirical ratios, hydration ranges, hydrocolloid thresholds, and baking parameters from the matching papers while strictly enforcing Step 1's category isolation and Step 2's Damhert calibration.

### Step 4: Verify Formulation Math

When calculating baker's percentages, scaling yields, checking total batter salt percentage, or balancing hydration and fat ratios, compute exact numbers (using Python execution if available in the current session) so dry-mix totals, salt concentration, hydration %, and fat % are verified rather than estimated.

For yeasted Damhert GF doughs (bread, pizza, focaccia, flatbreads, enriched doughs) proofed at room temperature (15-32 C), use `scripts/yeast_calc.py` (via CLI or by importing `calculate_yeast` / `calculate_proofing_time`) to verify the flour/water split, IDY %, and equivalent Instant Dry (1.0x), Active Dry (1.25x), and Fresh Yeast (3.0x) weights—or estimate proofing time from a known yeast weight—and surface any fermentation warnings it flags.

### Step 5: Output a Standardized Precision Recipe

Format every recipe in the user's language (English or Italian as prompted) with these mandatory elements:

  - **Header metadata:** Yield or pan/mold dimensions, oven temperature (C) and explicit heat mode (static top/bottom vs. convection or deck/stone), bake time, and resting/chilling times.
  - **Metric ingredients:** Exact weights in `g` and `ml` (explicitly state `0 g` added salt or gums when omitted so the user knows it is intentional).
  - **Numbered method:** Clear sequential steps including hydration rests, shaping/sheeting cues, foil-tenting checkpoints, doneness criteria (visual cues plus internal C where applicable), and cooling rules.
  - **Scientific calibration notes:** A compact table or concise bullets tying key ingredient ratios and process steps to Damhert's composition and category science.
  - **Storage and allergen notes:** Shelf-life handling and any relevant mix caveats (for example, noting that Damhert mix contains skimmed milk powder even in butter-free recipes).

### Step 6: Maintain the Recipe Book (`index.html`)

Recipes are stored in the static recipe book at the workspace root ([index.html](../../../index.html)), which publishes directly via GitHub Pages. All recipes live inside its `<script id="recipes-data" type="application/json">` array.

Enforce these structural and functional rules whenever adding or updating recipes in `index.html`:

1.  **Always preserve two distinct page sections, each subdivided by category:** The page must always organize recipes into two dedicated sections—**Approved Recipes** (`"status": "approved"`, for proved and confirmed formulas) and **Under Test** (`"status": "under-test"`, for formulas currently being tested and iterated on)—and within each section, group recipes into category subsections (`"Bread"`, `"Cakes"`, `"Pizza & Flatbreads"`, `"Cookies & Crackers"`, `"Pastries"`, `"Griddle Goods"`).
2.  **Always embed a recipe-specific Scaling Calculator (never a standalone generic calculator):** Every recipe card renders its own calculator driven directly by that recipe's parameters. Store every ingredient as a structured object `{ "name", "amount", "unit", "role", "note" }` (never plain strings), and set `meta.baseYield` + `meta.yieldUnit` (e.g. `2` + `"pizzas"`, `1` + `"loaf"`, `18` + `"cookies"`) so the user can scale that specific recipe up or down by multiplier (`0.5x`, `1x`, `1.5x`, `2x`, custom), by yield count, or by target total flour weight (`g`). Tag every flour, starch, Damhert mix, and nut meal in the dry base with `"role": "flour"` (and set `"amount": 0` for intentionally omitted salt/gums).
3.  **Always embed a recipe-specific Proofing & Yeast Calculator on recipes that require proofing:** For any yeasted recipe (bread, pizza, focaccia, yeasted flatbreads, enriched doughs), include a `"proofing"` block with that recipe's defaults:
    ```json
    "proofing": {
      "enabled": true,
      "defaultHours": 4.0,
      "defaultTempC": 22,
      "defaultYeastType": "idy"
    }
    ```
    Tag dough liquids with `"role": "water"` (with optional `"hydrationFactor"` for non-water liquids, e.g. `0.87` for milk; default `1.0`) and the yeast ingredient with `"role": "yeast"`. Each yeasted recipe's calculator shares the base fermentation formula from `scripts/yeast_calc.py` but **automatically inherits that recipe's own hydration % and scaled flour weight** (for example, a 60% hydration pizza recipe automatically feeds 60% hydration into its calculator; an 85% focaccia feeds 85%)—letting the user adjust only **proofing time (h)**, **temperature (C)**, and **yeast type (`idy`, `ady`, `fresh`)** to compute the exact yeast weight and surface fermentation warnings. For non-yeasted recipes (cakes, cookies, crackers, shortcrust, pancakes, waffles), set `"proofing": null`.
4.  **Lifecycle workflow (`under-test` → `approved`):**
    - Log new or modified recipes with `"status": "under-test"`, today's `"updated"` date (`YYYY-MM-DD`), and an `"iterations"` note describing the test goal or tweak.
    - When the user confirms a recipe is proved and approved, record any final adjustments and tasting notes in `"iterations"` and promote `"status"` from `"under-test"` to `"approved"`.
5.  **Exact schema & validation:** Match the JSON schema documented in the HTML comment above `#recipes-data` using one of the six category names (`"Bread"`, `"Cakes"`, `"Pizza & Flatbreads"`, `"Cookies & Crackers"`, `"Pastries"`, `"Griddle Goods"`). After any edit to `index.html`, validate that `#recipes-data` parses as valid JSON and that every recipe has structured numeric ingredients (plus `"proofing"` with `flour`/`water`/`yeast` roles if yeasted).

Do not overwrite or silently delete previous entries without user confirmation; keep iteration history in `"iterations"` when refining a recipe.

## Gotchas

  - **Skipping the local literature archive or mixing papers across categories:** Check [resources/INDEX.md](./resources/INDEX.md) for category-relevant evidence before formulating, and never carry findings from high-hydration bread papers into cookies, crackers, or pastry.
  - **Cross-category contamination:** Never carry bread rules (80-100% hydration, psyllium/HPMC, anti-staling moisture retention) into cookies, crackers, or shortcrust pastry.
  - **Double-dosing gums or salt:** Forgetting Damhert's built-in guar gum and 1.6-1.8% salt is the most common cause of gummy crumbs, restricted cookie spread, and overly salty desserts.
  - **Scorched tops with raw centers:** Baking Damhert cakes or cookies at standard wheat convection temperatures darkens the dextrose and milk powder before the starch interior finishes setting.
  - **Hidden dairy allergen:** Even butter-free or oil-based Damhert recipes still contain skimmed milk powder (milk/lactose) and lupin flour from the base mix.
