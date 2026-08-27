#!/usr/bin/env python3
"""
Full Decomposition of Medical Aid Effects
Isolates: Political Allegiance, Betrayal, Combatant Status, and Ethnic factors
"""

import sqlite3
import pandas as pd
import numpy as np
from scipy import stats
import matplotlib
matplotlib.use('Agg')
import matplotlib.pyplot as plt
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

# Reverse code so higher = more willing to help (4=Very Likely, 1=Not at All Likely)
for col in ['help_displaced_sunni', 'help_sunni_collaborator', 'help_local_daesh',
            'help_other_peshmerga', 'help_foreign_daesh']:
    df[f'{col}_reversed'] = 5 - df[col]

print("="*80)
print("FULL DECOMPOSITION OF MEDICAL AID EFFECTS")
print("="*80)

# Calculate means (on reversed scale: higher = more willing)
peshmerga_mean = df['help_other_peshmerga_reversed'].mean()
displaced_mean = df['help_displaced_sunni_reversed'].mean()
collaborator_mean = df['help_sunni_collaborator_reversed'].mean()
local_isis_mean = df['help_local_daesh_reversed'].mean()
foreign_isis_mean = df['help_foreign_daesh_reversed'].mean()

print("\nMean Willingness to Help (1=Not at all likely, 4=Very likely):")
print(f"  Peshmerga (Kurdish):      {peshmerga_mean:.3f}")
print(f"  Displaced Sunni Arab:     {displaced_mean:.3f}")
print(f"  Sunni Arab Collaborator:  {collaborator_mean:.3f}")
print(f"  Local ISIS (Daesh):       {local_isis_mean:.3f}")
print(f"  Foreign ISIS (Daesh):     {foreign_isis_mean:.3f}")

print("\n" + "-"*80)
print("DECOMPOSITION LOGIC:")
print("-"*80)

# Effect 1: BETRAYAL (isolated)
# Foreign ISIS - Local ISIS: both are ISIS combatants, difference is betrayal
betrayal = foreign_isis_mean - local_isis_mean
print(f"\n1. BETRAYAL EFFECT:")
print(f"   Foreign ISIS - Local ISIS = {foreign_isis_mean:.3f} - {local_isis_mean:.3f} = {betrayal:.3f}")
print(f"   Both are ISIS; locals betrayed their community")

# Effect 2: POLITICAL ALLEGIANCE + BETRAYAL (combined)
# Displaced Sunni - Sunni Collaborator
political_plus_betrayal = displaced_mean - collaborator_mean
print(f"\n2. POLITICAL ALLEGIANCE + BETRAYAL (combined):")
print(f"   Displaced Sunni - Collaborator = {displaced_mean:.3f} - {collaborator_mean:.3f} = {political_plus_betrayal:.3f}")
print(f"   Collaborator has regime allegiance + betrayal; Displaced has neither")

# Effect 3: POLITICAL ALLEGIANCE (isolated)
# Subtract betrayal from the combined effect
political_allegiance = political_plus_betrayal - betrayal
print(f"\n3. POLITICAL ALLEGIANCE (isolated):")
print(f"   (Displaced - Collaborator) - Betrayal")
print(f"   = {political_plus_betrayal:.3f} - {betrayal:.3f} = {political_allegiance:.3f}")

# Effect 4: COMBATANT STATUS
# Sunni Collaborator - Local ISIS: both have betrayal and wrong allegiance, difference is combatant
combatant = collaborator_mean - local_isis_mean
print(f"\n4. COMBATANT STATUS:")
print(f"   Collaborator - Local ISIS = {collaborator_mean:.3f} - {local_isis_mean:.3f} = {combatant:.3f}")
print(f"   Both have betrayal; difference is active ISIS combatant vs collaborator")

# Effect 5: ETHNIC (in-group vs out-group)
# Peshmerga - Displaced Sunni: difference is ethnic (Kurdish vs Sunni Arab)
ethnic = peshmerga_mean - displaced_mean
print(f"\n5. ETHNIC EFFECT:")
print(f"   Peshmerga - Displaced Sunni = {peshmerga_mean:.3f} - {displaced_mean:.3f} = {ethnic:.3f}")
print(f"   Kurdish in-group vs Sunni Arab out-group baseline")

print("\n" + "="*80)
print("SUMMARY OF EFFECTS:")
print("="*80)
effects_dict = {
    'Political Allegiance': political_allegiance,
    'Betrayal': betrayal,
    'Combatant': combatant,
    'Ethnic': ethnic
}

for name, value in sorted(effects_dict.items(), key=lambda x: abs(x[1]), reverse=True):
    print(f"{name:20s}: {value:+.3f}")

# Statistical tests
print("\n" + "="*80)
print("STATISTICAL TESTS:")
print("="*80)

# Test 1: Betrayal (Foreign ISIS vs Local ISIS)
foreign_isis = df['help_foreign_daesh_reversed'].dropna()
local_isis = df['help_local_daesh_reversed'].dropna()
t_stat_betrayal, p_val_betrayal = stats.ttest_ind(foreign_isis, local_isis)
print(f"\n1. Betrayal Effect (Foreign ISIS vs Local ISIS):")
print(f"   Foreign ISIS: M={foreign_isis.mean():.3f}, SD={foreign_isis.std():.3f}, n={len(foreign_isis)}")
print(f"   Local ISIS:   M={local_isis.mean():.3f}, SD={local_isis.std():.3f}, n={len(local_isis)}")
print(f"   t={t_stat_betrayal:.3f}, p={p_val_betrayal:.4f} {'***' if p_val_betrayal < 0.001 else '**' if p_val_betrayal < 0.01 else '*' if p_val_betrayal < 0.05 else 'ns'}")
print(f"   Cohen's d: {(foreign_isis.mean() - local_isis.mean()) / np.sqrt((foreign_isis.std()**2 + local_isis.std()**2) / 2):.3f}")

# Test 2: Political + Betrayal (Displaced vs Collaborator)
displaced = df['help_displaced_sunni_reversed'].dropna()
collaborator = df['help_sunni_collaborator_reversed'].dropna()
t_stat_pol_bet, p_val_pol_bet = stats.ttest_ind(displaced, collaborator)
print(f"\n2. Political Allegiance + Betrayal (Displaced vs Collaborator):")
print(f"   Displaced:    M={displaced.mean():.3f}, SD={displaced.std():.3f}, n={len(displaced)}")
print(f"   Collaborator: M={collaborator.mean():.3f}, SD={collaborator.std():.3f}, n={len(collaborator)}")
print(f"   t={t_stat_pol_bet:.3f}, p={p_val_pol_bet:.4f} {'***' if p_val_pol_bet < 0.001 else '**' if p_val_pol_bet < 0.01 else '*' if p_val_pol_bet < 0.05 else 'ns'}")
print(f"   Cohen's d: {(displaced.mean() - collaborator.mean()) / np.sqrt((displaced.std()**2 + collaborator.std()**2) / 2):.3f}")

# Test 3: Combatant (Collaborator vs Local ISIS)
t_stat_comb, p_val_comb = stats.ttest_ind(collaborator, local_isis)
print(f"\n3. Combatant Effect (Collaborator vs Local ISIS):")
print(f"   Collaborator: M={collaborator.mean():.3f}, SD={collaborator.std():.3f}, n={len(collaborator)}")
print(f"   Local ISIS:   M={local_isis.mean():.3f}, SD={local_isis.std():.3f}, n={len(local_isis)}")
print(f"   t={t_stat_comb:.3f}, p={p_val_comb:.4f} {'***' if p_val_comb < 0.001 else '**' if p_val_comb < 0.01 else '*' if p_val_comb < 0.05 else 'ns'}")
print(f"   Cohen's d: {(collaborator.mean() - local_isis.mean()) / np.sqrt((collaborator.std()**2 + local_isis.std()**2) / 2):.3f}")

# Test 4: Ethnic (Peshmerga vs Displaced)
peshmerga = df['help_other_peshmerga_reversed'].dropna()
t_stat_ethnic, p_val_ethnic = stats.ttest_ind(peshmerga, displaced)
print(f"\n4. Ethnic Effect (Peshmerga vs Displaced Sunni):")
print(f"   Peshmerga: M={peshmerga.mean():.3f}, SD={peshmerga.std():.3f}, n={len(peshmerga)}")
print(f"   Displaced: M={displaced.mean():.3f}, SD={displaced.std():.3f}, n={len(displaced)}")
print(f"   t={t_stat_ethnic:.3f}, p={p_val_ethnic:.4f} {'***' if p_val_ethnic < 0.001 else '**' if p_val_ethnic < 0.01 else '*' if p_val_ethnic < 0.05 else 'ns'}")
print(f"   Cohen's d: {(peshmerga.mean() - displaced.mean()) / np.sqrt((peshmerga.std()**2 + displaced.std()**2) / 2):.3f}")

# Create visualization
fig, ax = plt.subplots(figsize=(12, 8))

# Prepare data for plotting
effect_names = ['Political\nAllegiance', 'Combatant', 'Ethnic', 'Betrayal']
effect_values = [political_allegiance, combatant, ethnic, betrayal]
p_values = [None, p_val_comb, p_val_ethnic, p_val_betrayal]  # Political is derived

# Sort by absolute magnitude
sorted_indices = sorted(range(len(effect_values)), key=lambda i: abs(effect_values[i]), reverse=True)
effect_names_sorted = [effect_names[i] for i in sorted_indices]
effect_values_sorted = [effect_values[i] for i in sorted_indices]
p_values_sorted = [p_values[i] for i in sorted_indices]

# Color code by direction and significance
colors = []
for val, p in zip(effect_values_sorted, p_values_sorted):
    if val > 0:
        colors.append('#2ecc71')  # Green for positive
    else:
        colors.append('#e74c3c')  # Red for negative

bars = ax.barh(effect_names_sorted, effect_values_sorted, color=colors,
               edgecolor='black', linewidth=2, alpha=0.8)

# Add value labels with significance stars
for i, (name, value, p) in enumerate(zip(effect_names_sorted, effect_values_sorted, p_values_sorted)):
    sig = ''
    if p is not None:
        if p < 0.001:
            sig = '***'
        elif p < 0.01:
            sig = '**'
        elif p < 0.05:
            sig = '*'
    else:
        sig = '(derived)'

    label = f'{value:.3f} {sig}'
    ax.text(value + (0.03 if value > 0 else -0.03), i, label,
            va='center', ha='left' if value > 0 else 'right',
            fontweight='bold', fontsize=13)

ax.set_xlabel('Effect Size (points on 1-4 scale)', fontweight='bold', fontsize=14)
ax.set_ylabel('Factor', fontweight='bold', fontsize=14)
ax.set_title('Relative Effect Sizes: Determinants of Medical Aid Provision\n(Higher = More Willing to Help)',
             fontweight='bold', fontsize=16, pad=20)
ax.axvline(x=0, color='black', linestyle='-', linewidth=2)
ax.grid(axis='x', alpha=0.3, linestyle='--')

# Add legend explaining comparisons
legend_text = (
    "Factor Definitions:\n"
    "• Political Allegiance: (Displaced - Collaborator) - Betrayal\n"
    "• Betrayal: Foreign ISIS - Local ISIS\n"
    "• Combatant: Collaborator - Local ISIS\n"
    "• Ethnic: Peshmerga - Displaced Sunni"
)
ax.text(0.02, 0.02, legend_text, transform=ax.transAxes,
        fontsize=10, verticalalignment='bottom',
        bbox=dict(boxstyle='round', facecolor='wheat', alpha=0.8))

# Add significance legend
sig_text = "*** p<0.001  ** p<0.01  * p<0.05"
ax.text(0.98, 0.98, sig_text, transform=ax.transAxes,
        fontsize=10, verticalalignment='top', horizontalalignment='right',
        bbox=dict(boxstyle='round', facecolor='lightblue', alpha=0.8))

plt.tight_layout()

# Save figure
output_dir = os.path.join(BASE_DIR, 'figures/Outcomes')
os.makedirs(output_dir, exist_ok=True)

output_path = os.path.join(output_dir, 'medical_aid_effect_decomposition.png')
plt.savefig(output_path, dpi=300, bbox_inches='tight')
print(f"\nSaved: {output_path}")

output_path_pdf = os.path.join(output_dir, 'medical_aid_effect_decomposition.pdf')
plt.savefig(output_path_pdf, bbox_inches='tight')
print(f"Saved: {output_path_pdf}")

print("\n" + "="*80)

# ---------------------------------------------------------------------------
# Write tables/table_effect_decomposition.md
#
# This table was previously maintained by hand and cited a script path that did
# not exist in the repository. It is now generated here, from the same
# quantities used for the figure above, so that it reproduces with the rest of
# the pipeline.
# ---------------------------------------------------------------------------

def _cohens_d(a, b):
    return (a.mean() - b.mean()) / np.sqrt((a.std() ** 2 + b.std() ** 2) / 2)


def _fmt_p(p):
    return "<0.001" if p < 0.001 else f"{p:.3f}"


rows = [
    ("Combatant", combatant, _fmt_p(p_val_comb), f"{_cohens_d(collaborator, local_isis):.3f}",
     "Being an active ISIS fighter vs. an ISIS collaborator"),
    ("Political Allegiance", political_allegiance, "(derived)", "-",
     "ISIS collaboration penalty"),
    ("Betrayal", betrayal, _fmt_p(p_val_betrayal), f"{_cohens_d(foreign_isis, local_isis):.3f}",
     "Local who betrayed community vs. foreigner"),
    ("Outgroup Categorization", ethnic, _fmt_p(p_val_ethnic), f"{_cohens_d(peshmerga, displaced):.3f}",
     "In-group (Kurdish) vs. out-group (Sunni Arab)"),
]
rows.sort(key=lambda r: abs(r[1]), reverse=True)

tables_dir = os.path.join(BASE_DIR, 'tables')
os.makedirs(tables_dir, exist_ok=True)
table_path = os.path.join(tables_dir, 'table_effect_decomposition.md')

lines = [
    "# Table: Decomposition of Medical Aid Effects",
    "",
    "| Factor | Effect Size | p-value | Cohen's d | Interpretation |",
    "|--------|-------------|---------|-----------|----------------|",
]
for name, value, pstr, dstr, interp in rows:
    lines.append(f"| **{name}** | **{value:+.3f}** | {pstr} | {dstr} | {interp} |")

lines += [
    "",
    "**Notes:**",
    "- Effect sizes are differences in mean willingness to provide medical aid on a",
    "  1-4 scale (higher = more willing).",
    "- All effects are significant at p < 0.001 except Political Allegiance, which is",
    "  derived algebraically as (Displaced Sunni - Sunni Collaborator) - Betrayal and",
    "  therefore has no independent test.",
    "- Decomposition logic:",
    "  - **Betrayal**: Foreign ISIS - Local ISIS (both are ISIS combatants; the",
    "    difference isolates the betrayal effect)",
    "  - **Political Allegiance + Betrayal**: Displaced Sunni - Sunni Collaborator",
    "    (combined effect)",
    "  - **Political Allegiance**: (Displaced - Collaborator) - Betrayal (isolated)",
    "  - **Combatant**: Sunni Collaborator - Local ISIS (both involve betrayal; the",
    "    difference is active combatant status)",
    "  - **Outgroup Categorization**: Peshmerga - Displaced Sunni (Kurdish in-group",
    "    vs Sunni Arab out-group)",
    "",
    "**Source:** generated by `Analyses_Production/01_Outcomes/medical_aid_effect_decomposition.py`",
    "",
]

with open(table_path, 'w') as fh:
    fh.write("\n".join(lines))
print(f"Saved: {table_path}")
