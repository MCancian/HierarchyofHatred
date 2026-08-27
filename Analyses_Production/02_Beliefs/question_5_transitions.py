#!/usr/bin/env python3
"""
Analysis of Survey Questions 5.1, 5.2, and 5.3
1. Percentage of respondents who listed multiple reasons for question 5.1
2. Percentage who had different responses between 5.2 and 5.3
"""

import sqlite3
import pandas as pd
import matplotlib.pyplot as plt
import numpy as np
import os

# Paths relative to this script (2 levels deep: Analyses_Production/02_Beliefs/)
SCRIPT_DIR = os.path.dirname(os.path.abspath(__file__))
BASE_DIR = os.path.join(SCRIPT_DIR, '../..')

# Connect to the database
conn = sqlite3.connect(os.path.join(BASE_DIR, 'Survey_Data/peshmerga_survey.db'))

# Load the data
query = """
SELECT
    response_id,
    why_arabs_joined_daesh,
    sunni_support_2014,
    sunni_support_now
FROM intergroup_attitudes
"""

df = pd.read_sql_query(query, conn)
conn.close()

print("="*80)
print("SURVEY QUESTIONS 5.1, 5.2, 5.3 ANALYSIS")
print("="*80)
print(f"\nTotal responses: {len(df)}")

# ============================================================================
# ANALYSIS 1: Multiple reasons for Question 5.1
# ============================================================================
print("\n" + "="*80)
print("ANALYSIS 1: Multiple Reasons for Question 5.1")
print("Question: Why do you think most Arabs who joined ISIS did so?")
print("="*80)

# Filter out null/empty responses
df_q51 = df[df['why_arabs_joined_daesh'].notna() & (df['why_arabs_joined_daesh'] != '')]

# Count how many reasons were selected (assuming comma-separated or similar delimiter)
def count_reasons(response):
    if pd.isna(response) or response == '':
        return 0
    # Try different delimiters
    if ',' in str(response):
        return len([r.strip() for r in str(response).split(',') if r.strip()])
    elif ';' in str(response):
        return len([r.strip() for r in str(response).split(';') if r.strip()])
    elif '|' in str(response):
        return len([r.strip() for r in str(response).split('|') if r.strip()])
    else:
        # Single reason
        return 1

df_q51['num_reasons'] = df_q51['why_arabs_joined_daesh'].apply(count_reasons)

# Calculate statistics
total_valid_responses = len(df_q51)
single_reason = len(df_q51[df_q51['num_reasons'] == 1])
multiple_reasons = len(df_q51[df_q51['num_reasons'] > 1])
pct_multiple = (multiple_reasons / total_valid_responses * 100) if total_valid_responses > 0 else 0

print(f"\nValid responses: {total_valid_responses}")
print(f"Single reason selected: {single_reason} ({single_reason/total_valid_responses*100:.1f}%)")
print(f"Multiple reasons selected: {multiple_reasons} ({pct_multiple:.1f}%)")
print(f"\nMean number of reasons: {df_q51['num_reasons'].mean():.2f}")
print(f"Median number of reasons: {df_q51['num_reasons'].median():.0f}")
print(f"Max number of reasons: {df_q51['num_reasons'].max():.0f}")

# Distribution of number of reasons
print("\nDistribution of number of reasons:")
reason_counts = df_q51['num_reasons'].value_counts().sort_index()
for num, count in reason_counts.items():
    print(f"  {num} reason(s): {count} ({count/total_valid_responses*100:.1f}%)")

# ============================================================================
# ANALYSIS 2: Difference between Questions 5.2 and 5.3
# ============================================================================
print("\n" + "="*80)
print("ANALYSIS 2: Differences between Questions 5.2 and 5.3")
print("5.2: Sunni support in 2014")
print("5.3: Sunni support now")
print("="*80)

# Filter out rows where both questions were answered
df_q52_q53 = df[(df['sunni_support_2014'].notna()) & (df['sunni_support_now'].notna())]

total_both_answered = len(df_q52_q53)
df_q52_q53['has_difference'] = df_q52_q53['sunni_support_2014'] != df_q52_q53['sunni_support_now']
df_q52_q53['difference'] = df_q52_q53['sunni_support_now'] - df_q52_q53['sunni_support_2014']

same_response = len(df_q52_q53[~df_q52_q53['has_difference']])
different_response = len(df_q52_q53[df_q52_q53['has_difference']])
pct_different = (different_response / total_both_answered * 100) if total_both_answered > 0 else 0

print(f"\nRespondents who answered both questions: {total_both_answered}")
print(f"Same response for both: {same_response} ({same_response/total_both_answered*100:.1f}%)")
print(f"Different responses: {different_response} ({pct_different:.1f}%)")

# Analyze direction of change
increased = len(df_q52_q53[df_q52_q53['difference'] > 0])
decreased = len(df_q52_q53[df_q52_q53['difference'] < 0])
unchanged = len(df_q52_q53[df_q52_q53['difference'] == 0])

print(f"\nDirection of change:")
print(f"  Increased (now > 2014): {increased} ({increased/total_both_answered*100:.1f}%)")
print(f"  Decreased (now < 2014): {decreased} ({decreased/total_both_answered*100:.1f}%)")
print(f"  Unchanged: {unchanged} ({unchanged/total_both_answered*100:.1f}%)")

print(f"\nMean change: {df_q52_q53['difference'].mean():.3f}")
print(f"Median change: {df_q52_q53['difference'].median():.0f}")

# ============================================================================
# VISUALIZATIONS
# ============================================================================
print("\n" + "="*80)
print("GENERATING VISUALIZATIONS")
print("="*80)

fig, axes = plt.subplots(2, 2, figsize=(14, 10))
fig.suptitle('Survey Questions 5.1, 5.2, and 5.3 Analysis', fontsize=16, fontweight='bold')

# Plot 1: Multiple reasons pie chart
ax1 = axes[0, 0]
sizes = [single_reason, multiple_reasons]
labels = [f'Single Reason\n({single_reason/total_valid_responses*100:.1f}%)',
          f'Multiple Reasons\n({pct_multiple:.1f}%)']
colors = ['#2ecc71', '#3498db']
ax1.pie(sizes, labels=labels, colors=colors, autopct='%d', startangle=90, textprops={'fontsize': 11})
ax1.set_title('Q5.1: Single vs Multiple Reasons\n(Why did Arabs join ISIS?)', fontweight='bold', fontsize=12)

# Plot 2: Distribution of number of reasons
ax2 = axes[0, 1]
reason_counts_sorted = df_q51['num_reasons'].value_counts().sort_index()
bars = ax2.bar(reason_counts_sorted.index, reason_counts_sorted.values, color='#3498db', edgecolor='black', alpha=0.7)
ax2.set_xlabel('Number of Reasons Selected', fontweight='bold')
ax2.set_ylabel('Number of Respondents', fontweight='bold')
ax2.set_title('Q5.1: Distribution of Number of Reasons', fontweight='bold', fontsize=12)
ax2.set_xticks(reason_counts_sorted.index)
# Add value labels on bars
for bar in bars:
    height = bar.get_height()
    ax2.text(bar.get_x() + bar.get_width()/2., height,
             f'{int(height)}\n({height/total_valid_responses*100:.1f}%)',
             ha='center', va='bottom', fontsize=9)
ax2.grid(axis='y', alpha=0.3)

# Plot 3: Q5.2 vs Q5.3 - Same vs Different
ax3 = axes[1, 0]
sizes2 = [same_response, different_response]
labels2 = [f'Same Response\n({same_response/total_both_answered*100:.1f}%)',
           f'Different Response\n({pct_different:.1f}%)']
colors2 = ['#95a5a6', '#e74c3c']
ax3.pie(sizes2, labels=labels2, colors=colors2, autopct='%d', startangle=90, textprops={'fontsize': 11})
ax3.set_title('Q5.2 vs Q5.3: Response Consistency\n(Sunni support: 2014 vs Now)', fontweight='bold', fontsize=12)

# Plot 4: Direction of change
ax4 = axes[1, 1]
change_categories = ['Decreased\n(now < 2014)', 'Unchanged', 'Increased\n(now > 2014)']
change_counts = [decreased, unchanged, increased]
change_pcts = [c/total_both_answered*100 for c in change_counts]
colors3 = ['#e74c3c', '#95a5a6', '#2ecc71']
bars2 = ax4.bar(change_categories, change_counts, color=colors3, edgecolor='black', alpha=0.7)
ax4.set_ylabel('Number of Respondents', fontweight='bold')
ax4.set_title('Q5.2 vs Q5.3: Direction of Change\n(Belief in Sunni support)', fontweight='bold', fontsize=12)
# Add value labels on bars
for i, (bar, pct) in enumerate(zip(bars2, change_pcts)):
    height = bar.get_height()
    ax4.text(bar.get_x() + bar.get_width()/2., height,
             f'{int(height)}\n({pct:.1f}%)',
             ha='center', va='bottom', fontsize=10, fontweight='bold')
ax4.grid(axis='y', alpha=0.3)

# Create output directory
output_dir = os.path.join(BASE_DIR, 'figures/Beliefs')
os.makedirs(output_dir, exist_ok=True)

plt.tight_layout()
output_path_1 = os.path.join(output_dir, 'question_5_analysis.png')
plt.savefig(output_path_1, dpi=300, bbox_inches='tight')
print(f"\n✓ Saved visualization: {output_path_1}")

# ============================================================================
# ADDITIONAL DETAILED VISUALIZATIONS
# ============================================================================

# Create a second figure with more detailed breakdowns
fig2, axes2 = plt.subplots(1, 2, figsize=(14, 6))
fig2.suptitle('Perceived Sunni Arab Support for ISIS: 2014 vs. Now', fontsize=16, fontweight='bold')

# Plot 5: Heatmap-style comparison of Q5.2 vs Q5.3 responses
ax5 = axes2[0]
# Create a crosstab
if total_both_answered > 0:
    crosstab = pd.crosstab(df_q52_q53['sunni_support_2014'], df_q52_q53['sunni_support_now'])

    # Reverse column order so >75% is on the right
    crosstab = crosstab[sorted(crosstab.columns, reverse=True)]

    # Create heatmap
    im = ax5.imshow(crosstab.values, cmap='YlOrRd', aspect='auto')

    # Response labels mapping
    response_labels = {1: '>75%', 2: '50-75%', 3: '25-50%', 4: '<25%'}

    # Set ticks
    ax5.set_xticks(range(len(crosstab.columns)))
    ax5.set_yticks(range(len(crosstab.index)))
    ax5.set_xticklabels([response_labels.get(c, c) for c in crosstab.columns])
    ax5.set_yticklabels([response_labels.get(r, r) for r in crosstab.index])

    # Add text annotations
    for i in range(len(crosstab.index)):
        for j in range(len(crosstab.columns)):
            text = ax5.text(j, i, crosstab.values[i, j],
                          ha="center", va="center", color="black", fontweight='bold')

    # Highlight the No_Malleability cell (row=1 i.e. ">75%" 2014, column=1 i.e. ">75%" now)
    # After column reversal, column value 1 is at the rightmost position
    no_malleability_row = list(crosstab.index).index(1)  # Row for sunni_support_2014 == 1
    no_malleability_col = list(crosstab.columns).index(1)  # Column for sunni_support_now == 1
    from matplotlib.patches import Rectangle
    rect = Rectangle((no_malleability_col - 0.5, no_malleability_row - 0.5), 1, 1,
                      fill=False, edgecolor='blue', linewidth=3, linestyle='-')
    ax5.add_patch(rect)
    # Add label for the highlighted cell
    ax5.annotate('High Outgroup Fixedness', xy=(no_malleability_col, no_malleability_row),
                 xytext=(no_malleability_col - 1.5, no_malleability_row + 1.5),
                 fontsize=9, fontweight='bold', color='blue',
                 arrowprops=dict(arrowstyle='->', color='blue', lw=1.5))

    ax5.set_xlabel('Perceived Support Now\n(% of Sunni Arabs supporting ISIS)', fontweight='bold', fontsize=11)
    ax5.set_ylabel('Perceived Support in 2014\n(% of Sunni Arabs supporting ISIS)', fontweight='bold', fontsize=11)
    ax5.set_title('Response Transition Matrix\n(2014 → Now)', fontweight='bold', fontsize=12)

    # Add colorbar
    cbar = plt.colorbar(im, ax=ax5)
    cbar.set_label('Number of Respondents', rotation=270, labelpad=20, fontweight='bold')

# Plot 6: Change magnitude distribution
ax6 = axes2[1]
change_dist = df_q52_q53['difference'].value_counts().sort_index()
# Note: Higher response code = lower % support (1=">75%", 4="<25%")
# So positive difference means perceive LESS support now, negative means perceive MORE support now
# Magnitude labels: each step is roughly 25 percentage points
magnitude_labels = {
    -3: '>+50%', -2: '+25-50%', -1: 'Up to\n+25%',
    0: 'No\nchange',
    1: 'Up to\n−25%', 2: '−25-50%', 3: '>−50%'
}
colors_change = ['#e74c3c' if x < 0 else '#95a5a6' if x == 0 else '#2ecc71' for x in change_dist.index]
bars3 = ax6.bar(change_dist.index, change_dist.values, color=colors_change, edgecolor='black', alpha=0.7)
ax6.set_xlabel('Change in Perceived Support (Now − 2014)', fontweight='bold', fontsize=11)
ax6.set_ylabel('Number of Respondents', fontweight='bold')
ax6.set_title('Distribution of Belief Changes\nAbout Sunni Arab Support for ISIS', fontweight='bold', fontsize=12)
ax6.axvline(x=0, color='black', linestyle='--', linewidth=2, alpha=0.5)
# Set x-axis tick labels to magnitude
ax6.set_xticks(list(change_dist.index))
ax6.set_xticklabels([magnitude_labels.get(x, str(x)) for x in change_dist.index])
# Add value labels
for bar in bars3:
    height = bar.get_height()
    ax6.text(bar.get_x() + bar.get_width()/2., height,
             f'{int(height)}',
             ha='center', va='bottom', fontsize=9)
ax6.grid(axis='y', alpha=0.3)

plt.tight_layout()
output_path_2 = os.path.join(output_dir, 'question_5_detailed_analysis.png')
plt.savefig(output_path_2, dpi=300, bbox_inches='tight')
print(f"✓ Saved visualization: {output_path_2}")

# Calculate No_Malleability statistics
no_malleability = len(df_q52_q53[(df_q52_q53['sunni_support_2014'] == 1) & (df_q52_q53['sunni_support_now'] == 1)])
pct_no_malleability = no_malleability / total_both_answered * 100

print("\n" + "="*80)
print("ANALYSIS COMPLETE")
print("="*80)
print("\nKey Findings:")
print(f"1. {pct_multiple:.1f}% of respondents listed multiple reasons for why Arabs joined ISIS")
print(f"2. {pct_different:.1f}% of respondents had different beliefs about Sunni support between 2014 and now")
if decreased > increased:
    print(f"3. Belief in Sunni support DECREASED for {decreased} respondents ({decreased/total_both_answered*100:.1f}%)")
elif increased > decreased:
    print(f"3. Belief in Sunni support INCREASED for {increased} respondents ({increased/total_both_answered*100:.1f}%)")
else:
    print(f"3. Equal numbers showed increase and decrease in belief about Sunni support")
print(f"\n4. NO_MALLEABILITY: {no_malleability} respondents ({pct_no_malleability:.1f}%) believe >75% of Sunni Arabs")
print(f"   supported ISIS in 2014 AND still support ISIS now (no belief updating + extreme perception)")

print("\n" + "="*80)
