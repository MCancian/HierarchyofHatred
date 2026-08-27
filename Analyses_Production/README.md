# Analyses Production

This directory contains all production analysis scripts for the paper, organized into three functional categories:

```
Analyses_Production/
├── 01_Outcomes/          # Hateful behavior outcome analyses (6 scripts)
├── 02_Beliefs/           # Essentialism and entitativity analyses (5 scripts)
├── 03_Regressions/       # Main statistical pipeline (8 scripts)
└── SCRIPTS_TO_FIGURES.md # Detailed mapping of scripts to paper outputs
```

## Quick Start: Regenerate All Figures

From the project root `/workspaces/FabbeArticle`:

```bash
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

## Three Categories Explained

### 01_Outcomes/ - Hateful Behavior Analyses
6 scripts analyzing the four outcome measures: desire to kill, medical aid, punishment support, and post-war treatment. All scripts are independent and can run in any order.

**Generates:** Figures 2, 4, X; Tables 1, X

### 02_Beliefs/ - Essentialism & Entitativity
5 scripts analyzing belief measures about the outgroup. All scripts are independent and can run in any order.

**Generates:** Figure 5, Supplementary S1-S4

### 03_Regressions/ - Main Statistical Pipeline
8 scripts forming the critical regression infrastructure. **Must run in strict order:** data_prep → regressions → plots.

**Generates:** Figures 8-11, regression tables 1-5

## Documentation

- **SCRIPTS_TO_FIGURES.md** - Complete mapping of scripts to paper outputs
- **01_Outcomes/README.md** - Outcome analyses documentation
- **02_Beliefs/README.md** - Belief analyses documentation
- **03_Regressions/README.md** - Regression pipeline documentation

## Dependencies

All scripts require:
- Python 3.x
- pandas, numpy, scipy, matplotlib, seaborn
- Database: `Survey_Data/peshmerga_survey.db`

## Outputs

- **figures/** - All PNG and PDF visualizations
- **tables/** - All markdown regression tables and analysis summaries

## Notes

- **Standalone scripts:** All scripts in 01_Outcomes/ and 02_Beliefs/ are independent
- **Sequential pipeline:** Scripts in 03_Regressions/ must run in order
- **Manual figures:** Survey map (Figure 1) and experiment design (Figure 3) created externally
