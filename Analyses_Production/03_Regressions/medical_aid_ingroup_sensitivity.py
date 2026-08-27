#!/usr/bin/env python3
"""
Sensitivity Analysis: Medical Aid Regression with IngroupIdentification

This script adds "IngroupIdentification" as a binary independent variable to the
ordered logit regression on propensity to provide medical aid.

IngroupIdentification is defined as having '7' (Idealistic reasons - "fighting for Kurdistan")
present in motivation_in_combat (multiple responses possible).
"""

import sqlite3
import pandas as pd
import statsmodels.api as sm
from statsmodels.miscmodels.ordinal_model import OrderedModel
import os
import sys
import numpy as np
import matplotlib.pyplot as plt
import matplotlib.patches as mpatches

# Path setup
SCRIPT_DIR = os.path.dirname(os.path.abspath(__file__))
BASE_DIR = os.path.abspath(os.path.join(SCRIPT_DIR, '../..'))

# Add paths
sys.path.append(os.path.join(BASE_DIR, 'Utilities'))

from utils import save_summary_to_file
from survey_analysis import prepare_data

# Use absolute paths
DB_PATH = os.path.join(BASE_DIR, 'Survey_Data/peshmerga_survey.db')
FIGURES_DIR = os.path.join(BASE_DIR, 'figures')
TABLES_DIR = os.path.join(BASE_DIR, 'tables')

# Standard control specification (from run_all_regressions.py)
BASELINE_CONTROLS = [
    'age',
    'education_level',
    'material_disadvantage_index',
    'tribal_identity',
    'party_member_flag',
    'rank_code',
    'service_resid',
    'coalition_trained_flag',
    'victim_benefits',
    'early_contact',
    'isis_evil_ideology_index',
    'always_all_arabs'
]


def create_ingroup_identification_variable(df):
    """
    Create IngroupIdentification binary variable.

    IngroupIdentification = 1 if '7' is present in motivation_in_combat
    IngroupIdentification = 0 otherwise

    motivation_in_combat code 7 = "Idealistic reasons (fighting for Kurdistan)"
    """
    print("Creating IngroupIdentification variable...")

    # Load motivation_in_combat from database
    conn = sqlite3.connect(DB_PATH)
    query = """
    SELECT response_id, motivation_in_combat
    FROM training_combat
    """
    motivation_df = pd.read_sql_query(query, conn)
    conn.close()

    # Create binary variable: 1 if '7' is in motivation_in_combat
    def has_code_7(value):
        if pd.isna(value) or value is None:
            return np.nan
        # Convert to string and check if '7' is present
        value_str = str(value)
        # Split by comma and check if '7' is in the list
        codes = [code.strip() for code in value_str.split(',')]
        return 1 if '7' in codes else 0

    motivation_df['IngroupIdentification'] = motivation_df['motivation_in_combat'].apply(has_code_7)

    # Merge with main dataframe
    df = df.merge(motivation_df[['response_id', 'IngroupIdentification']],
                  on='response_id', how='left')

    print(f"IngroupIdentification summary:")
    print(df['IngroupIdentification'].value_counts(dropna=False))
    print(f"  0 (No idealistic motivation): {(df['IngroupIdentification']==0).sum()}")
    print(f"  1 (Has idealistic motivation): {(df['IngroupIdentification']==1).sum()}")
    print(f"  Missing: {df['IngroupIdentification'].isna().sum()}")

    return df


def prepare_unified_data():
    """Load data and add victim_benefits + IngroupIdentification variables."""
    print("Loading data with prepare_data()...")
    df = prepare_data()

    # Create victim_benefits as in run_all_regressions.py
    print("Creating victim_benefits variable...")
    df['victim_benefits'] = ((df['has_martyr_benefits'] == 1) |
                             (df['has_polprisoner_benefits'] == 1)).astype('int64')

    # `always_all_arabs` was renamed `outgroup_fixedness` in
    # Utilities/survey_analysis.py. The construction is unchanged (respondents
    # answering "Over 75%" for both Q5.2 and Q5.3). The historical name is kept
    # here so this table matches the committed reference row-for-row.
    df['always_all_arabs'] = df['outgroup_fixedness']

    # Create IngroupIdentification variable
    df = create_ingroup_identification_variable(df)

    print(f"Total observations: {len(df)}")

    return df


def run_medical_aid_sensitivity_regression(df: pd.DataFrame):
    """
    Sensitivity Analysis: Medical Aid Regression with IngroupIdentification

    Model: Ordered logit
    DV: medical_aid (1-4 scale, higher = less willing to help)
    Controls: BASELINE_CONTROLS + IngroupIdentification + scenario dummies
    Clustering: Team-level
    """
    print("\n" + "="*80)
    print("SENSITIVITY ANALYSIS: MEDICAL AID WITH INGROUP IDENTIFICATION")
    print("="*80)

    # Prepare scenarios - need to stack all 5 conditions
    scenarios = {
        'Other Peshmerga': 'help_other_peshmerga',
        'Displaced Sunni': 'help_displaced_sunni',
        'Sunni Collaborator': 'help_sunni_collaborator',
        'Local ISIS Fighter': 'help_local_daesh',
        'Foreign ISIS Fighter': 'help_foreign_daesh'
    }

    # Create long format data
    dfs = []
    for scenario_name, var_name in scenarios.items():
        df_subset = df[df[var_name].notna()].copy()
        df_subset['medical_aid'] = df_subset[var_name]
        df_subset['scenario'] = scenario_name
        dfs.append(df_subset)

    df_long = pd.concat(dfs, ignore_index=True)

    # Add IngroupIdentification to control variables
    X_vars = BASELINE_CONTROLS + ['IngroupIdentification', 'scenario']
    model_df = df_long.dropna(subset=X_vars + ['medical_aid', 'team'])

    X = model_df[X_vars].copy()

    # Convert scenario to categorical and get dummies
    # Using 'Other Peshmerga' as reference category (baseline in-group)
    X['scenario'] = pd.Categorical(X['scenario'], categories=[
        'Other Peshmerga', 'Displaced Sunni', 'Sunni Collaborator',
        'Local ISIS Fighter', 'Foreign ISIS Fighter'
    ], ordered=False)

    scenario_dummies = pd.get_dummies(X['scenario'], drop_first=True, dtype=int)
    X = X.drop(columns=['scenario'])
    X = pd.concat([X, scenario_dummies], axis=1)

    # Use original medical_aid scale: higher = less willing to help (more hateful)
    # Original: 1=Very Likely, 2=Somewhat Likely, 3=Not Likely, 4=Not at All Likely
    y = model_df['medical_aid']

    # Unclustered ordered logit
    print(f"\nN = {len(model_df)}")
    print("Running unclustered ordered logit...")
    ord_mod = OrderedModel(y, X, distr='logit')
    ord_res = ord_mod.fit(method='bfgs', disp=False)
    print(ord_res.summary())

    # Clustered standard errors at team level
    print("\nRunning clustered ordered logit (team-level clustering)...")
    clusters = model_df['team']
    ord_res_clus = ord_mod.fit(method='bfgs', disp=False, cov_type='cluster', cov_kwds={'groups': clusters})
    print(ord_res_clus.summary())

    # Save results
    output_filename = 'table_2_medical_aid_ingroup_sensitivity.md'
    save_summary_to_file(ord_res_clus.summary(), output_filename)
    print(f"\nResults saved to: tables/{output_filename}")

    return ord_res_clus, X.columns.tolist()


def create_forest_plot(results, variable_names):
    """
    Create a forest plot of regression coefficients.

    Parameters:
    -----------
    results : statsmodels results object
        The fitted regression model results
    variable_names : list
        List of variable names in the model
    """
    print("\n" + "="*80)
    print("CREATING FOREST PLOT")
    print("="*80)

    # Extract coefficients, standard errors, and confidence intervals
    coeffs = results.params
    std_errors = results.bse
    conf_int = results.conf_int()

    # Get p-values from results
    p_values = results.pvalues

    # Create a dataframe for easier plotting
    plot_df = pd.DataFrame({
        'variable': coeffs.index,
        'coef': coeffs.values,
        'se': std_errors.values,
        'ci_lower': conf_int[0].values,
        'ci_upper': conf_int[1].values,
        'pvalue': p_values.values
    })

    # Exclude threshold parameters (for ordered logit)
    plot_df = plot_df[~plot_df['variable'].str.contains('/', na=False)].copy()

    # Create cleaner variable labels
    label_map = {
        'age': 'Age',
        'education_level': 'Education Level',
        'material_disadvantage_index': 'Material Disadvantage',
        'tribal_identity': 'Tribal Identity',
        'party_member_flag': 'Party Member',
        'rank_code': 'Rank',
        'service_resid': 'Service (Residualized)',
        'coalition_trained_flag': 'Coalition Trained',
        'victim_benefits': 'Victimization',
        'early_contact': 'Contact with Sunni Arabs',
        'isis_evil_ideology_index': 'Essentialist Views',
        'always_all_arabs': 'Non-malleability',
        'IngroupIdentification': 'High Ingroup Identification',
        'Displaced Sunni': 'Displaced Sunni',
        'Sunni Collaborator': 'Sunni Collaborator',
        'Local ISIS Fighter': 'Local ISIS Fighter',
        'Foreign ISIS Fighter': 'Foreign ISIS Fighter'
    }

    plot_df['label'] = plot_df['variable'].map(lambda x: label_map.get(x, x))

    # Reverse order for plotting (so first variable is at top)
    plot_df = plot_df.iloc[::-1].reset_index(drop=True)

    # Create figure - increase height to accommodate gaps
    fig, ax = plt.subplots(figsize=(11, 14))

    # Define color scheme based on statistical significance and direction
    # Green: positive & p < 0.005
    # Blue: positive & 0.005 <= p < 0.05
    # Red: negative & p < 0.005
    # Orange: negative & 0.005 <= p < 0.05
    # Gray: p >= 0.05

    def get_significance_color(coef, pval):
        if pval >= 0.05:
            return '#95a5a6'  # Gray - not significant
        elif coef > 0:  # Positive effect
            if pval < 0.005:
                return '#27ae60'  # Green - highly significant positive
            else:
                return '#3498db'  # Blue - significant positive
        else:  # Negative effect
            if pval < 0.005:
                return '#e74c3c'  # Red - highly significant negative
            else:
                return '#e67e22'  # Orange - significant negative

    # Assign colors based on significance and direction
    colors = [get_significance_color(row['coef'], row['pvalue'])
              for _, row in plot_df.iterrows()]

    # Define category label colors (different from coefficient colors)
    psych_label_color = '#8e44ad'    # Purple for psychological factors
    behavior_label_color = '#16a085' # Teal for target identity
    control_label_color = '#000000'  # Black for controls

    # Psychological factors
    psych_factors = ['early_contact', 'victim_benefits', 'isis_evil_ideology_index',
                     'always_all_arabs', 'IngroupIdentification']

    # Political behaviors (scenarios)
    behaviors = ['Displaced Sunni', 'Sunni Collaborator', 'Local ISIS Fighter', 'Foreign ISIS Fighter']

    # Add spacing between variable groups
    # Create custom y-positions with gaps between groups
    y_positions = []
    current_y = 0
    gap_size = 1.5  # Size of gap between groups (adjust this to change spacing)

    for i, (idx, row) in enumerate(plot_df.iterrows()):
        var = row['variable']

        # Check if we're transitioning to a new group
        if i > 0:
            prev_var = plot_df.iloc[i-1]['variable']
            # Transitioning from controls to psych factors
            if (prev_var not in psych_factors and prev_var not in behaviors and
                var in psych_factors):
                current_y += gap_size
            # Transitioning from psych factors to behaviors
            elif (prev_var in psych_factors and var in behaviors):
                current_y += gap_size

        y_positions.append(current_y)
        current_y += 1

    # Plot confidence intervals
    for i, row in plot_df.iterrows():
        ax.plot([row['ci_lower'], row['ci_upper']], [y_positions[i], y_positions[i]],
                color=colors[i], linewidth=2, alpha=0.6)

    # Plot point estimates
    ax.scatter(plot_df['coef'], y_positions,
               c=colors, s=100, zorder=3, edgecolors='black', linewidths=1)

    # Add category labels
    # Note: y-coordinates now use custom y_positions with gaps

    # Find the y-positions for each category section
    psych_vars_indices = [i for i, var in enumerate(plot_df['variable']) if var in psych_factors]
    behavior_vars_indices = [i for i, var in enumerate(plot_df['variable']) if var in behaviors]
    control_vars_indices = [i for i, var in enumerate(plot_df['variable'])
                           if var not in psych_factors and var not in behaviors]

    # Calculate label positions using the custom y_positions
    if psych_vars_indices:
        psych_label_y = y_positions[max(psych_vars_indices)] + .35
        ax.text(-0.02, psych_label_y, 'Psychological Factors',
               transform=ax.get_yaxis_transform(),
               ha='right', va='bottom', fontsize=11, style='italic',
               fontweight='bold', color=psych_label_color)

    if behavior_vars_indices:
        behavior_label_y = y_positions[max(behavior_vars_indices)] + 0.2
        ax.text(-0.02, behavior_label_y, 'Target Identity\n(vs. rival Peshmerga)',
               transform=ax.get_yaxis_transform(),
               ha='right', va='bottom', fontsize=11, style='italic',
               fontweight='bold', color=behavior_label_color)

    if control_vars_indices:
        control_label_y = y_positions[max(control_vars_indices)] + .35
        ax.text(-0.02, control_label_y, 'Controls',
               transform=ax.get_yaxis_transform(),
               ha='right', va='bottom', fontsize=11, style='italic',
               fontweight='bold', color=control_label_color)

    # Add vertical line at 0
    ax.axvline(x=0, color='black', linestyle='--', linewidth=1, alpha=0.5)

    # Set y-axis labels with category-specific colors using custom positions
    ax.set_yticks(y_positions)
    ax.set_yticklabels(plot_df['label'])

    # Color y-axis labels by category
    for i, (idx, row) in enumerate(plot_df.iterrows()):
        var = row['variable']
        if var in psych_factors:
            ax.get_yticklabels()[i].set_color(psych_label_color)
        elif var in behaviors:
            ax.get_yticklabels()[i].set_color(behavior_label_color)
        else:
            ax.get_yticklabels()[i].set_color(control_label_color)

    # Calculate practical interpretation for ordered logit
    # For the key variable (IngroupIdentification), calculate probability change
    ingroup_coef = plot_df[plot_df['variable'] == 'IngroupIdentification']['coef'].values[0] if 'IngroupIdentification' in plot_df['variable'].values else 0
    # Approximate average marginal effect as coef/4 for ordered logit (rule of thumb)
    # This represents change in probability of highest category (least willing to help)
    prob_change = abs(ingroup_coef) * 25  # Convert to percentage (coef/4 * 100)

    # Labels and title
    ax.set_xlabel(f'Coefficient Estimate (95% CI)\n(Higher values = less willing to provide medical aid;\n'
                  f'e.g., Ingroup ID: 0→1 reduces unwillingness by ~{prob_change:.0f} percentage points)',
                  fontsize=11, fontweight='bold')
    ax.set_title('Sensitivity Analysis: Medical Aid Regression\nwith Ingroup Identification',
                 fontsize=14, fontweight='bold', pad=20)

    # Add legend with significance colors
    legend_elements = [
        mpatches.Patch(color='#27ae60', label='Positive, p < 0.005'),
        mpatches.Patch(color='#3498db', label='Positive, 0.005 ≤ p < 0.05'),
        mpatches.Patch(color='#e74c3c', label='Negative, p < 0.005'),
        mpatches.Patch(color='#e67e22', label='Negative, 0.005 ≤ p < 0.05'),
        mpatches.Patch(color='#95a5a6', label='Not significant (p ≥ 0.05)')
    ]
    ax.legend(handles=legend_elements, loc='upper right', framealpha=0.95, fontsize=9)

    # Grid
    ax.grid(axis='x', alpha=0.3, linestyle=':')

    # Adjust x-axis limits to leave space for labels
    x_min = min(plot_df['ci_lower'].min(), 0) - 0.5
    x_max = max(plot_df['ci_upper'].max(), 0) + 0.5
    ax.set_xlim(x_min, x_max)

    # Set y-axis limits to preserve spacing
    # Add padding at top and bottom
    y_min = min(y_positions) - 1
    y_max = max(y_positions) + 1
    ax.set_ylim(y_min, y_max)

    # Disable autoscaling to prevent matplotlib from overriding the limits
    ax.autoscale(enable=False, axis='y')

    plt.tight_layout()
    # Adjust layout to prevent labels from being cut off.
    # We use subplots_adjust instead of tight_layout() because tight_layout()
    # can rescale the axes and ignore the custom spacing we created.
    #fig.subplots_adjust(left=0.4, right=0.98, top=0.9, bottom=0.15)

    # Save figure
    output_png = os.path.join(FIGURES_DIR, 'coef_plot_medical_aid_ingroup_sensitivity.png')
    output_pdf = os.path.join(FIGURES_DIR, 'coef_plot_medical_aid_ingroup_sensitivity.pdf')

    plt.savefig(output_png, dpi=300)
    plt.savefig(output_pdf)

    print(f"Forest plot saved to:")
    print(f"  - {output_png}")
    print(f"  - {output_pdf}")

    # Also display the coefficient for IngroupIdentification
    ingroup_row = plot_df[plot_df['variable'] == 'IngroupIdentification']
    if not ingroup_row.empty:
        print(f"\nIngroupIdentification coefficient:")
        print(f"  Estimate: {ingroup_row.iloc[0]['coef']:.4f}")
        print(f"  95% CI: [{ingroup_row.iloc[0]['ci_lower']:.4f}, {ingroup_row.iloc[0]['ci_upper']:.4f}]")
        print(f"  Std Error: {ingroup_row.iloc[0]['se']:.4f}")

    return fig


def main():
    """Run sensitivity analysis with IngroupIdentification."""
    print("="*80)
    print("SENSITIVITY ANALYSIS: MEDICAL AID WITH INGROUP IDENTIFICATION")
    print("="*80)

    # Prepare data
    df = prepare_unified_data()

    # Run regression
    results, variable_names = run_medical_aid_sensitivity_regression(df)

    # Create forest plot
    fig = create_forest_plot(results, variable_names)

    print("\n" + "="*80)
    print("SENSITIVITY ANALYSIS COMPLETE")
    print("="*80)
    print(f"\nOutputs saved:")
    print(f"  - tables/table_2_medical_aid_ingroup_sensitivity.md")
    print(f"  - figures/coef_plot_medical_aid_ingroup_sensitivity.png")
    print(f"  - figures/coef_plot_medical_aid_ingroup_sensitivity.pdf")

    return results, fig


if __name__ == '__main__':
    main()
