#!/usr/bin/env python3
"""
Generate Supplementary Figure S4: Sample composition across Peshmerga units.

Extracted from Utilities/generate_figures.py as part of workspace reorganization.
"""

import sqlite3
import pandas as pd
import numpy as np
import matplotlib
matplotlib.use('Agg')  # Non-interactive backend
import matplotlib.pyplot as plt
import seaborn as sns
from pathlib import Path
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

# The same figure is published as Extended Data Fig. 1
# (figures/figure2_sample_composition.*), so it is written to both paths.
MAIN_FIGURES_DIR = Path(os.path.join(BASE_DIR, 'figures'))
MAIN_FIGURES_DIR.mkdir(parents=True, exist_ok=True)


def load_data():
    """Load basic survey data with unit information."""
    conn = sqlite3.connect(DB_PATH)

    query = """
    SELECT
        sm.response_id,
        ur.current_unit
    FROM survey_metadata sm
    LEFT JOIN unit_recruitment ur ON sm.response_id = ur.response_id
    """

    df = pd.read_sql_query(query, conn)
    conn.close()

    return df


def create_unit_distribution():
    """Generate supplementary figure: Unit distribution."""
    print("Creating supplementary figure: Unit distribution...")

    df = load_data()

    # Count by unit
    unit_counts = df['current_unit'].value_counts().sort_values(ascending=True)

    # Map unit codes to readable names
    unit_names = {
        1: 'Unit 70 (KDP)',
        2: 'Unit 80 (PUK)',
        3: 'Integrated Brigades',
        4: 'Zeravani (KDP)',
        5: 'Unaffiliated',
        6: 'Counter-terrorism force',
        8: 'Bargry Firakawtin (PUK)',
        11: 'Volunteer'
    }

    # Prepare data
    plot_data = pd.DataFrame({
        'unit': [unit_names.get(k, str(k)) for k in unit_counts.index],
        'count': unit_counts.values,
        'percent': (unit_counts.values / unit_counts.sum() * 100)
    })

    fig, ax = plt.subplots(figsize=(8, 5))

    # Create horizontal bar chart
    bars = ax.barh(plot_data['unit'], plot_data['count'],
                   color=sns.color_palette("Set2", len(plot_data)))

    # Add count labels
    for i, (count, pct) in enumerate(zip(plot_data['count'], plot_data['percent'])):
        ax.text(count + 20, i, f'{count:,} ({pct:.1f}%)',
                va='center', fontsize=9)

    ax.set_xlabel('Number of Respondents', fontsize=11)
    ax.set_ylabel('Peshmerga Unit', fontsize=11)
    ax.set_title('Sample Composition Across Peshmerga Units\n(n=2,301)',
                 fontsize=12, fontweight='bold', pad=15)
    ax.spines['top'].set_visible(False)
    ax.spines['right'].set_visible(False)
    ax.grid(axis='x', alpha=0.3, linestyle='--')

    plt.tight_layout()
    plt.savefig(FIGURES_DIR / 'supplementary_unit_distribution.png', bbox_inches='tight')
    plt.savefig(FIGURES_DIR / 'supplementary_unit_distribution.pdf', bbox_inches='tight')
    plt.savefig(MAIN_FIGURES_DIR / 'figure2_sample_composition.png', bbox_inches='tight')
    plt.savefig(MAIN_FIGURES_DIR / 'figure2_sample_composition.pdf', bbox_inches='tight')
    plt.close()

    print(f"  ✓ Saved to {FIGURES_DIR / 'supplementary_unit_distribution.png'}")
    print(f"  ✓ Saved to {FIGURES_DIR / 'supplementary_unit_distribution.pdf'}")
    print(f"  ✓ Saved to {MAIN_FIGURES_DIR / 'figure2_sample_composition.png'}")
    print(f"  ✓ Saved to {MAIN_FIGURES_DIR / 'figure2_sample_composition.pdf'}")


if __name__ == '__main__':
    create_unit_distribution()
