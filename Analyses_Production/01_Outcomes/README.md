# 01_Outcomes - Hateful Behavior Analyses

Analyses of the four outcome measures: desire to kill, medical aid, punishment support, and post-war treatment.

All scripts are **independent** and can run in any order.

## Scripts (6 total)

### 1. desire_to_kill_visualization.py
**Purpose:** Compare Peshmerga attitudes vs WWII soldier data

**Generates:**
- `figures/desire_to_kill_comparison.png`

**Paper:** Figure 2

---

### 2. medical_aid_visualization.py
**Purpose:** Stacked bar chart of medical aid experiment by condition

**Generates:**
- `figures/figure4_medical_aid_by_condition.png`
- `figures/figure4_medical_aid_by_condition.pdf`

**Paper:** Figure 4

---

### 3. medical_aid_effect_decomposition.py
**Purpose:** Decompose medical aid effects into betrayal vs allegiance components

**Generates:**
- `figures/medical_aid_effect_decomposition.png`
- `figures/medical_aid_effect_decomposition.pdf`
- `tables/table_effect_decomposition.md`

**Paper:** Table 1

---

### 4. medical_aid_alternative_effects.py
**Purpose:** Calculate alternative effect sizes (RR, NNH, ARD)

**Generates:**
- `tables/table_alternative_effect_sizes.md`

**Paper:** Inline statistics

---

### 5. punishment_visualization.py
**Purpose:** Horizontal bar chart of punishment preferences by narrative frame

**Generates:**
- `figures/figure8_punishment_experiment_horizontal.png`
- `figures/figure8_punishment_experiment_horizontal.pdf`

**Paper:** Figure X (number TBD)

---

### 6. intergroup_attitudes_tests.py
**Purpose:** Chi-square tests for attitudes by perpetrator group (Daesh vs Iraqi govt)

**Generates:**
- `figures/intergroup_attitudes_2panel.png`
- `figures/intergroup_attitudes_2panel.pdf`
- `tables/table_intergroup_attitudes_tests.md`

**Paper:** Figure X, Table X (numbers TBD)

---

## Running the Scripts

From project root `/workspaces/FabbeArticle`:

```bash
# Run all outcome analyses
python Analyses_Production/01_Outcomes/desire_to_kill_visualization.py
python Analyses_Production/01_Outcomes/medical_aid_visualization.py
python Analyses_Production/01_Outcomes/medical_aid_effect_decomposition.py
python Analyses_Production/01_Outcomes/medical_aid_alternative_effects.py
python Analyses_Production/01_Outcomes/punishment_visualization.py
python Analyses_Production/01_Outcomes/intergroup_attitudes_tests.py
```

## Dependencies

All scripts require:
- Database: `Survey_Data/peshmerga_survey.db`
- Python: pandas, numpy, scipy, matplotlib, seaborn

## Outputs

- **6 PNG figures** in `figures/`
- **5 PDF figures** in `figures/`
- **3 markdown tables** in `tables/`
