#!/usr/bin/env python3
"""
Generate Supplementary Figure: Distribution of Ingroup Identification.

Ingroup Identification is measured by whether respondents cited "fighting for Kurdistan"
(idealistic/nationalist reasons) as their most important motivation in combat (Q3.11).

Part of psychological factors visualization suite.
"""

import pandas as pd
import numpy as np
import sqlite3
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
DB_PATH = os.path.join(BASE_DIR, 'Survey_Data/peshmerga_survey.db')

# Add Utilities to path for survey_analysis import
sys.path.append(os.path.join(BASE_DIR, 'Utilities'))
from survey_analysis import prepare_data


def create_ingroup_identity_distribution():
    """Generate supplementary figure: Distribution of Ingroup Identification."""
    print("Creating supplementary figure: Ingroup Identification distribution...")

    df = prepare_data()

    # Load motivation_in_combat from database
    conn = sqlite3.connect(DB_PATH)
    query = """
    SELECT response_id, motivation_in_combat
    FROM training_combat
    """
    motivation_df = pd.read_sql_query(query, conn)
    conn.close()

    # Create IngroupIdentification variable
    # IngroupIdentification = 1 if '7' is present in motivation_in_combat
    # motivation_in_combat code 7 = "Idealistic reasons (fighting for Kurdistan)"
    def has_code_7(value):
        if pd.isna(value) or value is None:
            return 0
        return 1 if '7' in str(value) else 0

    motivation_df['IngroupIdentification'] = motivation_df['motivation_in_combat'].apply(has_code_7)

    # Merge with main dataframe
    df = df.merge(motivation_df[['response_id', 'IngroupIdentification']], on='response_id', how='left')

    # Get ingroup identification data
    ingroup_id = df['IngroupIdentification'].dropna()

    # Calculate counts and percentages
    value_counts = ingroup_id.value_counts().sort_index()
    total = len(ingroup_id)

    fig, ax = plt.subplots(figsize=(8, 5))

    # Create bar chart
    categories = ['Other Motivations', 'Fighting for Kurdistan']
    counts = [value_counts.get(0, 0), value_counts.get(1, 0)]
    percentages = [count/total*100 for count in counts]

    colors = ['#95a5a6', '#2ecc71']  # Gray for Other, Green for Kurdistan
    bars = ax.bar(categories, counts, color=colors, edgecolor='white', linewidth=2, alpha=0.8)

    # Add count and percentage labels on bars
    for bar, count, pct in zip(bars, counts, percentages):
        height = bar.get_height()
        ax.text(bar.get_x() + bar.get_width()/2., height + total*0.02,
                f'{count:,}\n({pct:.1f}%)',
                ha='center', va='bottom', fontsize=11, fontweight='bold')

    ax.set_ylabel('Number of Respondents', fontsize=11)
    ax.set_title('Distribution of Ingroup Identification\n'
                 '(Most Important Motivation in Combat)\n'
                 f'(n={total:,})',
                 fontsize=12, fontweight='bold', pad=15)
    ax.set_ylim(0, max(counts) * 1.15)
    ax.spines['top'].set_visible(False)
    ax.spines['right'].set_visible(False)
    ax.grid(axis='y', alpha=0.3, linestyle='--')

    plt.tight_layout()
    plt.savefig(FIGURES_DIR / 'ingroup_identity_distribution.png', bbox_inches='tight')
    plt.savefig(FIGURES_DIR / 'ingroup_identity_distribution.pdf', bbox_inches='tight')
    plt.close()

    print(f"  ✓ Saved to {FIGURES_DIR / 'ingroup_identity_distribution.png'}")
    print(f"  ✓ Saved to {FIGURES_DIR / 'ingroup_identity_distribution.pdf'}")
    print(f"  ✓ Distribution: {percentages[0]:.1f}% Other motivations, {percentages[1]:.1f}% Fighting for Kurdistan")


if __name__ == '__main__':
    create_ingroup_identity_distribution()
