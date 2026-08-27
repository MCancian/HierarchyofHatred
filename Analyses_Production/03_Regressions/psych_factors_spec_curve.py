#!/usr/bin/env python3
"""
Specification Curve Analysis for 5 psychological factors across 4 outcomes.

This script runs regressions for combinations of control variables to assess
the robustness of coefficients for variables of interest.
"""

import sqlite3
import pandas as pd
import statsmodels.api as sm
from statsmodels.miscmodels.ordinal_model import OrderedModel
import os
import sys
import numpy as np
import itertools
import matplotlib.pyplot as plt
import seaborn as sns
from matplotlib.lines import Line2D


# --- Setup ---
# Path setup
SCRIPT_DIR = os.path.dirname(os.path.abspath(__file__))
BASE_DIR = os.path.join(SCRIPT_DIR, '../..')
sys.path.append(os.path.join(BASE_DIR, 'Utilities'))
sys.path.append(os.path.dirname(__file__))

# Local imports
from survey_analysis import prepare_data

# --- Constants ---
DB_PATH = os.path.join(BASE_DIR, 'Survey_Data/peshmerga_survey.db')
MASTER_CONTROLS_CSV = os.path.join(BASE_DIR, 'Analyses_Production/03_Regressions/Controls/master_controls.csv')
TABLES_DIR = os.path.join(BASE_DIR, 'tables')
# Robustness figures live in figures/Robustness/ (where the tracked references are)
FIGURES_DIR = os.path.join(BASE_DIR, 'figures/Robustness')
os.makedirs(FIGURES_DIR, exist_ok=True)

# --- Variable Definitions ---
# Outgroup Beliefs: Cognitive frameworks about the outgroup (Pettigrew's intergroup attribution bias)
OUTGROUP_BELIEFS = [
    'isis_evil_ideology_index',    # Negative Outgroup Attribution
    'outgroup_fixedness'            # Outgroup Fixedness
]

# Subjective Characteristics: Personal experiences and traits
SUBJECTIVE_CHARACTERISTICS = [
    'early_contact',                # Early Contact with Sunni Arabs
    'victim_benefits',              # Victimization
    'IngroupIdentification'         # Ingroup Identification (Kurdish nationalism via combat motivation)
]

# Combined list for regression (maintains backward compatibility)
PSYCH_FACTORS = OUTGROUP_BELIEFS + SUBJECTIVE_CHARACTERISTICS

VARIABLE_OF_INTEREST_FOR_SORTING = 'victim_benefits'

# The other controls to be combined
OPTIONAL_CONTROLS = [
    'age',
    'education_level',
    'material_disadvantage_index',
    'tribal_identity',              # Moved from psychological factors to controls
    'party_member_flag',
    'rank_code',
    'service_resid',
    'coalition_trained_flag'
]

OUTCOMES = {
    'desire_to_kill': 'Desire to Kill',
    'medical_aid': 'Medical Aid',
    'should_punish': 'Should Punish',
    'supports_execution': 'Supports Execution'
}

# --- Data Preparation ---

def create_ingroup_identification_variable(df):
    """Creates the IngroupIdentification binary variable."""
    conn = sqlite3.connect(DB_PATH)
    query = "SELECT response_id, motivation_in_combat FROM training_combat"
    motivation_df = pd.read_sql_query(query, conn)
    conn.close()

    def has_code_7(value):
        if pd.isna(value): return np.nan
        codes = [code.strip() for code in str(value).split(',')]
        return 1 if '7' in codes else 0

    motivation_df['IngroupIdentification'] = motivation_df['motivation_in_combat'].apply(has_code_7)
    return df.merge(motivation_df[['response_id', 'IngroupIdentification']], on='response_id', how='left')


def prepare_analysis_data():
    """Loads and prepares all data required for all regressions."""
    print("Loading and preparing data...")
    df = prepare_data()

    # --- Add variables from run_all_regressions.py ---
    # `victim_benefits`
    df['victim_benefits'] = ((df['has_martyr_benefits'] == 1) | (df['has_polprisoner_benefits'] == 1)).astype('int64')
    
    # `IngroupIdentification`
    df = create_ingroup_identification_variable(df)

    # DV for regression 1
    df['like_to_kill'] = (df['feeling_killing_daesh'] == 1).astype('int64')
    
    # DVs for regression 3
    conn = sqlite3.connect(DB_PATH)
    should_punish_query = """
    SELECT response_id, should_punish_unit70, should_punish_unit80, should_punish_pesh, should_punish_hashd
    FROM intergroup_attitudes
    """
    should_punish_df = pd.read_sql_query(should_punish_query, conn)
    conn.close()
    df = df.merge(should_punish_df, on='response_id', how='left')

    # DV for regression 4
    # Clean punishment_score: handle '2,3' by taking the first value
    def clean_score(val):
        if pd.isna(val):
            return np.nan
        if isinstance(val, str):
            val = val.split(',')[0].strip()
            try:
                return int(val)
            except ValueError:
                return np.nan
        return val

    punishment_cols = ['punishment_daesh_supporters_no', 'punishment_daesh_supporters_coerced', 
                       'punishment_daesh_supporters_atr', 'punishment_daesh_supporters_rep']

    for col in punishment_cols:
        if col in df.columns:
            df[col] = df[col].apply(clean_score)


    print(f"Data preparation complete. Total observations: {len(df)}")
    return df


# --- Regression Functions ---

def run_desire_to_kill_spec(df, controls):
    """Regression 1: Desire to Kill an ISIS Fighter"""
    X_vars = PSYCH_FACTORS + controls
    df_reg = df.dropna(subset=X_vars + ['like_to_kill', 'team'])
    
    if len(df_reg) < 100: return None

    X = sm.add_constant(df_reg[X_vars])
    y = df_reg['like_to_kill']
    clusters = df_reg['team']
    
    try:
        model = sm.Logit(y, X).fit(disp=False, cov_type='cluster', cov_kwds={'groups': clusters})
        return {factor: {'coef': model.params[factor], 'pvalue': model.pvalues[factor]} for factor in PSYCH_FACTORS}
    except Exception as e:
        # print(f"  [WARN] Desire to kill spec failed: {e}")
        return None


def run_medical_aid_spec(df, controls):
    """Regression 2: Unwillingness to Provide Medical Aid"""
    scenarios = {
        'Other Peshmerga': 'help_other_peshmerga', 'Displaced Sunni': 'help_displaced_sunni',
        'Sunni Collaborator': 'help_sunni_collaborator', 'Local ISIS Fighter': 'help_local_daesh',
        'Foreign ISIS Fighter': 'help_foreign_daesh'
    }
    dfs = []
    for scenario_name, var_name in scenarios.items():
        if var_name in df.columns:
            df_subset = df[df[var_name].notna()].copy()
            df_subset['medical_aid'] = df_subset[var_name]
            df_subset['scenario'] = scenario_name
            dfs.append(df_subset)
    if not dfs: return None
    df_long = pd.concat(dfs, ignore_index=True)

    X_vars = PSYCH_FACTORS + controls + ['scenario']
    df_reg = df_long.dropna(subset=X_vars + ['medical_aid', 'team'])

    if len(df_reg) < 100: return None

    X = df_reg[X_vars].copy()
    X['scenario'] = pd.Categorical(X['scenario'], categories=scenarios.keys(), ordered=False)
    X = pd.get_dummies(X, columns=['scenario'], drop_first=True, dtype=int)
    y = df_reg['medical_aid']
    clusters = df_reg['team']

    try:
        model = OrderedModel(y, X, distr='logit').fit(method='bfgs', disp=False, cov_type='cluster', cov_kwds={'groups': clusters})
        return {factor: {'coef': model.params[factor], 'pvalue': model.pvalues[factor]} for factor in PSYCH_FACTORS}
    except Exception as e:
        # print(f"  [WARN] Medical aid spec failed: {e}")
        return None

def run_should_punish_spec(df, controls):
    """Regression 3: Excusing Abuse of Civilians"""
    puk_aligned = [1, 6, 8]
    kdp_aligned = [2, 4]
    
    df_list = []
    # General ingroup
    df_general = df[df['should_punish_pesh'].notna()].copy()
    df_general['should_punish_binary'] = df_general['should_punish_pesh'] - 1
    df_general['condition'] = 'General_ingroup'
    df_list.append(df_general)
    # Own party
    df_own_puk = df[df['current_unit'].isin(puk_aligned) & df['should_punish_unit70'].notna()].copy()
    df_own_puk['should_punish_binary'] = df_own_puk['should_punish_unit70'] - 1
    df_own_puk['condition'] = 'Own_party'
    df_own_kdp = df[(df['current_unit'].isin(kdp_aligned)) & (df['should_punish_unit80'].notna())].copy()
    df_own_kdp['should_punish_binary'] = df_own_kdp['should_punish_unit80'] - 1
    df_own_kdp['condition'] = 'Own_party'
    df_list.extend([df_own_puk, df_own_kdp])
    # Other party
    df_other_puk = df[(df['current_unit'].isin(puk_aligned)) & (df['should_punish_unit80'].notna())].copy()
    df_other_puk['should_punish_binary'] = df_other_puk['should_punish_unit80'] - 1
    df_other_puk['condition'] = 'Other_party'
    df_other_kdp = df[(df['current_unit'].isin(kdp_aligned)) & (df['should_punish_unit70'].notna())].copy()
    df_other_kdp['should_punish_binary'] = df_other_kdp['should_punish_unit70'] - 1
    df_other_kdp['condition'] = 'Other_party'
    df_list.extend([df_other_puk, df_other_kdp])
    # Outgroup
    df_outgroup = df[df['should_punish_hashd'].notna()].copy()
    df_outgroup['should_punish_binary'] = df_outgroup['should_punish_hashd'] - 1
    df_outgroup['condition'] = 'Outgroup'
    df_list.append(df_outgroup)

    df_long = pd.concat(df_list, ignore_index=True)
    df_long['should_punish_binary'] = df_long['should_punish_binary'].astype('int64')

    X_vars = PSYCH_FACTORS + controls + ['condition']
    df_reg = df_long.dropna(subset=X_vars + ['should_punish_binary', 'response_id'])

    if len(df_reg) < 100: return None

    X = df_reg[X_vars].copy()
    X['condition'] = pd.Categorical(X['condition'], categories=['General_ingroup', 'Own_party', 'Other_party', 'Outgroup'], ordered=False)
    X = pd.get_dummies(X, columns=['condition'], drop_first=True, dtype=int)
    X = sm.add_constant(X, has_constant='add')
    y = df_reg['should_punish_binary']
    clusters = df_reg['response_id']

    try:
        model = sm.Logit(y, X).fit(disp=False, cov_type='cluster', cov_kwds={'groups': clusters})
        return {factor: {'coef': model.params[factor], 'pvalue': model.pvalues[factor]} for factor in PSYCH_FACTORS}
    except Exception as e:
        # print(f"  [WARN] Should punish spec failed: {e}")
        return None

def run_supports_execution_spec(df, controls):
    """Regression 4: Support for Executing ISIS Supporters"""
    scenarios = {
        'Control': 'punishment_daesh_supporters_no', 'Coerced': 'punishment_daesh_supporters_coerced',
        'Atrocity': 'punishment_daesh_supporters_atr', 'Repressed': 'punishment_daesh_supporters_rep'
    }
    dfs = []
    for scenario_name, var_name in scenarios.items():
        if var_name in df.columns:
            df_subset = df[df[var_name].notna()].copy()
            df_subset['punishment_score'] = df_subset[var_name]
            df_subset['punishment_scenario'] = scenario_name
            dfs.append(df_subset)
    if not dfs: return None
    df_long = pd.concat(dfs, ignore_index=True)
    df_long = df_long.dropna(subset=['punishment_score'])
    df_long['punishment_score'] = df_long['punishment_score'].astype(int)
    # Binary DV: 1 = supports executing ISIS supporters (matches run_all_regressions.py)
    df_long['supports_execution'] = (df_long['punishment_score'] == 1).astype('int64')

    X_vars = PSYCH_FACTORS + controls + ['punishment_scenario']
    df_reg = df_long.dropna(subset=X_vars + ['supports_execution', 'team'])

    if len(df_reg) < 100: return None

    X = df_reg[X_vars].copy()
    X['punishment_scenario'] = pd.Categorical(X['punishment_scenario'], categories=scenarios.keys(), ordered=False)
    X = pd.get_dummies(X, columns=['punishment_scenario'], drop_first=True, dtype=int)
    X = sm.add_constant(X, has_constant='add')
    y = df_reg['supports_execution']
    clusters = df_reg['team']

    try:
        model = sm.Logit(y, X).fit(disp=False, cov_type='cluster', cov_kwds={'groups': clusters})
        return {factor: {'coef': model.params[factor], 'pvalue': model.pvalues[factor]} for factor in PSYCH_FACTORS}
    except Exception as e:
        # print(f"  [WARN] Supports execution spec failed: {e}")
        return None

# --- Main Execution ---
def main():
    """Run all analyses and generate plots."""
    df = prepare_analysis_data()
    
    control_combinations = []
    for i in range(len(OPTIONAL_CONTROLS) + 1):
        for combo in itertools.combinations(OPTIONAL_CONTROLS, i):
            control_combinations.append(list(combo))
    
    print(f"\nGenerated {len(control_combinations)} control combinations.")
    
    all_results = []
    regression_functions = {
        'desire_to_kill': run_desire_to_kill_spec,
        'medical_aid': run_medical_aid_spec,
        'should_punish': run_should_punish_spec,
        'supports_execution': run_supports_execution_spec,
    }

    for i, controls in enumerate(control_combinations):
        print(f"Running specification {i+1}/{len(control_combinations)}...")
        for outcome, func in regression_functions.items():
            results = func(df, controls)
            if results:
                for factor, values in results.items():
                    all_results.append({
                        'outcome': OUTCOMES[outcome],
                        'spec_id': i,
                        'factor': factor,
                        'coef': values['coef'],
                        'pvalue': values['pvalue'],
                        'n_controls': len(controls),
                    })

    if not all_results:
        print("No results generated. Exiting.")
        return

    results_df = pd.DataFrame(all_results)
    
    # --- Plotting ---
    print("\nGenerating plots...")
    for outcome_name in results_df['outcome'].unique():
        plt.style.use('seaborn-v0_8-whitegrid')
        fig, ax = plt.subplots(figsize=(15, 8))
        
        outcome_df = results_df[results_df['outcome'] == outcome_name].copy()
        if outcome_df.empty:
            print(f"No results to plot for outcome: {outcome_name}")
            continue

        # Get the desired order of spec_id based on the sorting variable's coefficient
        spec_order_df = outcome_df[outcome_df['factor'] == VARIABLE_OF_INTEREST_FOR_SORTING].sort_values('coef')
        spec_order = spec_order_df['spec_id'].unique().tolist()
        
        spec_id_to_order = {spec_id: i for i, spec_id in enumerate(spec_order)}
        
        outcome_df['spec_order'] = outcome_df['spec_id'].map(spec_id_to_order)
        outcome_df = outcome_df.dropna(subset=['spec_order'])
        outcome_df['spec_order'] = outcome_df['spec_order'].astype(int)

        palette = sns.color_palette('husl', n_colors=len(PSYCH_FACTORS))
        
        for i, factor in enumerate(PSYCH_FACTORS):
            factor_df = outcome_df[outcome_df['factor'] == factor].sort_values('spec_order')
            if factor_df.empty: continue

            ax.plot(factor_df['spec_order'], factor_df['coef'], color=palette[i], alpha=0.3, zorder=4)

            significant = factor_df[factor_df['pvalue'] < 0.05]
            insignificant = factor_df[factor_df['pvalue'] >= 0.05]

            ax.scatter(significant['spec_order'], significant['coef'], color=palette[i], s=25, zorder=5)
            ax.scatter(insignificant['spec_order'], insignificant['coef'], facecolors='none', edgecolors=palette[i], s=25, zorder=5)

        # Custom legend with category separation
        legend_elements = []

        # Outgroup Beliefs section
        legend_elements.append(Line2D([0], [0], color='none', label='Outgroup Beliefs:',
                                      markersize=0, linewidth=0))
        for i, factor in enumerate(OUTGROUP_BELIEFS):
            legend_elements.append(Line2D([0], [0], color=palette[i], lw=2,
                                          label=f'  {factor}'))

        # Spacer
        legend_elements.append(Line2D([0], [0], color='none', label='',
                                      markersize=0, linewidth=0))

        # Subjective Characteristics section
        legend_elements.append(Line2D([0], [0], color='none', label='Subjective Characteristics:',
                                      markersize=0, linewidth=0))
        for i, factor in enumerate(SUBJECTIVE_CHARACTERISTICS):
            idx = len(OUTGROUP_BELIEFS) + i
            legend_elements.append(Line2D([0], [0], color=palette[idx], lw=2,
                                          label=f'  {factor}'))

        # Significance markers
        legend_elements.append(Line2D([0], [0], marker='o', color='w',
                                      label='Significant (p<0.05)',
                                      markerfacecolor='grey', markersize=8))
        legend_elements.append(Line2D([0], [0], marker='o', color='w',
                                      label='Insignificant (p>=0.05)',
                                      markerfacecolor='none', markeredgecolor='gray', markersize=8))

        ax.axhline(0, color='grey', linestyle='--', linewidth=0.8)
        ax.set_title(f'Specification Curve for {outcome_name}\nPsychological Factors: Outgroup Beliefs vs. Subjective Characteristics', fontsize=16, pad=20)
        ax.set_xlabel(f'Model Specification (Sorted by "{VARIABLE_OF_INTEREST_FOR_SORTING}" coefficient)', fontsize=12)
        ax.set_ylabel('Coefficient Value', fontsize=12)
        ax.legend(handles=legend_elements, title='', bbox_to_anchor=(1.05, 1), loc='upper left')

        summary_lines = []
        summary_lines.append('OUTGROUP BELIEFS:')
        for factor in OUTGROUP_BELIEFS:
            factor_df = outcome_df[outcome_df['factor'] == factor]
            num_specs = len(factor_df)
            if num_specs > 0:
                num_significant = len(factor_df[factor_df['pvalue'] < 0.05])
                percent_significant = (num_significant / num_specs) * 100
                summary_lines.append(f'  {factor}: {num_significant}/{num_specs} ({percent_significant:.1f}%) significant')

        summary_lines.append('')  # Blank line

        summary_lines.append('SUBJECTIVE CHARACTERISTICS:')
        for factor in SUBJECTIVE_CHARACTERISTICS:
            factor_df = outcome_df[outcome_df['factor'] == factor]
            num_specs = len(factor_df)
            if num_specs > 0:
                num_significant = len(factor_df[factor_df['pvalue'] < 0.05])
                percent_significant = (num_significant / num_specs) * 100
                summary_lines.append(f'  {factor}: {num_significant}/{num_specs} ({percent_significant:.1f}%) significant')

        fig.text(0.5, 0.03, '\n'.join(summary_lines), ha='center', fontsize=9, wrap=True)
        
        plt.tight_layout(rect=[0, 0.1, 0.85, 0.95])
        
        safe_outcome_name = outcome_name.replace(' ', '_').lower()
        output_path = os.path.join(FIGURES_DIR, f'spec_curve_psych_factors_{safe_outcome_name}.png')
        plt.savefig(output_path, dpi=300)
        print(f"Plot saved to: {output_path}")
        plt.close(fig)

if __name__ == '__main__':
    main()