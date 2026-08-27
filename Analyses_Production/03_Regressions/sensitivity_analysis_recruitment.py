#!/usr/bin/env python3
"""
Sensitivity Analysis of Psychological Factors to Recruitment Variables.

This script examines how the estimated effects of five key psychological
factors on four different outcomes change when additional control variables
related to unit recruitment are included in the regression models.
"""
import sqlite3
import pandas as pd
import statsmodels.api as sm
from statsmodels.miscmodels.ordinal_model import OrderedModel
import os
import sys
import numpy as np
import itertools
from matplotlib.lines import Line2D
import matplotlib.pyplot as plt

# --- Setup ---
SCRIPT_DIR = os.path.dirname(os.path.abspath(__file__))
BASE_DIR = os.path.join(SCRIPT_DIR, '../..')
sys.path.append(os.path.join(BASE_DIR, 'Utilities'))

# --- Constants ---
DB_PATH = os.path.join(BASE_DIR, 'Survey_Data/peshmerga_survey.db')
MASTER_CONTROLS_CSV = os.path.join(BASE_DIR, 'Analyses_Production/03_Regressions/Controls/master_controls.csv')
# Robustness figures live in figures/Robustness/ (where the tracked references are)
FIGURES_DIR = os.path.join(BASE_DIR, 'figures/Robustness')
os.makedirs(FIGURES_DIR, exist_ok=True)

# --- Variable Definitions ---
BASELINE_CONTROLS = [
    'age', 'education_level', 'material_disadvantage_index', 'party_member_flag',
    'rank_code', 'service_resid', 'coalition_trained_flag', 'IngroupIdentification'
]

PSYCH_FACTORS = [
    'isis_evil_ideology_index', 'outgroup_fixedness', 'victim_benefits',
    'early_contact', 'tribal_identity'
]

RECRUITMENT_VARS = [
    'year_joined', 'knew_platoon_commander', 'platoon_commander_same_tribe',
    'brigade_commander_tribal_family', 'previous_unit_different',
    'where_joined', 'knew_platoon_members', 'who_introduced',
    'had_friends_before', 'joined_alone_or_group', 'feel_safer',
    'threats_if_not_join', 'brigade_commander_knows', 'provided_own_gun'
]

# --- Data Loading and Preparation ---

def load_and_prepare_base_data():
    """Loads and prepares a base DataFrame with all necessary variables."""
    print("Loading and preparing base data...")
    
    df = pd.read_csv(MASTER_CONTROLS_CSV)

    with sqlite3.connect(DB_PATH) as con:
        recruitment_df = pd.read_sql_query(f"SELECT response_id, current_unit, {', '.join(RECRUITMENT_VARS)} FROM unit_recruitment", con)
        intergroup_attitudes_df = pd.read_sql_query('SELECT * FROM intergroup_attitudes', con)
        training_combat_df = pd.read_sql_query('SELECT response_id, feeling_killing_daesh, motivation_in_combat FROM training_combat', con)
        background_df = pd.read_sql_query('SELECT response_id, governorate_grew_up FROM background', con)
        metadata_df = pd.read_sql_query('SELECT response_id, team, cluster FROM survey_metadata', con)

    # Merge, handling suffixes for any overlapping columns NOT including 'response_id'
    df = pd.merge(df, recruitment_df, on='response_id', how='left', suffixes=('', '_rec'))
    df = pd.merge(df, intergroup_attitudes_df, on='response_id', how='left', suffixes=('', '_ia'))
    df = pd.merge(df, training_combat_df, on='response_id', how='left', suffixes=('', '_tc'))
    df = pd.merge(df, background_df, on='response_id', how='left', suffixes=('', '_bg'))
    df = pd.merge(df, metadata_df, on='response_id', how='left', suffixes=('', '_meta'))
    
    # Clean up any duplicate columns by preferring the one without a suffix
    for suffix in ['_rec', '_ia', '_tc', '_bg', '_meta']:
        for col in [c for c in df.columns if c.endswith(suffix)]:
            df.drop(col, axis=1, inplace=True)

    # --- Create Analysis Variables ---
    df['victim_benefits'] = ((df['has_martyr_benefits'] == 1) | (df['has_polprisoner_benefits'] == 1)).astype(float)
    
    def parse_reasons(value):
        if pd.isna(value) or str(value).strip() == '': return []
        return [r.strip() for r in str(value).split(',') if r.strip()]
    evil_codes = {'1', '2', '8', '10'}
    reasons = df['why_arabs_joined_daesh'].apply(parse_reasons)
    total_reasons = reasons.apply(len).replace(0, np.nan)
    df['isis_evil_ideology_index'] = reasons.apply(lambda r: sum(1 for c in r if c in evil_codes)) / total_reasons

    df['always_all_arabs'] = ((df['sunni_support_2014'] == 1) & (df['sunni_support_now'] == 1)).astype(float)
    df.loc[df['sunni_support_2014'].isna() | df['sunni_support_now'].isna(), 'always_all_arabs'] = np.nan

    df['early_contact'] = (~df['governorate_grew_up'].isin([1, 2, 3])).astype(float)
    df.loc[df['governorate_grew_up'].isna(), 'early_contact'] = np.nan

    df['like_to_kill'] = (df['feeling_killing_daesh'] == 1).astype(float)
    
    def clean_score(val):
        if pd.isna(val): return np.nan
        try: return float(str(val).split(',')[0].strip())
        except (ValueError, TypeError): return np.nan
    
    for col in [c for c in df.columns if 'punishment_daesh_supporters_' in c]:
        df[col] = df[col].apply(clean_score)

    print("Data preparation complete.")
    return df

# --- Data Transformation for Regressions ---
def get_long_df(df, value_vars_map, new_dv_name, condition_col_name):
    value_vars = list(value_vars_map.keys())
    id_vars = [c for c in df.columns if c not in value_vars]
    df_long = pd.melt(df, id_vars=id_vars, value_vars=value_vars, var_name=f"{condition_col_name}_raw", value_name=new_dv_name)
    df_long[condition_col_name] = df_long[f"{condition_col_name}_raw"].map(value_vars_map)
    return df_long.drop(columns=[f"{condition_col_name}_raw"]).dropna(subset=[new_dv_name])

def prep_medical_aid(df):
    scenarios = {'help_other_peshmerga': 'Other Peshmerga', 'help_displaced_sunni': 'Displaced Sunni', 'help_sunni_collaborator': 'Sunni Collaborator', 'help_local_daesh': 'Local ISIS Fighter', 'help_foreign_daesh': 'Foreign ISIS Fighter'}
    df_long = get_long_df(df, scenarios, 'medical_aid', 'scenario')
    df_long = pd.get_dummies(df_long, columns=['scenario'], drop_first=True, dtype=float)
    return df_long, [c for c in df_long.columns if c.startswith('scenario_')]

def prep_should_punish(df):
    punish_vars = {'should_punish_pesh': 'General_ingroup', 'should_punish_unit70': 'unit70', 'should_punish_unit80': 'unit80', 'should_punish_hashd': 'Outgroup'}
    df_long = get_long_df(df, punish_vars, 'should_punish_val', 'punish_type')
    df_long['should_punish_binary'] = df_long['should_punish_val'] - 1
    
    puk = [1, 6, 8]; kdp = [2, 4]
    def get_cond(r):
        if r['punish_type'] == 'General_ingroup': return 'General_ingroup'
        if r['punish_type'] == 'Outgroup': return 'Outgroup'
        if pd.isna(r['current_unit']): return None
        if r['current_unit'] in puk: return 'Own_party' if r['punish_type'] == 'unit70' else 'Other_party'
        if r['current_unit'] in kdp: return 'Own_party' if r['punish_type'] == 'unit80' else 'Other_party'
        return None
    df_long['condition'] = df_long.apply(get_cond, axis=1)
    df_long.dropna(subset=['condition'], inplace=True)
    df_long = pd.get_dummies(df_long, columns=['condition'], drop_first=True, dtype=float)
    return df_long, [c for c in df_long.columns if c.startswith('condition_')]

def prep_supports_execution(df):
    scenarios = {'punishment_daesh_supporters_no': 'Control', 'punishment_daesh_supporters_coerced': 'Coerced', 'punishment_daesh_supporters_atr': 'Atrocity', 'punishment_daesh_supporters_rep': 'Repressed'}
    df_long = get_long_df(df, scenarios, 'punishment_score', 'punishment_scenario')
    df_long['supports_execution'] = (df_long['punishment_score'] == 1).astype(float)
    df_long = pd.get_dummies(df_long, columns=['punishment_scenario'], drop_first=True, dtype=float)
    return df_long, [c for c in df_long.columns if c.startswith('punishment_scenario_')]

# --- Analysis & Plotting ---

def run_single_spec(df, dv, controls, cluster_col, model_type, exp_vars):
    df_model = df.copy()
    predictor_vars = list(set(PSYCH_FACTORS + controls + exp_vars))
    
    cols_to_na_check = [v for v in predictor_vars + [dv, cluster_col] if v in df_model.columns]
    df_model.dropna(subset=cols_to_na_check, inplace=True)

    X_vars = [v for v in predictor_vars if v in df_model.columns]
    if len(df_model) < len(X_vars) + 50: return None
    
    X = sm.add_constant(df_model[X_vars], has_constant='add')
    y = df_model[dv]

    try:
        if model_type == 'logit':
            model = sm.Logit(y, X).fit(disp=0, cov_type='cluster', cov_kwds={'groups': df_model[cluster_col]})
        elif model_type == 'ordered':
            model = OrderedModel(y, X.drop(columns='const'), distr='logit').fit(method='bfgs', disp=0, cov_type='cluster', cov_kwds={'groups': df_model[cluster_col]})
        return {factor: {'coef': model.params.get(factor, np.nan), 'pvalue': model.pvalues.get(factor, np.nan)} for factor in PSYCH_FACTORS}
    except Exception:
        return None

def plot_sensitivity(results_df):
    print("\nGenerating plots...")
    for outcome_name in results_df['outcome'].unique():
        plot_df = results_df[results_df['outcome'] == outcome_name]
        if plot_df.empty: continue

        baseline_df = plot_df[plot_df['control_var'] == 'Baseline'].set_index('factor')
        sensitivity_df = plot_df[plot_df['control_var'] != 'Baseline']
        if baseline_df.empty: continue
        
        ordered_rec_vars = [rv for rv in RECRUITMENT_VARS if rv in sensitivity_df['control_var'].unique()]
        
        fig, axes = plt.subplots(len(PSYCH_FACTORS), 1, figsize=(10, 15), sharex=False, squeeze=False)
        axes = axes.flatten()
        fig.suptitle(f'Sensitivity to Recruitment Controls: {outcome_name}', fontsize=16, y=0.99)
        
        for i, factor in enumerate(PSYCH_FACTORS):
            ax = axes[i]
            if factor not in baseline_df.index or pd.isna(baseline_df.loc[factor, 'coef']): continue
            
            base_coef = baseline_df.loc[factor, 'coef']
            ax.axvline(base_coef, color='r', linestyle='--', label='Baseline', zorder=1)
            
            factor_sens_df = sensitivity_df[sensitivity_df['factor'] == factor].set_index('control_var').reindex(ordered_rec_vars).reset_index()

            y_pos = np.arange(len(ordered_rec_vars))
            
            for j, row in factor_sens_df.iterrows():
                if pd.isna(row['coef']): continue
                is_sig = row['pvalue'] < 0.05
                ax.plot([base_coef, row['coef']], [j, j], c='gray', alpha=0.6, linestyle='-')
                ax.scatter(row['coef'], j, s=80, facecolor='k' if is_sig else 'w', edgecolor='k', zorder=3)

            ax.set_yticks(y_pos)
            ax.set_yticklabels([l.replace('_', ' ').title() for l in ordered_rec_vars])
            ax.set_title(factor.replace('_', ' ').title(), loc='left', fontsize=11, fontweight='bold')
            ax.invert_yaxis()
            ax.grid(True, which='major', axis='x', linestyle='--', alpha=0.5)

        legend_elements = [Line2D([0], [0], color='r', ls='--', label='Baseline Coef'),
                           Line2D([], [], marker='o', ls='', c='k', mfc='k', markersize=8, label='Significant (p<0.05)'),
                           Line2D([], [], marker='o', ls='', c='k', mfc='w', markersize=8, label='Insignificant (p>=0.05)')]
        fig.legend(handles=legend_elements, loc='upper right', bbox_to_anchor=(1.25, 0.9))
        plt.xlabel('Coefficient Value')
        fig.tight_layout(rect=[0.1, 0.02, 0.85, 0.95])
        
        output_path = os.path.join(FIGURES_DIR, f'sensitivity_recruitment_{outcome_name.replace(" ", "_").lower()}.png')
        plt.savefig(output_path, dpi=300)
        print(f"Plot saved to: {output_path}")
        plt.close(fig)

def main():
    df_main = load_and_prepare_base_data()
    all_results = []
    
    regression_specs = {
        'Desire to Kill': {'dv': 'like_to_kill', 'cluster': 'team', 'model': 'logit', 'prepare': lambda d: (d, [])},
        'Medical Aid': {'dv': 'medical_aid', 'cluster': 'team', 'model': 'ordered', 'prepare': prep_medical_aid},
        'Should Punish': {'dv': 'should_punish_binary', 'cluster': 'response_id', 'model': 'logit', 'prepare': prep_should_punish},
        'Supports Execution': {'dv': 'supports_execution', 'cluster': 'team', 'model': 'logit', 'prepare': prep_supports_execution},
    }

    for name, spec in regression_specs.items():
        print(f"--- Running analysis for: {name} ---")
        df_prepared, exp_vars = spec['prepare'](df_main.copy())
        
        # Baseline model
        print("  ... running baseline model")
        res = run_single_spec(df_prepared, spec['dv'], BASELINE_CONTROLS, spec['cluster'], spec['model'], exp_vars)
        if res:
            for factor, values in res.items():
                all_results.append({'outcome': name, 'factor': factor, 'control_var': 'Baseline', **values})

        # Sensitivity models
        for rec_var in RECRUITMENT_VARS:
            print(f"  ... adding control: {rec_var}")
            if rec_var in (BASELINE_CONTROLS + PSYCH_FACTORS): continue
            
            controls = BASELINE_CONTROLS + [rec_var]
            res = run_single_spec(df_prepared, spec['dv'], controls, spec['cluster'], spec['model'], exp_vars)
            if res:
                for factor, values in res.items():
                    all_results.append({'outcome': name, 'factor': factor, 'control_var': rec_var, **values})
    
    results_df = pd.DataFrame(all_results)
    if results_df.empty:
        print("\nNo results were generated. Exiting.")
        return
        
    plot_sensitivity(results_df)

if __name__ == '__main__':
    main()
