#!/usr/bin/env python3
"""
Generate Figure S3: Correlation matrix among five psychological factors.

Replaces entitativity_essentialism_correlation.py with comprehensive 5-factor analysis.
"""

import pandas as pd
import numpy as np
import sqlite3
import matplotlib
matplotlib.use('Agg')  # Non-interactive backend
import matplotlib.pyplot as plt
import seaborn as sns
from pathlib import Path
from scipy import stats
import sys
import os

# Set publication-quality defaults
plt.rcParams['figure.dpi'] = 300
plt.rcParams['savefig.dpi'] = 300
plt.rcParams['font.family'] = 'sans-serif'
plt.rcParams['font.sans-serif'] = ['Arial', 'DejaVu Sans']
plt.rcParams['font.size'] = 10
plt.rcParams['axes.linewidth'] = 0.8

# Paths relative to this script (2 levels deep: Analyses_Production/02_Beliefs/)
SCRIPT_DIR = os.path.dirname(os.path.abspath(__file__))
BASE_DIR = os.path.join(SCRIPT_DIR, '../..')
FIGURES_DIR = Path(os.path.join(BASE_DIR, 'figures/Beliefs'))
FIGURES_DIR.mkdir(parents=True, exist_ok=True)
DB_PATH = os.path.join(BASE_DIR, 'Survey_Data/peshmerga_survey.db')

# Add Utilities to path for survey_analysis import
sys.path.append(os.path.join(BASE_DIR, 'Utilities'))
from survey_analysis import prepare_data


def calculate_correlation(x, y):
    """Calculate appropriate correlation coefficient based on variable types."""
    # Remove missing values
    valid = ~(pd.isna(x) | pd.isna(y))
    x_clean = x[valid]
    y_clean = y[valid]

    if len(x_clean) < 2:
        return np.nan, np.nan, 0

    # Use Pearson correlation (works for all combinations)
    r, p = stats.pearsonr(x_clean, y_clean)
    return r, p, len(x_clean)


def create_psychological_factors_correlation():
    """Generate Figure S3: 5x5 correlation matrix for psychological factors."""
    print("Creating Figure S3: Psychological factors correlation matrix...")

    df = prepare_data()

    # Create benefits-based victimization variable
    df['victim_benefits'] = ((df['has_martyr_benefits'] == 1) | (df['has_polprisoner_benefits'] == 1)).astype(int)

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

    # Define the five psychological factors
    factors = {
        'Negative Outgroup Attribution': 'isis_evil_ideology_index',
        'Outgroup Fixedness': 'outgroup_fixedness',
        'Victimization': 'victim_benefits',
        'Early Contact': 'early_contact',
        'Ingroup Identity': 'IngroupIdentification'
    }

    # Create correlation matrix
    n_factors = len(factors)
    corr_matrix = np.zeros((n_factors, n_factors))
    p_matrix = np.zeros((n_factors, n_factors))
    n_matrix = np.zeros((n_factors, n_factors))

    factor_names = list(factors.keys())

    for i, (name1, var1) in enumerate(factors.items()):
        for j, (name2, var2) in enumerate(factors.items()):
            if i == j:
                corr_matrix[i, j] = 1.0
                p_matrix[i, j] = 0.0
                n_matrix[i, j] = len(df[var1].dropna())
            else:
                r, p, n = calculate_correlation(df[var1], df[var2])
                corr_matrix[i, j] = r
                p_matrix[i, j] = p
                n_matrix[i, j] = n

    # Create figure
    fig, ax = plt.subplots(figsize=(10, 8))

    # Create heatmap with correlation values
    im = ax.imshow(corr_matrix, cmap='RdBu_r', vmin=-1, vmax=1, aspect='auto')

    # Set ticks and labels
    ax.set_xticks(np.arange(n_factors))
    ax.set_yticks(np.arange(n_factors))
    ax.set_xticklabels(factor_names, rotation=45, ha='right')
    ax.set_yticklabels(factor_names)

    # Add correlation coefficients and significance stars
    for i in range(n_factors):
        for j in range(n_factors):
            if i == j:
                # Diagonal: show n
                text = f'n={int(n_matrix[i, j]):,}'
                color = 'black'
            elif i > j:
                # Lower triangle: show correlation coefficient
                r = corr_matrix[i, j]
                p = p_matrix[i, j]
                stars = '***' if p < 0.001 else '**' if p < 0.01 else '*' if p < 0.05 else ''
                text = f'{r:.3f}{stars}'
                color = 'white' if abs(r) > 0.5 else 'black'
            else:
                # Upper triangle: show p-value
                p = p_matrix[i, j]
                if p < 0.001:
                    text = 'p<.001'
                elif p < 0.01:
                    text = f'p={p:.3f}'
                elif p < 0.05:
                    text = f'p={p:.3f}'
                else:
                    text = f'p={p:.2f}'
                color = 'black'

            ax.text(j, i, text, ha='center', va='center', color=color, fontsize=9)

    # Add colorbar
    cbar = plt.colorbar(im, ax=ax, fraction=0.046, pad=0.04)
    cbar.set_label('Correlation Coefficient', rotation=270, labelpad=20, fontsize=11)

    ax.set_title('Correlation Matrix: Five Psychological Factors\n'
                 '(Lower triangle: r with significance stars; Upper triangle: p-values)',
                 fontsize=12, fontweight='bold', pad=15)

    # Add note at bottom
    fig.text(0.5, 0.02, '* p<0.05, ** p<0.01, *** p<0.001',
             ha='center', fontsize=9, style='italic')

    plt.tight_layout()
    plt.subplots_adjust(bottom=0.08)

    plt.savefig(FIGURES_DIR / 'psychological_factors_correlation.png', bbox_inches='tight', dpi=300)
    plt.savefig(FIGURES_DIR / 'psychological_factors_correlation.pdf', bbox_inches='tight')
    plt.close()

    print(f"  ✓ Saved to {FIGURES_DIR / 'psychological_factors_correlation.png'}")
    print(f"  ✓ Saved to {FIGURES_DIR / 'psychological_factors_correlation.pdf'}")

    # Print strongest correlations for manuscript text
    print("\nStrongest correlations:")
    for i in range(n_factors):
        for j in range(i+1, n_factors):
            r = corr_matrix[i, j]
            p = p_matrix[i, j]
            if p < 0.05:
                print(f"  {factor_names[i]} × {factor_names[j]}: r={r:.3f}, p={p:.4f}")


if __name__ == '__main__':
    create_psychological_factors_correlation()
