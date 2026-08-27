#!/usr/bin/env python3
"""
Analysis of Survey Questions 5.5, 5.6, 5.7 and Q146-Q148
Intergroup attitudes toward abuse by different military groups

Six comparison conditions:
1. Other party: Units 1,6,8 evaluating Unit 80 abuse
2. Other party: Units 2,4 evaluating Unit 70 abuse
3. General ingroup: All respondents on Peshmerga abuse
4. Own party: Units 1,6,8 evaluating Unit 70 abuse
5. Own party: Units 2,4 evaluating Unit 80 abuse
6. Outgroup: All Peshmerga on al-Hashd al-Shaabi abuse
"""

import sqlite3
import pandas as pd
import matplotlib
matplotlib.use('Agg')  # Non-interactive backend for server environments
import matplotlib.pyplot as plt
import numpy as np
import os

# Paths relative to this script (2 levels deep: Analyses_Production/01_Outcomes/)
SCRIPT_DIR = os.path.dirname(os.path.abspath(__file__))
BASE_DIR = os.path.abspath(os.path.join(SCRIPT_DIR, '../..'))
DB_PATH = os.path.join(BASE_DIR, 'Survey_Data/peshmerga_survey.db')
FIGURES_DIR = os.path.join(BASE_DIR, 'figures')
OUTCOMES_DIR = os.path.join(FIGURES_DIR, 'Outcomes')
os.makedirs(OUTCOMES_DIR, exist_ok=True)

# Connect to the database
conn = sqlite3.connect(DB_PATH)

# Load the data with unit membership
query = """
SELECT
    u.response_id,
    u.current_unit,
    ia.feelings_unit70_beating,
    ia.should_punish_unit70,
    ia.punishment_unit70,
    ia.feelings_unit80_beating,
    ia.should_punish_unit80,
    ia.punishment_unit80,
    ia.feelings_pesh_beating,
    ia.should_punish_pesh,
    ia.punishment_pesh,
    ia.feelings_hashd_beating,
    ia.should_punish_hashd,
    ia.punishment_hashd
FROM unit_recruitment u
JOIN intergroup_attitudes ia ON u.response_id = ia.response_id
"""

df = pd.read_sql_query(query, conn)
conn.close()

print("="*80)
print("INTERGROUP ATTITUDES ANALYSIS: Q5.5, 5.6, 5.7 AND Q146-Q148")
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

punishment_type_labels = {
    1: 'Military trial\n(Peshmerga)',
    2: 'Civilian trial\n(Kurdistan)',
    3: 'Civilian trial\n(Iraq)',
    4: 'Execution'
}

# Unit labels
unit_labels = {
    1: 'Unit 70',
    2: 'Unit 80',
    3: 'Integrated',
    4: 'Zeravani',
    5: 'Unaffiliated',
    6: 'Counter-terrorism',
    8: 'Bargry Firyakawtin',
    11: 'Volunteer'
}

# ============================================================================
# DEFINE FOUR COMBINED COMPARISON GROUPS
# ============================================================================

def create_combined_group_data(df, conditions, group_name):
    """
    Extract and combine data from multiple conditions.
    conditions: list of tuples (unit_filter, feelings_col, punish_col, punishment_col)
    """
    all_feelings = []
    all_punish = []
    all_punishment = []
    n_total = 0

    for unit_filter, feelings_col, punish_col, punishment_col in conditions:
        if unit_filter is not None:
            group_df = df[df['current_unit'].isin(unit_filter)].copy()
        else:
            group_df = df.copy()

        n_total += len(group_df)
        all_feelings.append(group_df[feelings_col].dropna())
        all_punish.append(group_df[punish_col].dropna())
        all_punishment.append(group_df[punishment_col].dropna())

    return {
        'name': group_name,
        'n_total': n_total,
        'feelings': pd.concat(all_feelings, ignore_index=True),
        'should_punish': pd.concat(all_punish, ignore_index=True),
        'punishment_type': pd.concat(all_punishment, ignore_index=True)
    }

def create_group_data(df, unit_filter, feelings_col, punish_col, punishment_col, group_name):
    """Extract data for a specific group condition."""
    if unit_filter is not None:
        group_df = df[df['current_unit'].isin(unit_filter)].copy()
    else:
        group_df = df.copy()

    return {
        'name': group_name,
        'n_total': len(group_df),
        'feelings': group_df[feelings_col].dropna(),
        'should_punish': group_df[punish_col].dropna(),
        'punishment_type': group_df[punishment_col].dropna()
    }

# Create the four combined groups
# Order: Own party, General ingroup, Other party, Outgroup
groups = []

# 1. Own party (combined): PUK evaluating Unit 70 + KDP evaluating Unit 80
groups.append(create_combined_group_data(
    df,
    [
        (puk_aligned, 'feelings_unit70_beating', 'should_punish_unit70', 'punishment_unit70'),
        (kdp_aligned, 'feelings_unit80_beating', 'should_punish_unit80', 'punishment_unit80')
    ],
    'Own Party\n(PUK→70 + KDP→80)'
))

# 2. General ingroup: All respondents on Peshmerga
groups.append(create_group_data(
    df, None,
    'feelings_pesh_beating', 'should_punish_pesh', 'punishment_pesh',
    'General Ingroup\n(All→Peshmerga)'
))

# 3. Other party (combined): PUK evaluating Unit 80 + KDP evaluating Unit 70
groups.append(create_combined_group_data(
    df,
    [
        (puk_aligned, 'feelings_unit80_beating', 'should_punish_unit80', 'punishment_unit80'),
        (kdp_aligned, 'feelings_unit70_beating', 'should_punish_unit70', 'punishment_unit70')
    ],
    'Other Party\n(PUK→80 + KDP→70)'
))

# 4. Outgroup: All Peshmerga on al-Hashd al-Shaabi
groups.append(create_group_data(
    df, None,
    'feelings_hashd_beating', 'should_punish_hashd', 'punishment_hashd',
    'Outgroup\n(All→Hashd)'
))

# ============================================================================
# PRINT SUMMARY STATISTICS
# ============================================================================

print("\n" + "="*80)
print("SAMPLE SIZES BY GROUP")
print("="*80)

for i, group in enumerate(groups, 1):
    print(f"\n{i}. {group['name'].replace(chr(10), ' ')}")
    print(f"   Total respondents: {group['n_total']}")
    print(f"   Answered feelings: {len(group['feelings'])}")
    print(f"   Answered should punish: {len(group['should_punish'])}")
    print(f"   Answered punishment type: {len(group['punishment_type'])}")

# ============================================================================
# GENERATE VISUALIZATIONS
# ============================================================================

print("\n" + "="*80)
print("GENERATING VISUALIZATIONS")
print("="*80)

# Define colors for each response category
feelings_colors = {
    1: '#e74c3c',  # Anger - Red
    2: '#9b59b6',  # Disgust - Purple
    3: '#f39c12',  # Shame - Orange
    4: '#27ae60',  # Pride - Green
    5: '#95a5a6',  # Nothing - Gray
    6: '#3498db'   # Don't believe - Blue
}

punish_colors = {
    1: '#27ae60',  # Yes - Green
    2: '#e74c3c'   # No - Red
}

punishment_type_colors = {
    1: '#3498db',  # Military trial - Blue
    2: '#2ecc71',  # Kurdistan civilian - Green
    3: '#f39c12',  # Iraqi civilian - Orange
    4: '#e74c3c'   # Execution - Red
}

def calculate_percentages(data, possible_values):
    """Calculate percentage distribution for a series."""
    counts = data.value_counts()
    total = len(data)
    percentages = {}
    for val in possible_values:
        if val in counts.index:
            percentages[val] = counts[val] / total * 100
        else:
            percentages[val] = 0
    return percentages

def add_bar_labels(ax, x_positions, data_list, possible_values, width=0.7, min_height=5):
    """Add percentage labels inside stacked bars."""
    for i, x_pos in enumerate(x_positions):
        bottom = 0
        for val in possible_values:
            height = data_list[i][val]
            if height >= min_height:  # Only show label if segment is tall enough
                # Position label in center of segment
                label_y = bottom + height / 2
                ax.text(x_pos, label_y, f'{height:.0f}%',
                       ha='center', va='center', fontsize=8,
                       fontweight='bold', color='white')
            bottom += height

# ============================================================================
# FIGURE 1: FEELINGS (Q5.5 / Q146)
# ============================================================================

fig1, ax1 = plt.subplots(figsize=(14, 8))

x = np.arange(len(groups))
width = 0.7
possible_feelings = [1, 2, 3, 4, 5, 6]

# Calculate percentages for each group
feelings_data = []
for group in groups:
    pcts = calculate_percentages(group['feelings'], possible_feelings)
    feelings_data.append(pcts)

# Create stacked bars
bottom = np.zeros(len(groups))
for val in possible_feelings:
    heights = [fd[val] for fd in feelings_data]
    ax1.bar(x, heights, width, bottom=bottom,
            color=feelings_colors[val], label=feelings_labels[val],
            edgecolor='white', linewidth=0.5)
    bottom += heights

# Add percentage labels
add_bar_labels(ax1, x, feelings_data, possible_feelings)

ax1.set_ylabel('Percentage of Respondents', fontweight='bold', fontsize=12)
ax1.set_title('Q5.5/Q146: Emotional Response to Abuse by Different Groups',
              fontweight='bold', fontsize=14)
ax1.set_xticks(x)
ax1.set_xticklabels([g['name'] for g in groups], fontsize=10)
ax1.legend(title='Emotional Response', bbox_to_anchor=(1.02, 1), loc='upper left')
ax1.set_ylim(0, 100)

# Add sample size annotations
for i, group in enumerate(groups):
    n = len(group['feelings'])
    ax1.text(i, 102, f'n={n}', ha='center', va='bottom', fontsize=9, fontweight='bold')

plt.tight_layout()
output_path_1 = os.path.join(FIGURES_DIR, 'intergroup_feelings.png')
plt.savefig(output_path_1, dpi=300, bbox_inches='tight')
plt.savefig(output_path_1.replace('.png', '.pdf'), bbox_inches='tight')
print(f"\n✓ Saved: {output_path_1}")

# ============================================================================
# FIGURE 2: SHOULD PUNISH (Q5.6 / Q147)
# ============================================================================

fig2, ax2 = plt.subplots(figsize=(14, 8))

possible_punish = [1, 2]

# Calculate percentages for each group
punish_data = []
for group in groups:
    pcts = calculate_percentages(group['should_punish'], possible_punish)
    punish_data.append(pcts)

# Create stacked bars
bottom = np.zeros(len(groups))
for val in possible_punish:
    heights = [pd[val] for pd in punish_data]
    ax2.bar(x, heights, width, bottom=bottom,
            color=punish_colors[val], label=punish_labels[val],
            edgecolor='white', linewidth=0.5)
    bottom += heights

# Add percentage labels
add_bar_labels(ax2, x, punish_data, possible_punish)

ax2.set_ylabel('Percentage of Respondents', fontweight='bold', fontsize=12)
ax2.set_title('Q5.6/Q147: Should the Group Members Be Punished?',
              fontweight='bold', fontsize=14)
ax2.set_xticks(x)
ax2.set_xticklabels([g['name'] for g in groups], fontsize=10)
ax2.legend(title='Should Punish?', bbox_to_anchor=(1.02, 1), loc='upper left')
ax2.set_ylim(0, 100)

# Add sample size annotations
for i, group in enumerate(groups):
    n = len(group['should_punish'])
    ax2.text(i, 102, f'n={n}', ha='center', va='bottom', fontsize=9, fontweight='bold')

plt.tight_layout()
output_path_2 = os.path.join(FIGURES_DIR, 'intergroup_should_punish.png')
plt.savefig(output_path_2, dpi=300, bbox_inches='tight')
plt.savefig(output_path_2.replace('.png', '.pdf'), bbox_inches='tight')
print(f"✓ Saved: {output_path_2}")

# ============================================================================
# FIGURE 3: PUNISHMENT TYPE (Q5.7 / Q148)
# ============================================================================

fig3, ax3 = plt.subplots(figsize=(14, 8))

possible_punishment = [1, 2, 3, 4]

# Calculate percentages for each group
punishment_data = []
for group in groups:
    pcts = calculate_percentages(group['punishment_type'], possible_punishment)
    punishment_data.append(pcts)

# Create stacked bars
bottom = np.zeros(len(groups))
for val in possible_punishment:
    heights = [pd[val] for pd in punishment_data]
    ax3.bar(x, heights, width, bottom=bottom,
            color=punishment_type_colors[val], label=punishment_type_labels[val],
            edgecolor='white', linewidth=0.5)
    bottom += heights

# Add percentage labels
add_bar_labels(ax3, x, punishment_data, possible_punishment)

ax3.set_ylabel('Percentage of Respondents', fontweight='bold', fontsize=12)
ax3.set_title('Q5.7/Q148: Appropriate Punishment Type (Among Those Who Said Yes to Punishment)',
              fontweight='bold', fontsize=14)
ax3.set_xticks(x)
ax3.set_xticklabels([g['name'] for g in groups], fontsize=10)
ax3.legend(title='Punishment Type', bbox_to_anchor=(1.02, 1), loc='upper left')
ax3.set_ylim(0, 100)

# Add sample size annotations
for i, group in enumerate(groups):
    n = len(group['punishment_type'])
    ax3.text(i, 102, f'n={n}', ha='center', va='bottom', fontsize=9, fontweight='bold')

plt.tight_layout()
output_path_3 = os.path.join(FIGURES_DIR, 'intergroup_punishment_type.png')
plt.savefig(output_path_3, dpi=300, bbox_inches='tight')
plt.savefig(output_path_3.replace('.png', '.pdf'), bbox_inches='tight')
print(f"✓ Saved: {output_path_3}")

# ============================================================================
# COMBINED FIGURE (3 PANELS)
# ============================================================================

fig, axes = plt.subplots(3, 1, figsize=(14, 18))
fig.suptitle('Intergroup Attitudes Toward Abuse: Own Party vs Other Party vs Outgroup',
             fontsize=16, fontweight='bold', y=0.995)

# Panel A: Feelings
ax_a = axes[0]
bottom = np.zeros(len(groups))
for val in possible_feelings:
    heights = [fd[val] for fd in feelings_data]
    ax_a.bar(x, heights, width, bottom=bottom,
             color=feelings_colors[val], label=feelings_labels[val],
             edgecolor='white', linewidth=0.5)
    bottom += heights
add_bar_labels(ax_a, x, feelings_data, possible_feelings, min_height=6)

ax_a.set_ylabel('Percentage', fontweight='bold', fontsize=11)
ax_a.set_title('A. Emotional Response (Q5.5/Q146)', fontweight='bold', fontsize=13, loc='left')
ax_a.set_xticks(x)
ax_a.set_xticklabels([g['name'] for g in groups], fontsize=9)
ax_a.legend(title='Response', bbox_to_anchor=(1.02, 1), loc='upper left', fontsize=9)
ax_a.set_ylim(0, 105)
for i, group in enumerate(groups):
    n = len(group['feelings'])
    ax_a.text(i, 102, f'n={n}', ha='center', va='bottom', fontsize=8, fontweight='bold')

# Panel B: Should Punish
ax_b = axes[1]
bottom = np.zeros(len(groups))
for val in possible_punish:
    heights = [pd[val] for pd in punish_data]
    ax_b.bar(x, heights, width, bottom=bottom,
             color=punish_colors[val], label=punish_labels[val],
             edgecolor='white', linewidth=0.5)
    bottom += heights
add_bar_labels(ax_b, x, punish_data, possible_punish, min_height=6)

ax_b.set_ylabel('Percentage', fontweight='bold', fontsize=11)
ax_b.set_title('B. Should Be Punished? (Q5.6/Q147)', fontweight='bold', fontsize=13, loc='left')
ax_b.set_xticks(x)
ax_b.set_xticklabels([g['name'] for g in groups], fontsize=9)
ax_b.legend(title='Response', bbox_to_anchor=(1.02, 1), loc='upper left', fontsize=9)
ax_b.set_ylim(0, 105)
for i, group in enumerate(groups):
    n = len(group['should_punish'])
    ax_b.text(i, 102, f'n={n}', ha='center', va='bottom', fontsize=8, fontweight='bold')

# Panel C: Punishment Type
ax_c = axes[2]
bottom = np.zeros(len(groups))
for val in possible_punishment:
    heights = [pd[val] for pd in punishment_data]
    ax_c.bar(x, heights, width, bottom=bottom,
             color=punishment_type_colors[val], label=punishment_type_labels[val],
             edgecolor='white', linewidth=0.5)
    bottom += heights
add_bar_labels(ax_c, x, punishment_data, possible_punishment, min_height=6)

ax_c.set_ylabel('Percentage', fontweight='bold', fontsize=11)
ax_c.set_title('C. Punishment Type (Q5.7/Q148)', fontweight='bold', fontsize=13, loc='left')
ax_c.set_xticks(x)
ax_c.set_xticklabels([g['name'] for g in groups], fontsize=9)
ax_c.legend(title='Response', bbox_to_anchor=(1.02, 1), loc='upper left', fontsize=9)
ax_c.set_ylim(0, 105)
for i, group in enumerate(groups):
    n = len(group['punishment_type'])
    ax_c.text(i, 102, f'n={n}', ha='center', va='bottom', fontsize=8, fontweight='bold')

plt.tight_layout()
output_path_combined = os.path.join(FIGURES_DIR, 'intergroup_attitudes_combined.png')
plt.savefig(output_path_combined, dpi=300, bbox_inches='tight')
plt.savefig(output_path_combined.replace('.png', '.pdf'), bbox_inches='tight')
print(f"✓ Saved: {output_path_combined}")

# ============================================================================
# 2-PANEL FIGURE (FOR MAIN PAPER - EMOTIONS + PUNISHMENT ONLY)
# ============================================================================

fig2, axes2 = plt.subplots(2, 1, figsize=(14, 12))
fig2.suptitle('Attitudes Towards Different Groups Committing Hateful Behaviors',
              fontsize=16, fontweight='bold', y=0.995)

# Panel A: Feelings
ax_a2 = axes2[0]
bottom = np.zeros(len(groups))
for val in possible_feelings:
    heights = [fd[val] for fd in feelings_data]
    ax_a2.bar(x, heights, width, bottom=bottom,
              color=feelings_colors[val], label=feelings_labels[val],
              edgecolor='white', linewidth=0.5)
    bottom += heights
add_bar_labels(ax_a2, x, feelings_data, possible_feelings, min_height=6)

ax_a2.set_ylabel('Percentage', fontweight='bold', fontsize=11)
ax_a2.set_title('A. Emotional Response (Q5.5/Q146)', fontweight='bold', fontsize=13, loc='left')
ax_a2.set_xticks(x)
ax_a2.set_xticklabels([g['name'] for g in groups], fontsize=9)
ax_a2.legend(title='Response', bbox_to_anchor=(1.02, 1), loc='upper left', fontsize=9)
ax_a2.set_ylim(0, 105)
for i, group in enumerate(groups):
    n = len(group['feelings'])
    ax_a2.text(i, 102, f'n={n}', ha='center', va='bottom', fontsize=8, fontweight='bold')

# Panel B: Should Punish
ax_b2 = axes2[1]
bottom = np.zeros(len(groups))
for val in possible_punish:
    heights = [pd[val] for pd in punish_data]
    ax_b2.bar(x, heights, width, bottom=bottom,
              color=punish_colors[val], label=punish_labels[val],
              edgecolor='white', linewidth=0.5)
    bottom += heights
add_bar_labels(ax_b2, x, punish_data, possible_punish, min_height=6)

ax_b2.set_ylabel('Percentage', fontweight='bold', fontsize=11)
ax_b2.set_title('B. Should Be Punished? (Q5.6/Q147)', fontweight='bold', fontsize=13, loc='left')
ax_b2.set_xticks(x)
ax_b2.set_xticklabels([g['name'] for g in groups], fontsize=9)
ax_b2.legend(title='Response', bbox_to_anchor=(1.02, 1), loc='upper left', fontsize=9)
ax_b2.set_ylim(0, 105)
for i, group in enumerate(groups):
    n = len(group['should_punish'])
    ax_b2.text(i, 102, f'n={n}', ha='center', va='bottom', fontsize=8, fontweight='bold')

plt.tight_layout()
output_path_2panel = os.path.join(OUTCOMES_DIR, 'intergroup_attitudes_2panel.png')
plt.savefig(output_path_2panel, dpi=300, bbox_inches='tight')
plt.savefig(output_path_2panel.replace('.png', '.pdf'), bbox_inches='tight')
print(f"✓ Saved: {output_path_2panel}")

# ============================================================================
# DETAILED STATISTICS OUTPUT
# ============================================================================

print("\n" + "="*80)
print("DETAILED RESPONSE DISTRIBUTIONS")
print("="*80)

for i, group in enumerate(groups, 1):
    print(f"\n{'='*60}")
    print(f"GROUP {i}: {group['name'].replace(chr(10), ' ')}")
    print(f"{'='*60}")

    print(f"\n  FEELINGS (n={len(group['feelings'])}):")
    if len(group['feelings']) > 0:
        for val in possible_feelings:
            count = (group['feelings'] == val).sum()
            pct = count / len(group['feelings']) * 100
            print(f"    {feelings_labels[val]}: {count} ({pct:.1f}%)")

    print(f"\n  SHOULD PUNISH (n={len(group['should_punish'])}):")
    if len(group['should_punish']) > 0:
        for val in possible_punish:
            count = (group['should_punish'] == val).sum()
            pct = count / len(group['should_punish']) * 100
            print(f"    {punish_labels[val]}: {count} ({pct:.1f}%)")

    print(f"\n  PUNISHMENT TYPE (n={len(group['punishment_type'])}):")
    if len(group['punishment_type']) > 0:
        for val in possible_punishment:
            count = (group['punishment_type'] == val).sum()
            pct = count / len(group['punishment_type']) * 100
            print(f"    {punishment_type_labels[val].replace(chr(10), ' ')}: {count} ({pct:.1f}%)")

print("\n" + "="*80)
print("ANALYSIS COMPLETE")
print("="*80)
