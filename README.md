# Gluten-Free Baking

Precision gluten-free baking formulas calibrated around **Damhert White & Brown Bread Mixes**, backed by a local peer-reviewed literature archive and an Antigravity workspace skill.

- **Recipe Book (GitHub Pages):** https://spacca.github.io/gluten-free-baking/
- **Local Recipe File:** [index.html](./index.html) (tracks **Approved** and **Under Test** recipes)
- **Antigravity Skill:** [.agents/skills/gluten-free-baking/SKILL.md](./.agents/skills/gluten-free-baking/SKILL.md)
- **Literature Archive:** [.agents/skills/gluten-free-baking/resources/INDEX.md](./.agents/skills/gluten-free-baking/resources/INDEX.md)
- **Yeast & Proofing Calculator:** [.agents/skills/gluten-free-baking/scripts/yeast_calc.py](./.agents/skills/gluten-free-baking/scripts/yeast_calc.py)

## Structure

```text
.
├── index.html                                    # Static Recipe Book (GitHub Pages entry point)
└── .agents/skills/gluten-free-baking/
    ├── SKILL.md                                  # Skill workflow & formulation rules
    ├── references/
    │   ├── damhert-mix-profile.md                # Damhert White & Brown mix composition
    │   └── category-overrides.md                 # Mutually exclusive category rulebooks
    ├── resources/
    │   ├── INDEX.md                              # Catalog of 34 GF baking research papers
    │   └── <category>/*.md                       # Papers converted to Markdown
    └── scripts/
        └── yeast_calc.py                         # GF dough yeast & proofing-time calculator
```
