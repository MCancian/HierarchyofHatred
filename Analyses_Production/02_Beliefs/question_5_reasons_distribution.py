#!/usr/bin/env python3
"""
Generate Supplementary Figure S1: Distribution of reasons why Arabs joined ISIS (Q5.1).

Extracted from Utilities/generate_figures.py as part of workspace reorganization.
"""

import sqlite3
import pandas as pd
import numpy as np
import matplotlib
matplotlib.use('Agg')  # Non-interactive backend
import matplotlib.pyplot as plt
from pathlib import Path
from matplotlib.patches import Patch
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
DB_PATH = os.path.join(BASE_DIR, 'Survey_Data/peshmerga_survey.db')
FIGURES_DIR = Path(os.path.join(BASE_DIR, 'figures/Beliefs'))
FIGURES_DIR.mkdir(parents=True, exist_ok=True)


def create_q51_reasons_distribution():
    """Generate supplementary figure: Distribution of Q5.1 Reasons."""
    print("Creating supplementary figure: Q5.1 Reasons distribution...")

    conn = sqlite3.connect(DB_PATH)
    query = "SELECT why_arabs_joined_daesh FROM intergroup_attitudes WHERE why_arabs_joined_daesh IS NOT NULL"
    df = pd.read_sql_query(query, conn)
    conn.close()

    # Parse reasons and count
    reason_codes = {
        '1': 'Political goals',
        '2': 'Evil people',
        '3': 'Lived better',
        '4': 'Money',
        '5': 'Spoils of war',
        '6': 'Group/Tribe',
        '7': 'Scared/Forced',
        '8': 'Defend Sunni identity',
        '9': 'Revenge on Baghdad',
        '10': 'Agreed with ideology',
        '11': 'Outlaws'
    }

    # Categorize as essentialist vs instrumental
    essentialist_codes = {'1', '2', '8', '10'}
    instrumental_codes = {'3', '4', '5', '6', '7', '9', '11'}

    reason_counts = {code: 0 for code in reason_codes.keys()}

    for reasons_str in df['why_arabs_joined_daesh']:
        if pd.isna(reasons_str):
            continue
        reasons = [r.strip() for r in str(reasons_str).split(',') if r.strip()]
        for r in reasons:
            if r in reason_counts:
                reason_counts[r] += 1

    # Prepare plot data
    plot_data = []
    for code, label in reason_codes.items():
        count = reason_counts[code]
        category = 'Essentialist' if code in essentialist_codes else 'Instrumental'
        plot_data.append({
            'reason': label,
            'count': count,
            'category': category
        })

    plot_df = pd.DataFrame(plot_data).sort_values('count', ascending=True)

    fig, ax = plt.subplots(figsize=(10, 6))

    # Color by category
    colors = ['#e74c3c' if cat == 'Essentialist' else '#3498db'
              for cat in plot_df['category']]

    bars = ax.barh(plot_df['reason'], plot_df['count'], color=colors,
                   edgecolor='white', linewidth=0.5)

    # Add count labels
    for bar, count in zip(bars, plot_df['count']):
        pct = count / len(df) * 100
        ax.text(count + 20, bar.get_y() + bar.get_height()/2,
                f'{count:,} ({pct:.1f}%)', va='center', fontsize=9)

    ax.set_xlabel('Number of Respondents Selecting This Reason', fontsize=11)
    ax.set_title('Why Did Arabs Join ISIS? (Q5.1)\n'
                 'Distribution of Attributed Motivations (Multiple Selection Allowed)',
                 fontsize=12, fontweight='bold', pad=15)
    ax.spines['top'].set_visible(False)
    ax.spines['right'].set_visible(False)
    ax.grid(axis='x', alpha=0.3, linestyle='--')

    # Add legend
    legend_elements = [
        Patch(facecolor='#e74c3c', label='Essentialist Attribution'),
        Patch(facecolor='#3498db', label='Instrumental Attribution')
    ]
    ax.legend(handles=legend_elements, loc='lower right', frameon=True, fontsize=9)

    plt.tight_layout()
    plt.savefig(FIGURES_DIR / 'supplementary_q51_reasons.png', bbox_inches='tight')
    plt.savefig(FIGURES_DIR / 'supplementary_q51_reasons.pdf', bbox_inches='tight')
    plt.close()

    print(f"  ✓ Saved to {FIGURES_DIR / 'supplementary_q51_reasons.png'}")
    print(f"  ✓ Saved to {FIGURES_DIR / 'supplementary_q51_reasons.pdf'}")


if __name__ == '__main__':
    create_q51_reasons_distribution()
