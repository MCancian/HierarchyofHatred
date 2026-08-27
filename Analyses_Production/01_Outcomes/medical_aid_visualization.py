#!/usr/bin/env python3
"""
Visualization of Medical Aid Experiment Results (Question 5.4)
Shows propensity to provide medical aid across 5 experimental treatment arms.
"""

import sqlite3
import pandas as pd
import matplotlib.pyplot as plt
import numpy as np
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

# Response labels (original: 1=Very Likely, 2=Somewhat Likely, 3=Not likely, 4=Not at all likely)
# We display in intuitive order: Very Likely first
response_labels = {
    1: 'Very Likely',
    2: 'Somewhat Likely',
    3: 'Not Likely',
    4: 'Not at All Likely'
}

# For the reversed scale used in regressions (higher = more willing):
# 4=Very Likely, 3=Somewhat Likely, 2=Not Likely, 1=Not at All Likely

# Condition columns and their labels
conditions = {
    'help_other_peshmerga': 'Other Peshmerga',
    'help_displaced_sunni': 'Displaced Sunni',
    'help_sunni_collaborator': 'Sunni Collaborator',
    'help_local_daesh': 'Local ISIS Fighter',
    'help_foreign_daesh': 'Foreign ISIS Fighter'
}

# Calculate response distributions for each condition
distributions = {}
for col, label in conditions.items():
    valid_responses = df[col].dropna()
    counts = valid_responses.value_counts().sort_index()
    # Ensure all 4 response categories are present
    for i in range(1, 5):
        if i not in counts.index:
            counts[i] = 0
    counts = counts.sort_index()
    # Convert to percentages
    percentages = (counts / counts.sum() * 100).to_dict()
    distributions[label] = percentages

# Create STACKED bar chart visualization
fig, ax = plt.subplots(figsize=(12, 7))

# Colors for each response category (from most willing to least willing)
colors = {
    1: '#2ecc71',  # Green - Very Likely
    2: '#f1c40f',  # Yellow - Somewhat Likely
    3: '#e67e22',  # Orange - Not Likely
    4: '#e74c3c'   # Red - Not at All Likely
}

condition_labels = list(conditions.values())
x = np.arange(len(condition_labels))
width = 0.6

# Create stacked bars
bottom = np.zeros(len(condition_labels))
for response_code in [1, 2, 3, 4]:  # Stack in order: Very Likely at bottom
    values = [distributions[cond].get(response_code, 0) for cond in condition_labels]
    bars = ax.bar(x, values, width, label=response_labels[response_code],
                  bottom=bottom, color=colors[response_code], edgecolor='white', linewidth=0.5)

    # Add percentage labels inside bars if tall enough
    for i, (bar, val) in enumerate(zip(bars, values)):
        if val > 2:  # Only label if segment is tall enough
            ax.text(bar.get_x() + bar.get_width()/2., bottom[i] + val/2,
                   f'{val:.0f}%', ha='center', va='center', fontsize=12,
                   fontweight='bold', color='black' if response_code in [2, 3] else 'white')

    bottom += values

# Customize the plot
ax.set_ylabel('Percentage of Respondents', fontweight='bold', fontsize=12)
ax.set_title('"Imagine that you met a [BLANK] who had a life-threatening injury.\n'
             'How likely would you be to offer life-saving assistance?"',
             fontweight='bold', fontsize=18)
ax.set_xticks(x)
ax.set_xticklabels(condition_labels, fontweight='bold', fontsize=11)
ax.legend(title='Response', loc='lower left', fontsize=10)
ax.set_ylim(0, 105)

# Add sample sizes below x-axis labels
for i, cond_col in enumerate(conditions.keys()):
    n = df[cond_col].notna().sum()
    ax.text(i, -8, f'n={n}', ha='center', va='top', fontsize=9, style='italic')

# Add x-axis title with proper spacing below n-numbers
ax.set_xlabel('Target Identity', fontweight='bold', fontsize=14, labelpad=25)

# Create output directory
output_dir = os.path.join(BASE_DIR, 'figures/Outcomes')
os.makedirs(output_dir, exist_ok=True)

plt.tight_layout()
output_path = os.path.join(output_dir, 'figure4_medical_aid_by_condition.png')
plt.savefig(output_path, dpi=300, bbox_inches='tight')
print(f"Saved: {output_path}")

# Also save as PDF
output_path_pdf = os.path.join(output_dir, 'figure4_medical_aid_by_condition.pdf')
plt.savefig(output_path_pdf, bbox_inches='tight')
print(f"Saved: {output_path_pdf}")

# Print summary statistics
print("\n" + "="*80)
print("MEDICAL AID RESPONSE DISTRIBUTIONS BY CONDITION")
print("="*80)
for cond, dist in distributions.items():
    print(f"\n{cond}:")
    for resp_code, pct in sorted(dist.items()):
        print(f"  {response_labels[resp_code]}: {pct:.1f}%")
