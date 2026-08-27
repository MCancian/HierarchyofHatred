#!/usr/bin/env python3
"""
Statistical Tests for Intergroup Attitudes Analysis
Focus: Emotional Response and Punishment Support Only

Analyzes survey questions 5.5, 5.6, Q146-Q147 on attitudes toward abuse
by different military groups. Generates chi-square tests with Cramér's V
effect sizes for categorical data.
"""

import sqlite3
import pandas as pd
import numpy as np
from scipy import stats
import sys
import os

# Paths relative to this script (2 levels deep: Analyses_Production/01_Outcomes/)
SCRIPT_DIR = os.path.dirname(os.path.abspath(__file__))
BASE_DIR = os.path.join(SCRIPT_DIR, '../..')

# Add Utilities to path
sys.path.append(os.path.join(BASE_DIR, 'Utilities'))
from utils import save_markdown_to_file

# Connect to the database
conn = sqlite3.connect(os.path.join(BASE_DIR, 'Survey_Data/peshmerga_survey.db'))

# Load the data with unit membership
query = """
SELECT
    u.response_id,
    u.current_unit,
    ia.feelings_unit70_beating,
    ia.should_punish_unit70,
    ia.feelings_unit80_beating,
    ia.should_punish_unit80,
    ia.feelings_pesh_beating,
    ia.should_punish_pesh,
    ia.feelings_hashd_beating,
    ia.should_punish_hashd
FROM unit_recruitment u
JOIN intergroup_attitudes ia ON u.response_id = ia.response_id
"""

df = pd.read_sql_query(query, conn)
conn.close()

print("="*80)
print("INTERGROUP ATTITUDES STATISTICAL TESTS")
print("="*80)
print(f"\nTotal responses: {len(df)}")

# Define unit groupings based on political alignment
# Units 1, 6, 8 = Unit 70, Counter-terrorism, Bargry Firyakawtin (PUK-aligned)
# Units 2, 4 = Unit 80, Zeravani (KDP-aligned)
puk_aligned = [1, 6, 8]
kdp_aligned = [2, 4]

# Response labels
feelings_labels = {
    1: 'Anger',
    2: 'Disgust',
    3: 'Shame',
    4: 'Pride',
    5: 'Nothing',
    6: "Don't believe"
}

punish_labels = {
    1: 'Yes',
    2: 'No'
}

# ============================================================================
# DEFINE FOUR COMPARISON GROUPS
# ============================================================================

def create_combined_group_data(df, conditions, group_name):
    """
    Extract and combine data from multiple conditions.
    conditions: list of tuples (unit_filter, feelings_col, punish_col)
    """
    all_feelings = []
    all_punish = []
    n_total = 0

    for unit_filter, feelings_col, punish_col in conditions:
        if unit_filter is not None:
            group_df = df[df['current_unit'].isin(unit_filter)].copy()
        else:
            group_df = df.copy()

        n_total += len(group_df)
        all_feelings.append(group_df[feelings_col].dropna())
        all_punish.append(group_df[punish_col].dropna())

    return {
        'name': group_name,
        'n_total': n_total,
        'feelings': pd.concat(all_feelings, ignore_index=True),
        'should_punish': pd.concat(all_punish, ignore_index=True)
    }

def create_group_data(df, unit_filter, feelings_col, punish_col, group_name):
    """Extract data for a specific group condition."""
    if unit_filter is not None:
        group_df = df[df['current_unit'].isin(unit_filter)].copy()
    else:
        group_df = df.copy()

    return {
        'name': group_name,
        'n_total': len(group_df),
        'feelings': group_df[feelings_col].dropna(),
        'should_punish': group_df[punish_col].dropna()
    }

# Create the four groups
groups = []

# 1. Own party (combined): PUK evaluating Unit 70 + KDP evaluating Unit 80
groups.append(create_combined_group_data(
    df,
    [
        (puk_aligned, 'feelings_unit70_beating', 'should_punish_unit70'),
        (kdp_aligned, 'feelings_unit80_beating', 'should_punish_unit80')
    ],
    'Own Party'
))

# 2. General ingroup: All respondents on Peshmerga
groups.append(create_group_data(
    df, None,
    'feelings_pesh_beating', 'should_punish_pesh',
    'General Ingroup'
))

# 3. Other party (combined): PUK evaluating Unit 80 + KDP evaluating Unit 70
groups.append(create_combined_group_data(
    df,
    [
        (puk_aligned, 'feelings_unit80_beating', 'should_punish_unit80'),
        (kdp_aligned, 'feelings_unit70_beating', 'should_punish_unit70')
    ],
    'Other Party'
))

# 4. Outgroup: All Peshmerga on al-Hashd al-Shaabi
groups.append(create_group_data(
    df, None,
    'feelings_hashd_beating', 'should_punish_hashd',
    'Outgroup'
))

print("\n" + "="*80)
print("SAMPLE SIZES BY GROUP")
print("="*80)

for i, group in enumerate(groups, 1):
    print(f"\n{i}. {group['name']}")
    print(f"   Answered feelings: {len(group['feelings'])}")
    print(f"   Answered should punish: {len(group['should_punish'])}")

# ============================================================================
# CHI-SQUARE TEST FUNCTION WITH CRAMÉR'S V
# ============================================================================

def chi_square_with_cramers_v(data1, data2, var_name):
    """
    Perform chi-square test and calculate Cramér's V.

    Parameters:
    - data1, data2: pandas Series with categorical responses
    - var_name: string describing the variable

    Returns:
    - dict with chi2, p, dof, cramers_v, n
    """
    # Get all unique categories across both datasets
    categories = sorted(set(data1) | set(data2))

    # Create contingency table
    counts1 = [sum(data1 == c) for c in categories]
    counts2 = [sum(data2 == c) for c in categories]
    contingency = np.array([counts1, counts2])

    # Perform chi-square test
    chi2, p_val, dof, expected = stats.chi2_contingency(contingency)

    # Calculate Cramér's V
    n = contingency.sum()
    min_dim = min(contingency.shape[0] - 1, contingency.shape[1] - 1)
    cramers_v = np.sqrt(chi2 / (n * min_dim))

    return {
        'chi2': chi2,
        'p': p_val,
        'dof': dof,
        'cramers_v': cramers_v,
        'n': n,
        'n1': len(data1),
        'n2': len(data2)
    }

# ============================================================================
# RUN STATISTICAL TESTS
# ============================================================================

print("\n" + "="*80)
print("RUNNING STATISTICAL TESTS")
print("="*80)

# Define comparisons
comparisons = [
    ('Political Rivalry', 0, 2),  # Own Party vs Other Party
    ('Ethnic Boundary', 1, 3),     # General Ingroup vs Outgroup
    ('Full Hierarchy', 0, 3)        # Own Party vs Outgroup
]

# Store results
feelings_results = []
punishment_results = []

for comp_name, idx1, idx2 in comparisons:
    group1 = groups[idx1]
    group2 = groups[idx2]

    print(f"\n{comp_name}: {group1['name']} vs {group2['name']}")

    # Test for feelings
    result_feelings = chi_square_with_cramers_v(
        group1['feelings'],
        group2['feelings'],
        'Emotional Response'
    )
    feelings_results.append((comp_name, group1['name'], group2['name'], result_feelings))
    print(f"  Feelings: χ²={result_feelings['chi2']:.3f}, p={result_feelings['p']:.4f}, V={result_feelings['cramers_v']:.3f}")

    # Test for punishment
    result_punishment = chi_square_with_cramers_v(
        group1['should_punish'],
        group2['should_punish'],
        'Punishment Support'
    )
    punishment_results.append((comp_name, group1['name'], group2['name'], result_punishment))
    print(f"  Punishment: χ²={result_punishment['chi2']:.3f}, p={result_punishment['p']:.4f}, V={result_punishment['cramers_v']:.3f}")

# ============================================================================
# CALCULATE PERCENTAGE DISTRIBUTIONS
# ============================================================================

def get_percentages(data, categories):
    """Calculate percentage distribution."""
    total = len(data)
    pcts = {}
    for cat in categories:
        count = sum(data == cat)
        pcts[cat] = (count / total * 100) if total > 0 else 0
    return pcts

# Get percentage distributions for each group
feelings_pcts = []
punishment_pcts = []

for group in groups:
    feelings_pcts.append(get_percentages(group['feelings'], list(feelings_labels.keys())))
    punishment_pcts.append(get_percentages(group['should_punish'], list(punish_labels.keys())))

# Calculate negative emotions (anger, disgust, shame)
negative_emotions = [1, 2, 3]
negative_pcts = []
for group in groups:
    neg_count = sum(group['feelings'].isin(negative_emotions))
    total = len(group['feelings'])
    neg_pct = (neg_count / total * 100) if total > 0 else 0
    negative_pcts.append(neg_pct)

# ============================================================================
# GENERATE MARKDOWN TABLE
# ============================================================================

def interpret_cramers_v(v):
    """Interpret Cramér's V effect size."""
    if v < 0.1:
        return "Negligible"
    elif v < 0.3:
        return "Small"
    elif v < 0.5:
        return "Medium"
    else:
        return "Large"

def format_p_value(p):
    """Format p-value with significance stars."""
    if p < 0.001:
        return f"{p:.4f} ***"
    elif p < 0.01:
        return f"{p:.4f} **"
    elif p < 0.05:
        return f"{p:.4f} *"
    else:
        return f"{p:.4f}"

output_md = "# Statistical Tests: Attitudes Toward Abuse by Perpetrator\n\n"

# ========== PANEL A: EMOTIONAL RESPONSE ==========

output_md += "## A. Emotional Response to Abuse\n\n"
output_md += "### Chi-Square Tests\n\n"

output_md += "| Comparison | Group 1 | Group 2 | n₁ | n₂ | χ² | df | p-value | Cramér's V | Interpretation |\n"
output_md += "|------------|---------|---------|----|----|----|----|---------|------------|----------------|\n"

for comp_name, g1_name, g2_name, result in feelings_results:
    output_md += f"| {comp_name} | {g1_name} | {g2_name} | "
    output_md += f"{result['n1']} | {result['n2']} | "
    output_md += f"{result['chi2']:.2f} | {result['dof']} | "
    output_md += f"{format_p_value(result['p'])} | "
    output_md += f"{result['cramers_v']:.3f} | "
    output_md += f"{interpret_cramers_v(result['cramers_v'])} |\n"

output_md += "\n### Percentage Distributions\n\n"

output_md += "| Group | Anger | Disgust | Shame | Pride | Nothing | Don't Believe | Negative Total |\n"
output_md += "|-------|-------|---------|-------|-------|---------|---------------|----------------|\n"

for i, group in enumerate(groups):
    pcts = feelings_pcts[i]
    output_md += f"| {group['name']} | "
    output_md += f"{pcts[1]:.1f}% | {pcts[2]:.1f}% | {pcts[3]:.1f}% | "
    output_md += f"{pcts[4]:.1f}% | {pcts[5]:.1f}% | {pcts[6]:.1f}% | "
    output_md += f"{negative_pcts[i]:.1f}% |\n"

# ========== PANEL B: PUNISHMENT SUPPORT ==========

output_md += "\n## B. Should Be Punished?\n\n"
output_md += "### Chi-Square Tests\n\n"

output_md += "| Comparison | Group 1 | Group 2 | % Yes (G1) | % Yes (G2) | Δ (pp) | χ² | df | p-value | Cramér's V | Interpretation |\n"
output_md += "|------------|---------|---------|------------|------------|--------|----|----|---------|------------|----------------|\n"

for i, (comp_name, g1_name, g2_name, result) in enumerate(punishment_results):
    # Get group indices from comparisons
    idx1, idx2 = comparisons[i][1], comparisons[i][2]
    pct_yes_g1 = punishment_pcts[idx1][1]
    pct_yes_g2 = punishment_pcts[idx2][1]
    delta = pct_yes_g2 - pct_yes_g1

    output_md += f"| {comp_name} | {g1_name} | {g2_name} | "
    output_md += f"{pct_yes_g1:.1f}% | {pct_yes_g2:.1f}% | "
    output_md += f"{delta:+.1f} | "
    output_md += f"{result['chi2']:.2f} | {result['dof']} | "
    output_md += f"{format_p_value(result['p'])} | "
    output_md += f"{result['cramers_v']:.3f} | "
    output_md += f"{interpret_cramers_v(result['cramers_v'])} |\n"

output_md += "\n### Full Distribution\n\n"

output_md += "| Group | % Yes | % No | n |\n"
output_md += "|-------|-------|------|---|\n"

for i, group in enumerate(groups):
    pcts = punishment_pcts[i]
    output_md += f"| {group['name']} | {pcts[1]:.1f}% | {pcts[2]:.1f}% | {len(group['should_punish'])} |\n"

# ========== NOTES ==========

output_md += "\n## Notes\n\n"
output_md += "- **Cramér's V interpretation**: <0.1 = negligible, 0.1-0.3 = small, 0.3-0.5 = medium, >0.5 = large\n"
output_md += "- **Significance levels**: *** p<0.001, ** p<0.01, * p<0.05\n"
output_md += "- **df** = degrees of freedom (5 for emotions with 6 categories, 1 for binary punishment)\n"
output_md += "- **Δ (pp)** = difference in percentage points (Group 2 - Group 1)\n"
output_md += "- **Negative Total** = Combined percentage expressing anger, disgust, or shame\n"

# Save to file
save_markdown_to_file(output_md, 'table_intergroup_attitudes_tests.md')

print("\n" + "="*80)
print("ANALYSIS COMPLETE")
print("="*80)
print(f"\n✓ Saved: tables/table_intergroup_attitudes_tests.md")
