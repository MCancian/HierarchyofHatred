# 03_Regressions - Main Statistical Pipeline

**CRITICAL INFRASTRUCTURE:** This directory contains the core regression pipeline for the paper. Scripts must run in strict sequential order.

## Execution Order (MUST FOLLOW)

```
1. data_prep/          → Construct control variables
2. run_all_regressions → Run 5 regression models
3. generate_all_plots  → Create forest plots
```

## Step-by-Step Instructions

From project root `/workspaces/FabbeArticle`:

### Step 1: Data Preparation (Run Once or When Data Changes)

**MUST run in this order:**

```bash
# 1. Demographic controls
python Analyses_Production/03_Regressions/data_prep/construct_demographic_controls.py

# 2. Economic indices
python Analyses_Production/03_Regressions/data_prep/construct_economic_indices.py

# 3. Identity and military controls
python Analyses_Production/03_Regressions/data_prep/construct_identity_military_controls.py

# 4. Network Recruitment Index (PCA-based)
python Analyses_Production/03_Regressions/data_prep/construct_network_recruitment_index.py

# 5. Master controls (merges all above + residualizes)
python Analyses_Production/03_Regressions/data_prep/construct_master_controls.py
```

**Outputs:** 5 CSV files in `Controls/` + 2 diagnostic plots in `figures/`

**Note:** Step 4 creates a PCA-derived index capturing social/tribal embeddedness in military units, combining 7 network indicators (tribal identity, commander connections, prior acquaintance, friendships, family ties). This replaces the simple binary tribal identity control and improves model fit while preserving psychological factor stability. See `tables/network_recruitment_index_justification.md` for full methodology.

### Step 2: Run All Regressions

```bash
python Analyses_Production/03_Regressions/run_all_regressions.py
```

**Outputs:** 5 markdown tables in `tables/`:
- `table_1_desire_to_kill.md`
- `table_2_medical_aid.md`
- `table_3_should_punish.md`
- `table_4_punishment.md`
- `table_5_framing_interactions.md`

### Step 3: Generate Coefficient Plots

```bash
python Analyses_Production/03_Regressions/generate_all_coefficient_plots.py
```

**Outputs:** 10 files in `figures/` (5 PNG + 5 PDF):
- `coef_plot_table1_desire_to_kill.{png,pdf}` → **Figure 8**
- `coef_plot_table2_medical_aid.{png,pdf}` → **Figure 9**
- `coef_plot_table3_should_punish.{png,pdf}` → **Figure 10**
- `coef_plot_table4_punishment.{png,pdf}` → (Not in draft)
- `coef_plot_table5_framing_interactions.{png,pdf}` → **Figure 11**

---

## All Scripts (10 total)

### Core Pipeline Scripts

#### run_all_regressions.py
**Purpose:** Run all 5 regression models with controls

**Dependencies:**
- `analyze_survey.py` (data prep module)
- `Controls/master_controls.csv`

**Generates:** 5 regression tables

**Paper:** Source data for Figures 8-11

---

#### generate_all_coefficient_plots.py
**Purpose:** Create forest plots from regression tables

**Dependencies:**
- `tables/table_*.md` (from run_all_regressions.py)

**Generates:** 10 coefficient plot files

**Paper:** Figures 8-11

---

#### analyze_survey.py
**Purpose:** Core data preparation module

**Function:** `prepare_data()` - Loads and prepares survey data

**Used by:** All regression scripts and many outcome analyses

---

#### analyze_beliefs.py
**Purpose:** Belief system analysis support module

**Used by:** Belief-related analyses

---

### Data Preparation Scripts (data_prep/)

**Run these in order before regressions:**

#### 1. construct_demographic_controls.py
**Output:** `Controls/controls_1_3_demographics.csv`

**Variables:** Age, education, geographic controls

---

#### 2. construct_economic_indices.py
**Output:** `Controls/economic_indices.csv`

**Variables:** Economic status indices

---

#### 3. construct_identity_military_controls.py
**Output:** `Controls/controls_identity_military.csv`

**Variables:** Identity measures, military service variables

---

#### 4. construct_master_controls.py
**Dependencies:** All three CSVs above

**Output:** `Controls/master_controls.csv`

**Function:** Merges all controls and performs residualization

---

## Advanced Analyses

These scripts provide specification curve and sensitivity analyses. They are self-contained and can be run independently of the main pipeline, as they handle their own data loading and preparation.

### psych_factors_spec_curve.py
**Purpose:** Runs a specification curve analysis to test the robustness of the 5 main psychological factors across 4 different outcomes. It iterates through all 256 combinations of 8 non-psychological control variables.

**Execution:**
```bash
python Analyses_Production/03_Regressions/psych_factors_spec_curve.py
```

**Generates:** 4 PNG images in `figures/`:
- `spec_curve_psych_factors_desire_to_kill.png`
- `spec_curve_psych_factors_medical_aid.png`
- `spec_curve_psych_factors_should_punish.png`
- `spec_curve_psych_factors_supports_execution.png`

### sensitivity_analysis_recruitment.py
**Purpose:** Runs a sensitivity analysis to see how the coefficients of the 5 psychological factors change when each of the 14 recruitment-related variables is added to the baseline regression model, one at a time.

**Execution:**
```bash
python Analyses_Production/03_Regressions/sensitivity_analysis_recruitment.py
```

**Generates:** 4 PNG images in `figures/`:
- `sensitivity_recruitment_desire_to_kill.png`
- `sensitivity_recruitment_medical_aid.png`
- `sensitivity_recruitment_should_punish.png`
- `sensitivity_recruitment_supports_execution.png`

### psych_factors_recruitment_combinatorial.py
**Purpose:** Runs a comprehensive stratified combinatorial sensitivity analysis to test the robustness of 5 psychological factors when 22 control variables (14 recruitment + 8 standard) are added in different combinations. Uses stratified random sampling of 50,000 specifications per outcome to ensure all control complexity levels are tested while remaining computationally feasible.

**Execution:**
```bash
python Analyses_Production/03_Regressions/psych_factors_recruitment_combinatorial.py
```

**Generates:** 3 output types:
- `tables/sensitivity_results_combinatorial.csv` - Raw regression results (~2.2M rows)
- `tables/sensitivity_combinatorial_analysis.md` - Summary significance table
- `figures/sensitivity_combinatorial_{outcome}.png` - 4 coefficient distribution boxplots:
  - `sensitivity_combinatorial_desire_to_kill.png`
  - `sensitivity_combinatorial_medical_aid.png`
  - `sensitivity_combinatorial_should_punish.png`
  - `sensitivity_combinatorial_supports_execution.png`

**Method:** Stratified random sample of ~2,300 specifications per control size (0-22 controls) for a total of ~50,000 specifications per outcome. This provides 10x more coverage than the initial 5K exploratory analysis while ensuring comprehensive testing across all model complexity levels.

**Runtime:** ~1.5-2 hours with 120 parallel workers

### recruitment_factors_combinatorial.py
**Purpose:** Inverse of the above analysis - tests robustness of 14 recruitment factors (held constant) while varying 13 control variables (5 psychological + 8 standard). Exhaustively enumerates all 2^13 = 8,192 specifications per outcome to identify which recruitment factors show consistent effects.

**Execution:**
```bash
python Analyses_Production/03_Regressions/recruitment_factors_combinatorial.py
```

**Generates:** 3 output types:
- `tables/sensitivity_recruitment_combinatorial.csv` - Raw regression results (~655K rows)
- `tables/recruitment_combinatorial_analysis.md` - % significance table for recruitment factors
- `figures/recruitment_combinatorial_{outcome}.png` - 4 two-panel boxplots showing coefficient stability

**Key Findings:**
- `joined_alone_or_group`: 48% sig overall, robust in 2/4 outcomes (Tier 1)
- `platoon_commander_same_tribe`, `brigade_commander_knows`, `knew_platoon_commander`: Medium robustness (Tier 2)
- These findings informed the Network Recruitment Index construction

**Runtime:** ~30-60 minutes with 120 parallel workers

### robustness_network_index.py
**Purpose:** Validates the Network Recruitment Index approach by comparing psychological factor coefficients across two specifications: (1) Original with simple `tribal_identity`, (2) New with `network_recruitment_index` + `joined_alone_or_group`.

**Execution:**
```bash
python Analyses_Production/03_Regressions/robustness_network_index.py
```

**Generates:**
- `tables/robustness_network_index.csv` - Detailed coefficient comparison
- `tables/robustness_network_index.md` - Summary with stability assessment

**Key Results:**
- All 5 psychological factors stable within ±10% (threshold: ±20%)
- Model fit improved: AIC 2,303 → 2,291
- Maximum coefficient change: 9.7% (outgroup_fixedness)

**Runtime:** <1 minute

---

## Why Sequential Order Matters

1. **Data prep scripts** create control variable CSVs (demographics, economics, identity/military)
2. **construct_network_recruitment_index.py** creates PCA-based network index (depends on step 1)
3. **construct_master_controls.py** merges all controls including network index (depends on steps 1-2)
4. **run_all_regressions.py** loads master_controls.csv (depends on step 3)
5. **generate_all_coefficient_plots.py** reads regression tables (depends on step 4)

**Breaking this order will cause file-not-found errors.**

## Quick Regeneration

If you only need to update plots (and regressions are current):

```bash
# Skip data prep, only regenerate plots
python Analyses_Production/03_Regressions/generate_all_coefficient_plots.py
```

If you only need to rerun regressions (and controls are current):

```bash
# Skip data prep, regenerate tables and plots
python Analyses_Production/03_Regressions/run_all_regressions.py
python Analyses_Production/03_Regressions/generate_all_coefficient_plots.py
```

## Dependencies

- Database: `Survey_Data/peshmerga_survey.db`
- Python: pandas, numpy, scipy, statsmodels, matplotlib
- Control CSVs: Must exist in `Controls/`

## Notes

- **Data prep** only needs to run once unless survey data changes
- **Regressions** need to rerun if models or controls change
- **Plots** need to regenerate if table formatting changes
- `analyze_survey.py` and `analyze_beliefs.py` are modules, not executed directly

## Recent Fixes (2025-12-19)

### Gap Spacing in Coefficient Plots

**Issue**: The `calculate_y_positions()` function in `generate_all_coefficient_plots.py` had incorrect logic for adding gaps between category groups. The condition `if curr_idx == prev_idx + 1` only worked coincidentally for one specific case.

**Root Cause**: The plot dataframe is reversed (line 390) to display variables top-to-bottom, meaning iteration moves backwards through category indices (e.g., experimental→psychological→controls = 2→1→0). The original condition checked for forward movement (prev_idx + 1), which almost never occurred.

**Fix**: Changed condition to `if curr_idx == prev_idx - 1` to properly detect transitions between adjacent categories when moving backwards through the sequence.

**Impact**: All four coefficient plots now display proper visual gaps between Controls, Psychological Factors, and Experimental conditions sections.
