# Scripts to Figures/Tables Mapping

Complete mapping of analysis scripts to their outputs and paper references.

## Quick Reference: Regenerate All Paper Figures

```bash
cd /workspaces/FabbeArticle

# Outcomes (Figures 2, 4, X; Table 1)
python Analyses_Production/01_Outcomes/desire_to_kill_visualization.py
python Analyses_Production/01_Outcomes/medical_aid_visualization.py
python Analyses_Production/01_Outcomes/medical_aid_effect_decomposition.py
python Analyses_Production/01_Outcomes/medical_aid_alternative_effects.py
python Analyses_Production/01_Outcomes/punishment_visualization.py
python Analyses_Production/01_Outcomes/intergroup_attitudes_tests.py

# Beliefs (Figure 5, Supplementary S1-S4)
python Analyses_Production/02_Beliefs/essentialism_distribution.py
python Analyses_Production/02_Beliefs/question_5_reasons_distribution.py
python Analyses_Production/02_Beliefs/unit_distribution.py
python Analyses_Production/02_Beliefs/question_5_transitions.py
python Analyses_Production/02_Beliefs/entitativity_essentialism_correlation.py

# Regressions (Figures 8-11, regression tables)
# 1. Data preparation (run once or when data changes)
python Analyses_Production/03_Regressions/data_prep/construct_demographic_controls.py
python Analyses_Production/03_Regressions/data_prep/construct_economic_indices.py
python Analyses_Production/03_Regressions/data_prep/construct_identity_military_controls.py
python Analyses_Production/03_Regressions/data_prep/construct_master_controls.py
# 2. Run regressions
python Analyses_Production/03_Regressions/run_all_regressions.py
# 3. Generate plots
python Analyses_Production/03_Regressions/generate_all_coefficient_plots.py
```

## Main Figures (Draft Order)

| Figure | Description | Script | Output File | Status |
|--------|-------------|--------|-------------|--------|
| Figure 1 | Survey map | Manual/External | figures/survey_map.png | Manual |
| Figure 2 | Desire to kill comparison (WWII) | 01_Outcomes/desire_to_kill_visualization.py | figures/desire_to_kill_comparison.png | Active |
| Figure 3 | Experimental design schematic | Manual/External | figures/figure3_experiment_design.png | Manual |
| Figure 4 | Medical aid by condition | 01_Outcomes/medical_aid_visualization.py | figures/figure4_medical_aid_by_condition.{png,pdf} | Active |
| Figure 5 | Essentialism Index distribution | 02_Beliefs/essentialism_distribution.py | figures/figure5_essentialism_distribution.{png,pdf} | Active |
| Figure X | Punishment by framing (horizontal) | 01_Outcomes/punishment_visualization.py | figures/figure8_punishment_experiment_horizontal.{png,pdf} | Active |
| Figure X | Intergroup attitudes 2-panel | 01_Outcomes/intergroup_attitudes_tests.py | figures/intergroup_attitudes_2panel.{png,pdf} | Active |
| Figure 8 | Desire to kill coefficients | 03_Regressions/generate_all_coefficient_plots.py | figures/coef_plot_table1_desire_to_kill.{png,pdf} | Active |
| Figure 9 | Medical aid coefficients | 03_Regressions/generate_all_coefficient_plots.py | figures/coef_plot_table2_medical_aid.{png,pdf} | Active |
| Figure 10 | Punishment support coefficients | 03_Regressions/generate_all_coefficient_plots.py | figures/coef_plot_table3_should_punish.{png,pdf} | Active |
| Figure 11 | Framing interactions coefficients | 03_Regressions/generate_all_coefficient_plots.py | figures/coef_plot_table5_framing_interactions.{png,pdf} | Active |

## Supplementary Figures

| Figure | Description | Script | Output File | Status |
|--------|-------------|--------|-------------|--------|
| S1 | Q5.1 Reasons distribution | 02_Beliefs/question_5_reasons_distribution.py | figures/supplementary_q51_reasons.{png,pdf} | Active |
| S2 | Q5 Transition matrix (2014→2017) | 02_Beliefs/question_5_transitions.py | figures/question_5_detailed_analysis.png | Active |
| S3 | Entitativity-essentialism correlation | 02_Beliefs/entitativity_essentialism_correlation.py | figures/entitativity_essentialism_correlation.{png,pdf} | Active |
| S4 | Unit distribution | 02_Beliefs/unit_distribution.py | figures/supplementary_unit_distribution.{png,pdf} | Active |

## Tables

| Table | Description | Script | Output File | Status |
|-------|-------------|--------|-------------|--------|
| Table 1 | Medical aid effect decomposition | 01_Outcomes/medical_aid_effect_decomposition.py | tables/table_effect_decomposition.md | Active |
| Table X | Intergroup attitudes statistical tests | 01_Outcomes/intergroup_attitudes_tests.py | tables/table_intergroup_attitudes_tests.md | Active |
| Inline | Alternative effect sizes (RR, NNH, ARD) | 01_Outcomes/medical_aid_alternative_effects.py | tables/table_alternative_effect_sizes.md | Active |

## Regression Tables (Source Data for Coefficient Plots)

| Table | Description | Script | Output File | Used For |
|-------|-------------|--------|-------------|----------|
| table_1_desire_to_kill.md | Desire to kill regression | 03_Regressions/run_all_regressions.py | tables/table_1_desire_to_kill.md | Figure 8 |
| table_2_medical_aid.md | Medical aid regression | 03_Regressions/run_all_regressions.py | tables/table_2_medical_aid.md | Figure 9 |
| table_3_should_punish.md | Punishment support regression | 03_Regressions/run_all_regressions.py | tables/table_3_should_punish.md | Figure 10 |
| table_4_punishment.md | Post-war treatment regression | 03_Regressions/run_all_regressions.py | tables/table_4_punishment.md | (Not in draft?) |
| table_5_framing_interactions.md | Framing interactions regression | 03_Regressions/run_all_regressions.py | tables/table_5_framing_interactions.md | Figure 11 |

## Notes

### Manual/External Figures
- **survey_map.png:** Created outside Python (GIS software or manual design)
- **figure3_experiment_design.png:** Created outside Python (manual design/illustration software)

### Figure Numbering Issues in Draft
- Draft uses "Figure X" placeholders for several figures
- Need to assign final numbers and update draft_HoH.md

### Generated but Not in Draft
- **coef_plot_table4_punishment.{png,pdf}:** Generated but not referenced in draft_HoH.md
  - Investigate if this is numbering error or genuinely not used

### Dependencies Between Scripts

**Regression pipeline must run in order:**
1. First: data_prep/ scripts (construct controls)
2. Then: run_all_regressions.py (generates tables)
3. Finally: generate_all_coefficient_plots.py (reads tables, generates plots)

**Standalone scripts:** All Outcomes/ and Beliefs/ scripts are independent and can run in any order.

## Script Details

### 01_Outcomes/ - Hateful Behavior Analyses (6 scripts)

All scripts analyze the four outcome measures: desire to kill, medical aid, punishment support, post-war treatment.

1. **desire_to_kill_visualization.py**
   - Purpose: Compare Peshmerga attitudes vs WWII soldier data
   - Output: desire_to_kill_comparison.png
   - Paper: Figure 2

2. **medical_aid_visualization.py**
   - Purpose: Stacked bar chart of medical aid experiment
   - Output: figure4_medical_aid_by_condition.{png,pdf}
   - Paper: Figure 4

3. **medical_aid_effect_decomposition.py**
   - Purpose: Decompose medical aid effects into components
   - Output: medical_aid_effect_decomposition.{png,pdf}, table_effect_decomposition.md
   - Paper: Table 1

4. **medical_aid_alternative_effects.py**
   - Purpose: Calculate RR, NNH, ARD effect sizes
   - Output: table_alternative_effect_sizes.md
   - Paper: Inline statistics

5. **punishment_visualization.py**
   - Purpose: Horizontal bar chart of punishment by narrative frame
   - Output: figure8_punishment_experiment_horizontal.{png,pdf}
   - Paper: Figure X

6. **intergroup_attitudes_tests.py**
   - Purpose: Chi-square tests for attitudes by perpetrator group
   - Output: intergroup_attitudes_2panel.{png,pdf}, table_intergroup_attitudes_tests.md
   - Paper: Figure X, Table X

### 02_Beliefs/ - Essentialism & Entitativity (5 scripts)

All scripts analyze belief measures about the outgroup.

1. **essentialism_distribution.py**
   - Purpose: Distribution of essentialism index with KDE
   - Output: figure5_essentialism_distribution.{png,pdf}
   - Paper: Figure 5
   - Source: Extracted from Utilities/generate_figures.py

2. **question_5_reasons_distribution.py**
   - Purpose: Reasons why Arabs joined Daesh (Q5.1)
   - Output: supplementary_q51_reasons.{png,pdf}
   - Paper: Supplementary S1
   - Source: Extracted from Utilities/generate_figures.py

3. **unit_distribution.py**
   - Purpose: Sample composition across Peshmerga units
   - Output: supplementary_unit_distribution.{png,pdf}
   - Paper: Supplementary S4
   - Source: Extracted from Utilities/generate_figures.py

4. **question_5_transitions.py**
   - Purpose: Belief updating from 2014 to 2017
   - Output: question_5_detailed_analysis.png
   - Paper: Supplementary S2

5. **entitativity_essentialism_correlation.py**
   - Purpose: Correlation between entitativity and essentialism
   - Output: entitativity_essentialism_correlation.{png,pdf}
   - Paper: Supplementary S3

### 03_Regressions/ - Main Statistical Pipeline (11 scripts)

Critical infrastructure for all regression analyses in the paper.

**Core Scripts:**

1. **run_all_regressions.py**
   - Purpose: Run all 5 regression models
   - Output: 5 markdown tables in tables/
   - Models: Desire to kill, Medical aid, Punishment support, Post-war treatment, Framing interactions

2. **generate_all_coefficient_plots.py**
   - Purpose: Create forest plots from regression tables
   - Output: 10 files (5 PNG + 5 PDF) in figures/
   - Reads: tables/table_*.md files

3. **Utilities/survey_analysis.py** (formerly analyze_survey.py)
   - Purpose: Core data preparation module
   - Exports: prepare_data() function
   - Used by: run_all_regressions.py and many other scripts

4. **analyze_beliefs.py**
   - Purpose: Belief system analysis support
   - Used by: Belief-related analyses

**Data Prep Scripts (in data_prep/):**

5. **construct_demographic_controls.py**
   - Output: Analyses_Production/03_Regressions/Controls/controls_1_3_demographics.csv

6. **construct_economic_indices.py**
   - Output: Analyses_Production/03_Regressions/Controls/economic_indices.csv

7. **construct_identity_military_controls.py**
   - Output: Analyses_Production/03_Regressions/Controls/controls_identity_military.csv

8. **construct_master_controls.py**
   - Output: Analyses_Production/03_Regressions/Controls/master_controls.csv (merges above + residualizes)

**Advanced Analysis Scripts:**

9. **psych_factors_spec_curve.py**
   - Purpose: Specification curve analysis (256 control combinations)
   - Outputs: 4 PNG specification curve plots
   - Paper: Robustness checks

10. **sensitivity_analysis_recruitment.py**
    - Purpose: One-at-a-time recruitment variable sensitivity
    - Outputs: 4 PNG sensitivity plots
    - Paper: Robustness checks

11. **psych_factors_recruitment_combinatorial.py**
    - Purpose: Comprehensive stratified combinatorial sensitivity (50K specs/outcome)
    - Outputs: CSV (2.2M rows), MD summary table, 4 PNG boxplots
    - Paper: Robustness checks
    - Method: Tests all 5 psychological factors across stratified random sample of control combinations

## Archived Scripts

Scripts not in the production pipeline but preserved for reference:

### Archive/Legacy/
- Old analysis scripts and drafts.

### Archive/Supplementary_Analyses/
- Sensitivity analyses and robustness checks not currently in the main pipeline.

## Regeneration Guide

To regenerate all paper figures from scratch:

1. **Clear existing outputs** (optional):
   ```bash
   rm figures/figure*.{png,pdf}
   rm figures/coef_plot*.{png,pdf}
   rm figures/desire_to_kill*.png
   rm figures/intergroup*.{png,pdf}
   rm figures/entitativity*.png
   rm figures/question_5*.png
   rm figures/supplementary*.{png,pdf}
   ```

2. **Run all scripts** (use commands from Quick Reference above)

3. **Verify outputs**:
   - Check all 15 figures exist
   - Check all 8 tables exist
   - Compare with draft_HoH.md references

4. **Total expected outputs**:
   - 11 main figures
   - 4 supplementary figures
   - 8 tables (5 regression + 3 analysis)
   - Plus 10 coefficient plot files (PNG + PDF)