#!/usr/bin/env python3
"""
Specification Curve Analysis for the effect of victimization on desire to kill.

This script runs a regression for every possible combination of a set of
control variables to assess the robustness of the coefficient for a
variable of interest.
"""

import sqlite3
import pandas as pd
import statsmodels.api as sm
import os
import sys
import numpy as np
import itertools
import matplotlib.pyplot as plt

# Path setup
SCRIPT_DIR = os.path.dirname(os.path.abspath(__file__))
BASE_DIR = os.path.join(SCRIPT_DIR, '../..')
sys.path.append(os.path.join(BASE_DIR, 'Utilities'))
from utils import save_summary_to_file

# Constants
DB_PATH = os.path.join(BASE_DIR, 'Survey_Data/peshmerga_survey.db')
MASTER_CONTROLS_CSV = os.path.join(BASE_DIR, 'Analyses_Production/03_Regressions/Controls/master_controls.csv')
# Robustness figures live in figures/Robustness/ (where the tracked references are)
FIGURES_DIR = os.path.join(BASE_DIR, 'figures/Robustness')
os.makedirs(FIGURES_DIR, exist_ok=True)

# Variable Definitions
VARIABLE_OF_INTEREST = 'victim_benefits'
OPTIONAL_CONTROLS = [
    'age',
    'education_level',
    'material_disadvantage_index',
    'tribal_identity',
    'party_member_flag',
    'rank_code',
    'service_resid',
    'coalition_trained_flag',
    'early_contact',
    'isis_evil_ideology_index',
    'outgroup_fixedness',
    'IngroupIdentification'
]

def create_ingroup_identification_variable(df):
    """Creates the IngroupIdentification binary variable."""
    conn = sqlite3.connect(DB_PATH)
    query = "SELECT response_id, motivation_in_combat FROM training_combat"
    motivation_df = pd.read_sql_query(query, conn)
    conn.close()

    def has_code_7(value):
        if pd.isna(value): return np.nan
        return 1 if '7' in str(value).split(',') else 0

    motivation_df['IngroupIdentification'] = motivation_df['motivation_in_combat'].apply(has_code_7)
    return df.merge(motivation_df[['response_id', 'IngroupIdentification']], on='response_id', how='left')

def prepare_analysis_data():
    """Loads and prepares data for the analysis."""
    # Utilities is already in sys.path from top of file
    from survey_analysis import prepare_data
    
    print("Loading data...")
    df = prepare_data()

    # Create victim_benefits variable
    df['victim_benefits'] = ((df['has_martyr_benefits'] == 1) | (df['has_polprisoner_benefits'] == 1)).astype('int64')

    # Create IngroupIdentification variable
    df = create_ingroup_identification_variable(df)
    
    # Create the dependent variable for the desire to kill regression
    df['like_to_kill'] = (df['feeling_killing_daesh'] == 1).astype('int64')

    print(f"Total observations: {len(df)}")
    return df

def run_single_regression(df, controls):
    """
    Runs a single logit regression for the 'desire to kill' outcome.
    """
    X_vars = [VARIABLE_OF_INTEREST] + controls
    model_df = df.dropna(subset=X_vars + ['like_to_kill', 'team'])

    if len(model_df) < 100: # Skip if too few observations
        return None

    X = model_df[X_vars]
    X = sm.add_constant(X, has_constant='add')
    y = model_df['like_to_kill']
    
    clusters = model_df['team']

    try:
        logit_mod = sm.Logit(y, X)
        logit_res_clus = logit_mod.fit(disp=False, cov_type='cluster', cov_kwds={'groups': clusters})
        
        return {
            'coef': logit_res_clus.params[VARIABLE_OF_INTEREST],
            'pvalue': logit_res_clus.pvalues[VARIABLE_OF_INTEREST],
            'n_controls': len(controls),
            'controls': controls
        }
    except Exception:
        return None

def main():
    """
    Main function to run the specification curve analysis.
    """
    df = prepare_analysis_data()
    
    all_results = []
    
    # Generate all combinations of optional controls
    for i in range(len(OPTIONAL_CONTROLS) + 1):
        for combo in itertools.combinations(OPTIONAL_CONTROLS, i):
            controls = list(combo)
            print(f"Running regression with {len(controls)} controls...")
            result = run_single_regression(df.copy(), controls)
            if result:
                all_results.append(result)

    # Convert results to a DataFrame for plotting
    results_df = pd.DataFrame(all_results)
    results_df = results_df.sort_values(by='coef').reset_index(drop=True)

    # Generate the plot
    plt.style.use('seaborn-v0_8-whitegrid')
    fig, ax = plt.subplots(figsize=(12, 7))

    # Plot coefficients
    ax.plot(results_df.index, results_df['coef'], color='black', marker='', linestyle='-')

    # Add markers for significance
    significant = results_df[results_df['pvalue'] < 0.05]
    insignificant = results_df[results_df['pvalue'] >= 0.05]
    
    ax.scatter(significant.index, significant['coef'], color='blue', s=20, zorder=5, label='Significant (p < 0.05)')
    ax.scatter(insignificant.index, insignificant['coef'], color='red', s=20, zorder=5, label='Insignificant (p >= 0.05)')

    # Formatting
    ax.axhline(0, color='grey', linestyle='--', linewidth=0.8)
    ax.set_title(f'Specification Curve for "{VARIABLE_OF_INTEREST}" on "Desire to Kill"', fontsize=16)
    ax.set_xlabel('Model Specification (Sorted by Coefficient)', fontsize=12)
    ax.set_ylabel(f'Coefficient of {VARIABLE_OF_INTEREST}', fontsize=12)
    ax.legend()
    
    num_specs = len(results_df)
    num_significant = len(significant)
    percent_significant = (num_significant / num_specs) * 100 if num_specs > 0 else 0
    
    fig.text(0.5, 0.01, f'{num_significant} of {num_specs} specifications ({percent_significant:.1f}%) are statistically significant.', ha='center', fontsize=10)

    plt.tight_layout(rect=[0, 0.03, 1, 1])

    # Save the figure
    output_path = os.path.join(FIGURES_DIR, 'specification_curve_victimization.png')
    plt.savefig(output_path, dpi=300)
    print(f"\nSpecification curve plot saved to: {output_path}")


if __name__ == '__main__':
    main()
