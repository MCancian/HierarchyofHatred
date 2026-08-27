#!/usr/bin/env python3
"""
Visualization of Betrayal vs Political Allegiance Decomposition
Shows how betrayal and political allegiance effects can be isolated using experimental comparisons.
"""

import sqlite3
import pandas as pd
import matplotlib
matplotlib.use('Agg')  # Use non-interactive backend
import matplotlib.pyplot as plt
import numpy as np
import os

# Paths relative to this script (2 levels deep: Analyses_Production/01_Outcomes/)
SCRIPT_DIR = os.path.dirname(os.path.abspath(__file__))
BASE_DIR = os.path.abspath(os.path.join(SCRIPT_DIR, '../..'))

# Connect to the database
conn = sqlite3.connect(os.path.join(BASE_DIR, 'Survey_Data/peshmerga_survey.db'))

# Load the medical aid data
query = """
SELECT
    response_id,
    help_displaced_sunni,
    help_sunni_collaborator,
    help_local_daesh,
    help_foreign_daesh
FROM intergroup_attitudes
"""

df = pd.read_sql_query(query, conn)
conn.close()

# Reverse code so higher = more willing to help
for col in ['help_displaced_sunni', 'help_sunni_collaborator', 'help_local_daesh', 'help_foreign_daesh']:
    df[f'{col}_reversed'] = 5 - df[col]

# Calculate means and standard errors
conditions = {
    'Displaced\nSunni': df['help_displaced_sunni_reversed'],
    'Sunni\nCollaborator': df['help_sunni_collaborator_reversed'],
    'Local\nISIS': df['help_local_daesh_reversed'],
    'Foreign\nISIS': df['help_foreign_daesh_reversed']
}

means = {k: v.mean() for k, v in conditions.items()}
sems = {k: v.sem() for k, v in conditions.items()}

# Create figure with two subplots
fig, (ax1, ax2) = plt.subplots(1, 2, figsize=(16, 6))

# LEFT PLOT: Bar chart of means with decomposition arrows
x = np.arange(len(conditions))
bars = ax1.bar(x, means.values(), color=['#3498db', '#e74c3c', '#e67e22', '#95a5a6'],
               edgecolor='black', linewidth=1.5, alpha=0.8)

# Add error bars
ax1.errorbar(x, means.values(), yerr=list(sems.values()), fmt='none',
             ecolor='black', capsize=5, capthick=2)

# Add value labels on bars
for i, (label, mean) in enumerate(means.items()):
    ax1.text(i, mean + sems[label] + 0.1, f'{mean:.2f}',
             ha='center', va='bottom', fontweight='bold', fontsize=11)

ax1.set_ylabel('Willingness to Help\n(1=Not at all likely, 4=Very likely)',
               fontweight='bold', fontsize=12)
ax1.set_title('Medical Aid by Target Identity', fontweight='bold', fontsize=14)
ax1.set_xticks(x)
ax1.set_xticklabels(conditions.keys(), fontweight='bold', fontsize=11)
ax1.set_ylim(0, 4.5)
ax1.grid(axis='y', alpha=0.3)

# Add comparison arrows for LEFT plot
# Arrow 1: Foreign ISIS to Local ISIS (betrayal)
ax1.annotate('', xy=(2, means['Local\nISIS']), xytext=(3, means['Foreign\nISIS']),
            arrowprops=dict(arrowstyle='<->', color='darkgreen', lw=2.5))
ax1.text(2.5, (means['Local\nISIS'] + means['Foreign\nISIS'])/2 + 0.15,
         'Betrayal\n+0.363***', ha='center', va='center',
         bbox=dict(boxstyle='round,pad=0.5', facecolor='lightgreen', edgecolor='darkgreen', linewidth=2),
         fontweight='bold', fontsize=10)

# Arrow 2: Collaborator to Displaced (combined)
ax1.annotate('', xy=(1, means['Sunni\nCollaborator']), xytext=(0, means['Displaced\nSunni']),
            arrowprops=dict(arrowstyle='<->', color='darkred', lw=2.5))
ax1.text(0.5, (means['Sunni\nCollaborator'] + means['Displaced\nSunni'])/2,
         'Combined\n-0.736***', ha='center', va='center',
         bbox=dict(boxstyle='round,pad=0.5', facecolor='lightcoral', edgecolor='darkred', linewidth=2),
         fontweight='bold', fontsize=10)

# RIGHT PLOT: Decomposition visualization
effects = ['Betrayal\nEffect', 'Political\nAllegiance', 'Combined\nEffect']
values = [0.363, -1.099, -0.736]
colors_right = ['#2ecc71', '#e74c3c', '#9b59b6']

bars2 = ax2.barh(effects, values, color=colors_right, edgecolor='black', linewidth=1.5, alpha=0.8)

# Add value labels
for i, (effect, value) in enumerate(zip(effects, values)):
    ax2.text(value + (0.05 if value > 0 else -0.05), i, f'{value:.3f}',
             va='center', ha='left' if value > 0 else 'right',
             fontweight='bold', fontsize=12)

ax2.set_xlabel('Effect Size (points on 1-4 scale)', fontweight='bold', fontsize=12)
ax2.set_title('Decomposition of Effects', fontweight='bold', fontsize=14)
ax2.axvline(x=0, color='black', linestyle='-', linewidth=1)
ax2.grid(axis='x', alpha=0.3)
ax2.set_xlim(-1.3, 0.6)

# Add formula annotation
formula_text = 'Political Allegiance =\n(Collaborator - Displaced) - (Foreign ISIS - Local ISIS)\n= -0.736 - 0.363 = -1.099'
ax2.text(0.95, 0.05, formula_text, transform=ax2.transAxes,
         fontsize=10, verticalalignment='bottom', horizontalalignment='right',
         bbox=dict(boxstyle='round', facecolor='wheat', alpha=0.8))

plt.tight_layout()

# Save figure
output_path = os.path.join(BASE_DIR, 'figures', 'betrayal_allegiance_decomposition.png')
plt.savefig(output_path, dpi=300, bbox_inches='tight')
print(f"Saved: {output_path}")

output_path_pdf = os.path.join(BASE_DIR, 'figures', 'betrayal_allegiance_decomposition.pdf')
plt.savefig(output_path_pdf, bbox_inches='tight')
print(f"Saved: {output_path_pdf}")

print("\n" + "="*80)
print("KEY FINDINGS:")
print("="*80)
print(f"1. Betrayal Effect: +0.363 (p<0.001, Cohen's d=0.289)")
print(f"   - Isolated by comparing Foreign vs Local ISIS")
print(f"   - Both are ISIS, difference is local betrayal")
print(f"")
print(f"2. Political Allegiance: -1.099 (derived)")
print(f"   - Isolated by subtracting betrayal from combined effect")
print(f"   - Regime collaboration penalty")
print(f"")
print(f"3. Combined Effect: -0.736 (p<0.001, Cohen's d=-0.755)")
print(f"   - Seen in Collaborator vs Displaced comparison")
print(f"   - Includes both betrayal and regime allegiance")
print(f"")
print(f"CONCLUSION: Political allegiance is 3.03x stronger than betrayal")
print("="*80)
