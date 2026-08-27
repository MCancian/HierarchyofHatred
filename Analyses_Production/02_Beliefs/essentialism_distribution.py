#!/usr/bin/env python3
"""
Generate Figure 5: Distribution of Essentialism Index across combatants.

Extracted from Utilities/generate_figures.py as part of workspace reorganization.
"""

import sqlite3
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
BASE_DIR = os.path.join(os.path.dirname(os.path.abspath(__file__)), '../../')
sys.path.append(os.path.join(BASE_DIR, 'Utilities'))

from survey_analysis import prepare_data


def create_essentialism_distribution():
    """Generate Figure 5: Distribution of Essentialism Index across combatants."""
    print("Creating Figure 5: Essentialism Index distribution...")

    df = prepare_data()

    # Get essentialism index values
    essentialism = df['isis_evil_ideology_index'].dropna()

    fig, ax = plt.subplots(figsize=(8, 5))

    # Create histogram with KDE
    ax.hist(essentialism, bins=20, density=True, alpha=0.7, color='#3498db',
            edgecolor='white', linewidth=0.5, label='Distribution')

    # Add KDE line
    from scipy import stats
    kde_x = np.linspace(0, 1, 100)
    kde = stats.gaussian_kde(essentialism)
    ax.plot(kde_x, kde(kde_x), color='#e74c3c', linewidth=2, label='Density')

    # Add mean and median lines
    mean_val = essentialism.mean()
    median_val = essentialism.median()
    ax.axvline(mean_val, color='#2c3e50', linestyle='--', linewidth=2,
               label=f'Mean = {mean_val:.2f}')
    ax.axvline(median_val, color='#27ae60', linestyle=':', linewidth=2,
               label=f'Median = {median_val:.2f}')

    ax.set_xlabel('Essentialism Index\n(Proportion of "Evil" or "Ideology" Attributions)', fontsize=11)
    ax.set_ylabel('Density', fontsize=11)
    ax.set_title('Distribution of Essentialist Beliefs About Enemy Motivations\n'
                 f'(n={len(essentialism):,}, SD={essentialism.std():.2f})',
                 fontsize=12, fontweight='bold', pad=15)
    ax.set_xlim(0, 1)
    ax.legend(loc='upper right', frameon=True, fontsize=9)
    ax.spines['top'].set_visible(False)
    ax.spines['right'].set_visible(False)
    ax.grid(axis='y', alpha=0.3, linestyle='--')

    plt.tight_layout()
    plt.savefig(FIGURES_DIR / 'figure5_essentialism_distribution.png', bbox_inches='tight')
    plt.savefig(FIGURES_DIR / 'figure5_essentialism_distribution.pdf', bbox_inches='tight')
    plt.close()

    print(f"  ✓ Saved to {FIGURES_DIR / 'figure5_essentialism_distribution.png'}")
    print(f"  ✓ Saved to {FIGURES_DIR / 'figure5_essentialism_distribution.pdf'}")


if __name__ == '__main__':
    create_essentialism_distribution()
