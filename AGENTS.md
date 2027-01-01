# Workspace Guidelines — Gluten-Free Baking

Always load and follow the local skill at `.agents/skills/gluten-free-baking/SKILL.md` for all recipe formulation, troubleshooting, simulation (`scripts/bake_sim.py`, `scripts/yeast_calc.py`), and updates to the static recipe book in `index.html`.

## User Equipment

### Pizza Oven: Effeuno P134HA ("Alto") with Stock Biscotto

- **Model / Geometry:** Effeuno high-chamber deck pizza oven (**P134HA**, ~17–18 cm internal chamber height).
- **Controls:** Independent bottom (*platea*, ~850–900 W) and top (*cielo*, ~2200–2300 W) temperature thermostats, plus **percentage (%) power control on the top heating element**.
- **Baking Surface:** **Stock clay biscotto (*biscotto di serie*)** — porous terracotta/clay with lower thermal conductivity than dense cordierite/refractory stone.

#### Calibration & Recipe Rules for This Oven

- **Include Effeuno settings on every pizza, pinsa, focaccia, and flatbread recipe:** Provide dedicated **Effeuno P134HA + biscotto di serie** parameters (bottom °C, top °C, top power %, preheat time, bake time) alongside home-oven instructions whenever creating or updating recipes in `index.html`.
- **Prefer simple fixed settings:** Default to a single set-and-forget configuration (no mid-bake thermostat or % adjustments) unless a step change is strictly necessary.
- **Compensate for the stock biscotto:**
  - Preheat **45–50 minutes** so the thick clay stone heat-soaks evenly.
  - Set bottom (*platea*) higher than on dense refractory stone to get crisp undersides on GF doughs without leaving a pale, soft base.
  - Allow **2–3 minutes with the door closed** between consecutive bakes so the lower heating element recharges the biscotto.
  - Slide out parchment paper after **45–60 s** (thin pizza) or **1–2 min** (pinsa) for direct stone contact.
- **Protect Damhert + WPI from rapid scorching:** Damhert mixes contain dextrose and skimmed milk powder (often paired with WPI), which char rapidly at ≥300 °C radiant heat. Moderate the top (*cielo*) setpoint and cap top power to **~50–60%** so the ~2200–2300 W top element recovers cleanly in the 17–18 cm chamber without burning crusts before interiors gelatinize (≥95 °C).
- **Calibrated starting baselines (fixed settings):**
  - **Pinsa Romana GF (two-stage bake):** Bottom **300 °C**, Top **280 °C**, Top power **50%** — 4–5 min pre-bake + 3–4 min finish.
  - **Tonda Romana GF (single-stage bake):** Bottom **340 °C**, Top **315 °C**, Top power **60%** — 3–4 min (rotate 180° halfway).
