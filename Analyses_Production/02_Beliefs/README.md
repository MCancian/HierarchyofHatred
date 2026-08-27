# 02_Beliefs - Essentialism & Entitativity Analyses

Analyses of belief measures about the outgroup: essentialism, entitativity, and belief updating over time.

All scripts are **independent** and can run in any order.

## Scripts (5 total)

### 1. essentialism_distribution.py
**Purpose:** Distribution of essentialism index with kernel density estimation

**Generates:**
- `figures/figure5_essentialism_distribution.png`
- `figures/figure5_essentialism_distribution.pdf`

**Paper:** Figure 5

**Source:** Extracted from `Utilities/generate_figures.py`

---

### 2. question_5_reasons_distribution.py
**Purpose:** Bar chart of reasons why Arabs joined Daesh (Q5.1)

**Generates:**
- `figures/supplementary_q51_reasons.png`
- `figures/supplementary_q51_reasons.pdf`

**Paper:** Supplementary S1

**Source:** Extracted from `Utilities/generate_figures.py`

---

### 3. unit_distribution.py
**Purpose:** Sample composition across Peshmerga units

**Generates:**
- `figures/supplementary_unit_distribution.png`
- `figures/supplementary_unit_distribution.pdf`

**Paper:** Supplementary S4

**Source:** Extracted from `Utilities/generate_figures.py`

---

### 4. question_5_transitions.py
**Purpose:** Transition matrix showing belief updating from 2014 to 2017

**Generates:**
- `figures/question_5_detailed_analysis.png`

**Paper:** Supplementary S2

**Source:** Migrated from `Analyses/`

---

### 5. entitativity_essentialism_correlation.py
**Purpose:** Scatter plot with regression line showing correlation between entitativity and essentialism

**Generates:**
- `figures/entitativity_essentialism_correlation.png`
- `figures/entitativity_essentialism_correlation.pdf`

**Paper:** Supplementary S3

**Source:** Migrated from `Sensitivity/`

---

## Running the Scripts

From project root `/workspaces/FabbeArticle`:

```bash
# Run all belief analyses
python Analyses_Production/02_Beliefs/essentialism_distribution.py
python Analyses_Production/02_Beliefs/question_5_reasons_distribution.py
python Analyses_Production/02_Beliefs/unit_distribution.py
python Analyses_Production/02_Beliefs/question_5_transitions.py
python Analyses_Production/02_Beliefs/entitativity_essentialism_correlation.py
```

## Dependencies

All scripts require:
- Database: `Survey_Data/peshmerga_survey.db`
- Python: pandas, numpy, scipy, matplotlib, seaborn

## Outputs

- **5 PNG figures** in `figures/`
- **4 PDF figures** in `figures/` (question_5_transitions.py only generates PNG)

## Notes

- **Extracted scripts** (1-3): Isolated from the monolithic `Utilities/generate_figures.py` for cleaner organization
- **Migrated scripts** (4-5): Moved from other directories (`Analyses/`, `Sensitivity/`) into production pipeline
- All scripts produce supplementary materials except `essentialism_distribution.py` (main text Figure 5)
