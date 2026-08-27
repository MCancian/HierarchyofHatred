#!/usr/bin/env python3
"""
Alternative Effect Size Measures for Medical Aid Experiment
Calculates Relative Risk (RR), Number Needed to Harm (NNH), and Absolute Risk Differences (ARD)
"""

import sqlite3
import pandas as pd
import numpy as np
from scipy import stats
import os

# Paths relative to this script (2 levels deep: Analyses_Production/01_Outcomes/)
SCRIPT_DIR = os.path.dirname(os.path.abspath(__file__))
BASE_DIR = os.path.join(SCRIPT_DIR, '../..')

# Connect to the database
conn = sqlite3.connect(os.path.join(BASE_DIR, 'Survey_Data/peshmerga_survey.db'))

# Load the medical aid data
query = """
SELECT
    response_id,
    help_displaced_sunni,
    help_sunni_collaborator,
    help_local_daesh,
    help_other_peshmerga,
    help_foreign_daesh
FROM intergroup_attitudes
"""

df = pd.read_sql_query(query, conn)
conn.close()

print("="*80)
print("ALTERNATIVE EFFECT SIZE MEASURES: RR, NNH, ABSOLUTE RISK DIFFERENCES")
print("="*80)

# Define "harm" as refusing aid (response = 4: "Not at all likely")
# We'll calculate for both strict definition (4 only) and inclusive (3 or 4)

def calculate_effect_sizes(group1_data, group2_data, group1_name, group2_name, comparison_name):
    """
    Calculate RR, ARD, and NNH for a comparison.
    group1 is the reference/baseline, group2 is the comparison group
    """
    # Remove NaN values
    g1 = group1_data.dropna()
    g2 = group2_data.dropna()

    # Strict definition: "Not at all likely" (4)
    risk_g1_strict = (g1 == 4).sum() / len(g1)
    risk_g2_strict = (g2 == 4).sum() / len(g2)

    # Inclusive definition: "Not at all likely" (4) or "Unlikely" (3)
    risk_g1_incl = ((g1 == 4) | (g1 == 3)).sum() / len(g1)
    risk_g2_incl = ((g2 == 4) | (g2 == 3)).sum() / len(g2)

    # Calculate effect sizes for strict definition
    ard_strict = risk_g2_strict - risk_g1_strict
    rr_strict = risk_g2_strict / risk_g1_strict if risk_g1_strict > 0 else np.inf
    nnh_strict = 1 / abs(ard_strict) if ard_strict != 0 else np.inf

    # Calculate effect sizes for inclusive definition
    ard_incl = risk_g2_incl - risk_g1_incl
    rr_incl = risk_g2_incl / risk_g1_incl if risk_g1_incl > 0 else np.inf
    nnh_incl = 1 / abs(ard_incl) if ard_incl != 0 else np.inf

    # Chi-square test for strict definition
    contingency_strict = np.array([
        [(g1 == 4).sum(), (g1 != 4).sum()],
        [(g2 == 4).sum(), (g2 != 4).sum()]
    ])
    chi2_strict, p_strict = stats.chi2_contingency(contingency_strict)[:2]

    # Chi-square test for inclusive definition
    contingency_incl = np.array([
        [((g1 == 4) | (g1 == 3)).sum(), ((g1 != 4) & (g1 != 3)).sum()],
        [((g2 == 4) | (g2 == 3)).sum(), ((g2 != 4) & (g2 != 3)).sum()]
    ])
    chi2_incl, p_incl = stats.chi2_contingency(contingency_incl)[:2]

    return {
        'comparison': comparison_name,
        'group1': group1_name,
        'group2': group2_name,
        'n1': len(g1),
        'n2': len(g2),
        # Strict definition results
        'risk_g1_strict': risk_g1_strict,
        'risk_g2_strict': risk_g2_strict,
        'ard_strict': ard_strict,
        'rr_strict': rr_strict,
        'nnh_strict': nnh_strict,
        'p_strict': p_strict,
        # Inclusive definition results
        'risk_g1_incl': risk_g1_incl,
        'risk_g2_incl': risk_g2_incl,
        'ard_incl': ard_incl,
        'rr_incl': rr_incl,
        'nnh_incl': nnh_incl,
        'p_incl': p_incl
    }

# Define comparisons
comparisons = [
    (df['help_other_peshmerga'], df['help_displaced_sunni'],
     'Peshmerga', 'Displaced Sunni', 'Ethnic Effect'),

    (df['help_displaced_sunni'], df['help_sunni_collaborator'],
     'Displaced Sunni', 'Sunni Collaborator', 'Political Allegiance + Betrayal'),

    (df['help_foreign_daesh'], df['help_local_daesh'],
     'Foreign ISIS', 'Local ISIS', 'Betrayal Effect'),

    (df['help_sunni_collaborator'], df['help_local_daesh'],
     'Sunni Collaborator', 'Local ISIS', 'Combatant Effect'),

    (df['help_other_peshmerga'], df['help_local_daesh'],
     'Peshmerga', 'Local ISIS', 'Full Hierarchy (All Factors Combined)')
]

results = []
for g1_data, g2_data, g1_name, g2_name, comp_name in comparisons:
    result = calculate_effect_sizes(g1_data, g2_data, g1_name, g2_name, comp_name)
    results.append(result)

# Print results
print("\n" + "="*80)
print("STRICT DEFINITION: 'Not at all likely' (Response = 4)")
print("="*80)

for r in results:
    print(f"\n{r['comparison']}: {r['group2']} vs {r['group1']}")
    print(f"  Risk {r['group1']}: {r['risk_g1_strict']:.3f} (n={r['n1']})")
    print(f"  Risk {r['group2']}: {r['risk_g2_strict']:.3f} (n={r['n2']})")
    print(f"  Absolute Risk Difference: {r['ard_strict']:+.3f}")
    print(f"  Relative Risk: {r['rr_strict']:.2f}")
    print(f"  Number Needed to Harm: {r['nnh_strict']:.1f}")
    print(f"  p-value: {r['p_strict']:.4f} {'***' if r['p_strict'] < 0.001 else '**' if r['p_strict'] < 0.01 else '*' if r['p_strict'] < 0.05 else 'ns'}")

print("\n" + "="*80)
print("INCLUSIVE DEFINITION: 'Not at all likely' OR 'Unlikely' (Response = 3 or 4)")
print("="*80)

for r in results:
    print(f"\n{r['comparison']}: {r['group2']} vs {r['group1']}")
    print(f"  Risk {r['group1']}: {r['risk_g1_incl']:.3f} (n={r['n1']})")
    print(f"  Risk {r['group2']}: {r['risk_g2_incl']:.3f} (n={r['n2']})")
    print(f"  Absolute Risk Difference: {r['ard_incl']:+.3f}")
    print(f"  Relative Risk: {r['rr_incl']:.2f}")
    print(f"  Number Needed to Harm: {r['nnh_incl']:.1f}")
    print(f"  p-value: {r['p_incl']:.4f} {'***' if r['p_incl'] < 0.001 else '**' if r['p_incl'] < 0.01 else '*' if r['p_incl'] < 0.05 else 'ns'}")

# Create formatted table for output
print("\n" + "="*80)
print("SUMMARY TABLE: ALTERNATIVE EFFECT SIZE MEASURES")
print("="*80)

# Create markdown table
table_lines = []
table_lines.append("\n# Table: Alternative Effect Size Measures for Medical Aid Refusal\n")
table_lines.append("## Strict Definition: 'Not at all likely' to provide aid\n")
table_lines.append("| Comparison | Group 1 | Group 2 | Risk G1 | Risk G2 | ARD | RR | NNH | p-value |")
table_lines.append("|------------|---------|---------|---------|---------|-----|----|----|---------|")

for r in results:
    sig = '***' if r['p_strict'] < 0.001 else '**' if r['p_strict'] < 0.01 else '*' if r['p_strict'] < 0.05 else ''
    nnh_str = f"{r['nnh_strict']:.1f}" if r['nnh_strict'] != np.inf else "∞"
    rr_str = f"{r['rr_strict']:.2f}" if r['rr_strict'] != np.inf else "∞"
    table_lines.append(
        f"| {r['comparison']} | {r['group1']} | {r['group2']} | "
        f"{r['risk_g1_strict']:.3f} | {r['risk_g2_strict']:.3f} | "
        f"{r['ard_strict']:+.3f} | {rr_str} | {nnh_str} | {r['p_strict']:.4f}{sig} |"
    )

table_lines.append("\n## Inclusive Definition: 'Not at all likely' OR 'Unlikely' to provide aid\n")
table_lines.append("| Comparison | Group 1 | Group 2 | Risk G1 | Risk G2 | ARD | RR | NNH | p-value |")
table_lines.append("|------------|---------|---------|---------|---------|-----|----|----|---------|")

for r in results:
    sig = '***' if r['p_incl'] < 0.001 else '**' if r['p_incl'] < 0.01 else '*' if r['p_incl'] < 0.05 else ''
    nnh_str = f"{r['nnh_incl']:.1f}" if r['nnh_incl'] != np.inf else "∞"
    rr_str = f"{r['rr_incl']:.2f}" if r['rr_incl'] != np.inf else "∞"
    table_lines.append(
        f"| {r['comparison']} | {r['group1']} | {r['group2']} | "
        f"{r['risk_g1_incl']:.3f} | {r['risk_g2_incl']:.3f} | "
        f"{r['ard_incl']:+.3f} | {rr_str} | {nnh_str} | {r['p_incl']:.4f}{sig} |"
    )

table_lines.append("\n**Notes:**")
table_lines.append("- **ARD**: Absolute Risk Difference (Risk Group 2 - Risk Group 1)")
table_lines.append("- **RR**: Relative Risk (Risk Group 2 / Risk Group 1)")
table_lines.append("- **NNH**: Number Needed to Harm (1 / |ARD|) - number of people who need to shift from Group 1 to Group 2 for one additional person to refuse aid")
table_lines.append("- Statistical significance assessed using chi-square tests")
table_lines.append("- *** p<0.001, ** p<0.01, * p<0.05")

table_content = "\n".join(table_lines)

# Save table
table_path = os.path.join(BASE_DIR, 'tables', 'table_alternative_effect_sizes.md')
with open(table_path, 'w') as f:
    f.write(table_content)

print(table_content)
print("\n" + "="*80)
print(f"Table saved to: {table_path}")
print("="*80)
