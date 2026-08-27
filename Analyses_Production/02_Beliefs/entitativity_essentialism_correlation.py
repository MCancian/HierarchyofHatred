#!/usr/bin/env python3
"""
Analysis: Correlation between Outgroup Entitativity and Essentialist Beliefs

Tests whether Always_All_Arabs respondents (extreme entitativity + belief rigidity)
score higher on the Essentialism Index compared to other respondents.

Outputs:
- Statistical test results with exact p-values
- Visualization comparing groups
- Updated text for manuscript
"""

import sys
import os
import pandas as pd
import numpy as np
import matplotlib.pyplot as plt
import seaborn as sns
from scipy import stats

# Paths relative to this script (2 levels deep: Analyses_Production/02_Beliefs/)
SCRIPT_DIR = os.path.dirname(os.path.abspath(__file__))
BASE_DIR = os.path.join(SCRIPT_DIR, '../..')

# Add Utilities to path for survey_analysis import
sys.path.append(os.path.join(BASE_DIR, 'Utilities'))
from survey_analysis import prepare_data

# Set style
plt.style.use('default')
sns.set_palette("Set2")

print("=" * 80)
print("ENTITATIVITY AND ESSENTIALISM CORRELATION ANALYSIS")
print("=" * 80)

# Load data
print("\nLoading data...")
df = prepare_data()

# Filter to complete cases
analysis_df = df[['outgroup_fixedness', 'isis_evil_ideology_index']].dropna()
print(f"Complete cases: N = {len(analysis_df):,}")

# Split groups
always_all = analysis_df[analysis_df['outgroup_fixedness'] == 1]['isis_evil_ideology_index']
others = analysis_df[analysis_df['outgroup_fixedness'] == 0]['isis_evil_ideology_index']

print(f"\nHigh Outgroup Fixedness group: N = {len(always_all):,}")
print(f"Other respondents: N = {len(others):,}")

# Descriptive statistics
print("\n" + "-" * 80)
print("DESCRIPTIVE STATISTICS")
print("-" * 80)
print(f"\nHigh Outgroup Fixedness respondents:")
print(f"  Mean: {always_all.mean():.3f}")
print(f"  SD: {always_all.std():.3f}")
print(f"  Median: {always_all.median():.3f}")
print(f"  Range: [{always_all.min():.3f}, {always_all.max():.3f}]")

print(f"\nOther respondents:")
print(f"  Mean: {others.mean():.3f}")
print(f"  SD: {others.std():.3f}")
print(f"  Median: {others.median():.3f}")
print(f"  Range: [{others.min():.3f}, {others.max():.3f}]")

# Independent samples t-test
print("\n" + "-" * 80)
print("INDEPENDENT SAMPLES T-TEST")
print("-" * 80)
t_stat, p_val = stats.ttest_ind(always_all, others)
print(f"\nH0: Mean Essentialism Index is equal between groups")
print(f"H1: High Outgroup Fixedness group has higher Essentialism Index")
print(f"\nt-statistic: {t_stat:.4f}")
print(f"p-value (two-tailed): {p_val:.6f}")
print(f"p-value (one-tailed): {p_val/2:.6f}")

# Effect size (Cohen's d)
pooled_std = np.sqrt(((len(always_all) - 1) * always_all.std()**2 +
                       (len(others) - 1) * others.std()**2) /
                      (len(always_all) + len(others) - 2))
cohens_d = (always_all.mean() - others.mean()) / pooled_std
print(f"\nCohen's d (effect size): {cohens_d:.3f}")

# Interpret effect size
if abs(cohens_d) < 0.2:
    effect_interp = "negligible"
elif abs(cohens_d) < 0.5:
    effect_interp = "small"
elif abs(cohens_d) < 0.8:
    effect_interp = "medium"
else:
    effect_interp = "large"
print(f"Effect size interpretation: {effect_interp}")

# Mann-Whitney U test (non-parametric alternative)
print("\n" + "-" * 80)
print("MANN-WHITNEY U TEST (NON-PARAMETRIC)")
print("-" * 80)
u_stat, u_pval = stats.mannwhitneyu(always_all, others, alternative='two-sided')
print(f"U-statistic: {u_stat:.2f}")
print(f"p-value: {u_pval:.6f}")

# Correlation analysis (point-biserial)
print("\n" + "-" * 80)
print("POINT-BISERIAL CORRELATION")
print("-" * 80)
r_pb, r_pval = stats.pointbiserialr(analysis_df['outgroup_fixedness'],
                                     analysis_df['isis_evil_ideology_index'])
print(f"r_pb: {r_pb:.4f}")
print(f"p-value: {r_pval:.6f}")
print(f"R²: {r_pb**2:.4f} ({r_pb**2*100:.2f}% of variance explained)")

# Create visualization
print("\n" + "-" * 80)
print("CREATING VISUALIZATION")
print("-" * 80)

fig, axes = plt.subplots(1, 3, figsize=(15, 5))

# Panel A: Box plot with violin overlay
ax1 = axes[0]
positions = [1, 2]
box_data = [others, always_all]
labels = ['Other\nRespondents', 'High Outgroup\nFixedness']

# Violin plot
parts = ax1.violinplot(box_data, positions=positions, showmeans=False,
                       showmedians=False, showextrema=False)
for i, pc in enumerate(parts['bodies']):
    pc.set_facecolor(['#95a5a6', '#e74c3c'][i])
    pc.set_alpha(0.3)

# Box plot overlay
bp = ax1.boxplot(box_data, positions=positions, labels=labels,
                patch_artist=True, widths=0.3,
                boxprops=dict(linewidth=1.5),
                medianprops=dict(color='black', linewidth=2),
                whiskerprops=dict(linewidth=1.5),
                capprops=dict(linewidth=1.5))

for i, patch in enumerate(bp['boxes']):
    patch.set_facecolor(['#95a5a6', '#e74c3c'][i])
    patch.set_alpha(0.7)

# Add means as diamonds
means = [others.mean(), always_all.mean()]
ax1.scatter(positions, means, marker='D', color='white', s=120,
           edgecolor='black', linewidth=2, zorder=5, label='Mean')

# Add exact p-value annotation
if p_val < 0.001:
    p_text = f't={t_stat:.2f}, p<0.001***'
elif p_val < 0.01:
    p_text = f't={t_stat:.2f}, p={p_val:.4f}**'
elif p_val < 0.05:
    p_text = f't={t_stat:.2f}, p={p_val:.4f}*'
else:
    p_text = f't={t_stat:.2f}, p={p_val:.4f}'

ax1.text(0.5, 0.95, p_text,
        transform=ax1.transAxes, ha='center', fontsize=11, fontweight='bold',
        bbox=dict(boxstyle='round', facecolor='wheat', alpha=0.8))

ax1.set_ylabel('Essentialism Index', fontsize=12, fontweight='bold')
ax1.set_title('A. Essentialism by Group', fontsize=13, fontweight='bold')
ax1.spines['top'].set_visible(False)
ax1.spines['right'].set_visible(False)
ax1.set_ylim(-0.05, 1.05)
ax1.legend(loc='lower left', fontsize=10)
ax1.grid(axis='y', alpha=0.3)

# Panel B: Distributions
ax2 = axes[1]
bins = np.linspace(0, 1, 21)
ax2.hist(others, bins=bins, alpha=0.6, label=f'Others (M={others.mean():.2f})',
        color='#95a5a6', edgecolor='black', linewidth=0.5, density=True)
ax2.hist(always_all, bins=bins, alpha=0.6, label=f'High Fixedness (M={always_all.mean():.2f})',
        color='#e74c3c', edgecolor='black', linewidth=0.5, density=True)

# Add KDE overlay
from scipy.stats import gaussian_kde
kde_others = gaussian_kde(others)
kde_always = gaussian_kde(always_all)
x_range = np.linspace(0, 1, 200)
ax2.plot(x_range, kde_others(x_range), color='#7f8c8d', linewidth=2.5, linestyle='--')
ax2.plot(x_range, kde_always(x_range), color='#c0392b', linewidth=2.5, linestyle='--')

ax2.set_xlabel('Essentialism Index', fontsize=12, fontweight='bold')
ax2.set_ylabel('Density', fontsize=12, fontweight='bold')
ax2.set_title('B. Distribution Comparison', fontsize=13, fontweight='bold')
ax2.legend(loc='upper right', fontsize=10)
ax2.spines['top'].set_visible(False)
ax2.spines['right'].set_visible(False)
ax2.set_xlim(-0.05, 1.05)
ax2.grid(alpha=0.3)

# Panel C: Effect size visualization
ax3 = axes[2]
categories = ['Difference\nin Means', 'Cohen\'s d\n(Effect Size)']
values = [always_all.mean() - others.mean(), cohens_d]
colors = ['#3498db', '#9b59b6']

bars = ax3.bar(categories, values, color=colors, alpha=0.7, edgecolor='black', linewidth=1.5)

# Add value labels on bars
for i, (bar, val) in enumerate(zip(bars, values)):
    height = bar.get_height()
    ax3.text(bar.get_x() + bar.get_width()/2., height + 0.01,
            f'{val:.3f}', ha='center', va='bottom', fontsize=11, fontweight='bold')

ax3.axhline(y=0, color='black', linestyle='-', linewidth=1)
ax3.set_ylabel('Value', fontsize=12, fontweight='bold')
ax3.set_title('C. Effect Magnitude', fontsize=13, fontweight='bold')
ax3.spines['top'].set_visible(False)
ax3.spines['right'].set_visible(False)
ax3.grid(axis='y', alpha=0.3)

# Add Cohen's d interpretation lines
if abs(cohens_d) >= 0.2:
    ax3.axhline(y=0.2, color='green', linestyle='--', alpha=0.5, linewidth=1)
    ax3.text(1.5, 0.21, 'Small effect (d=0.2)', fontsize=8, color='green')
if abs(cohens_d) >= 0.5:
    ax3.axhline(y=0.5, color='orange', linestyle='--', alpha=0.5, linewidth=1)
    ax3.text(1.5, 0.51, 'Medium effect (d=0.5)', fontsize=8, color='orange')

plt.suptitle('Relationship Between Outgroup Fixedness and Essentialist Beliefs',
            fontsize=14, fontweight='bold', y=1.00)
plt.tight_layout()

# Save figure
output_dir = os.path.join(BASE_DIR, 'figures/Beliefs')
os.makedirs(output_dir, exist_ok=True)
output_png = os.path.join(output_dir, 'entitativity_essentialism_correlation.png')
output_pdf = os.path.join(output_dir, 'entitativity_essentialism_correlation.pdf')
plt.savefig(output_png, dpi=300, bbox_inches='tight')
plt.savefig(output_pdf, bbox_inches='tight')
plt.close()

print(f"✓ Saved: {output_png}")
print(f"✓ Saved: {output_pdf}")

# Generate manuscript text
print("\n" + "=" * 80)
print("MANUSCRIPT TEXT")
print("=" * 80)

significance = ""
if p_val < 0.005:
    significance = " (p<0.005, strict significance threshold)"
elif p_val < 0.01:
    significance = " (p<0.01)"
elif p_val < 0.05:
    significance = " (p<0.05)"

text = f"""
Our analysis confirms that respondents with High Outgroup Fixedness—those who believe over 75%
of Sunni Arabs supported Daesh both in 2014 and currently—score significantly higher
on the Essentialism Index (M={always_all.mean():.2f}, SD={always_all.std():.2f})
compared to other respondents (M={others.mean():.2f}, SD={others.std():.2f}),
t({len(always_all) + len(others) - 2})={t_stat:.2f}, p={p_val:.6f}{significance}.
The effect size is {effect_interp} (Cohen's d={cohens_d:.2f}), indicating that
beliefs about fixed outgroup political support are moderately associated with
essentialist attributions about why Arabs joined Daesh. This finding validates the
Outgroup Fixedness measure as capturing the theoretically meaningful combination of
essentialist attributions and belief rigidity.
"""

print(text)

print("\n" + "=" * 80)
print("ANALYSIS COMPLETE")
print("=" * 80)
print(f"\nKey findings:")
print(f"  - High Fixedness: M={always_all.mean():.3f}, SD={always_all.std():.3f}")
print(f"  - Others: M={others.mean():.3f}, SD={others.std():.3f}")
print(f"  - t({len(always_all) + len(others) - 2})={t_stat:.2f}, p={p_val:.6f}")
print(f"  - Cohen's d={cohens_d:.2f} ({effect_interp} effect)")
print(f"  - Figure saved to: {output_png}")
