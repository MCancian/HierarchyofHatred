#!/usr/bin/env python3
"""
Generate Supplementary Figure: Distribution of victimization (state benefits indicator).

Part of psychological factors visualization suite.
"""

import pandas as pd
import numpy as np
import matplotlib
matplotlib.use('Agg')  # Non-interactive backend
import matplotlib.pyplot as plt
from pathlib import Path
import sys
import os

# Set publication-quality defaults
plt.rcParams['figure.dpi'] = 300
plt.rcParams['savefig.dpi'] = 300
plt.rcParams['font.family'] = 'sans-serif'
plt.rcParams['font.sans-serif'] = ['Arial', 'DejaVu Sans']
plt.rcParams['font.size'] = 10
plt.rcParams['axes.linewidth'] = 0.8
plt.rcParams['grid.linewidth'] = 0.5

# Paths relative to this script (2 levels deep: Analyses_Production/02_Beliefs/)
SCRIPT_DIR = os.path.dirname(os.path.abspath(__file__))
BASE_DIR = os.path.join(SCRIPT_DIR, '../..')
FIGURES_DIR = Path(os.path.join(BASE_DIR, 'figures/Beliefs'))
FIGURES_DIR.mkdir(parents=True, exist_ok=True)

# Add Utilities to path for survey_analysis import
sys.path.append(os.path.join(BASE_DIR, 'Utilities'))
from survey_analysis import prepare_data


def create_victimization_distribution():
    """Generate supplementary figure: Distribution of victimization indicator."""
    print("Creating supplementary figure: Victimization distribution...")

    df = prepare_data()

    # Get victimization data (benefits-based measure)
    # Combine martyr benefits and political prisoner benefits
    victimization = ((df['has_martyr_benefits'] == 1) | (df['has_polprisoner_benefits'] == 1)).astype(int)
    victimization = victimization.dropna()

    # Calculate counts and percentages
    value_counts = victimization.value_counts().sort_index()
    total = len(victimization)

    fig, ax = plt.subplots(figsize=(8, 5))

    # Create bar chart
    categories = ['No State Benefits', 'State Benefits\n(Martyrs/Political Prisoners)']
    counts = [value_counts.get(0, 0), value_counts.get(1, 0)]
    percentages = [count/total*100 for count in counts]

    colors = ['#95a5a6', '#e74c3c']  # Gray for No, Red for Yes
    bars = ax.bar(categories, counts, color=colors, edgecolor='white', linewidth=2, alpha=0.8)

    # Add count and percentage labels on bars
    for bar, count, pct in zip(bars, counts, percentages):
        height = bar.get_height()
        ax.text(bar.get_x() + bar.get_width()/2., height + total*0.02,
                f'{count:,}\n({pct:.1f}%)',
                ha='center', va='bottom', fontsize=11, fontweight='bold')

    ax.set_ylabel('Number of Respondents', fontsize=11)
    ax.set_title('Distribution of Victimization (State Benefits Indicator)\n'
                 f'(n={total:,})',
                 fontsize=12, fontweight='bold', pad=15)
    ax.set_ylim(0, max(counts) * 1.15)
    ax.spines['top'].set_visible(False)
    ax.spines['right'].set_visible(False)
    ax.grid(axis='y', alpha=0.3, linestyle='--')

    plt.tight_layout()
    plt.savefig(FIGURES_DIR / 'victimization_distribution.png', bbox_inches='tight')
    plt.savefig(FIGURES_DIR / 'victimization_distribution.pdf', bbox_inches='tight')
    plt.close()

    print(f"  ✓ Saved to {FIGURES_DIR / 'victimization_distribution.png'}")
    print(f"  ✓ Saved to {FIGURES_DIR / 'victimization_distribution.pdf'}")
    print(f"  ✓ Distribution: {percentages[0]:.1f}% No, {percentages[1]:.1f}% Yes")


if __name__ == '__main__':
    create_victimization_distribution()
