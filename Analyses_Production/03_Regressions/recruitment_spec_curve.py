#!/usr/bin/env python3
"""
Specification Curve Analysis for Recruitment Factors.

This script runs a full specification curve analysis to test the robustness
of 14 recruitment-related variables. It iterates through every possible 
combination of 13 other control variables (5 psychological factors and 8 
baseline controls), resulting in 8,192 specifications per outcome.

The primary output is a set of bar charts, one for each of the 4 outcomes,
showing the percentage of specifications in which each recruitment variable
was statistically significant (p < 0.05).
"""
import sqlite3
import pandas as pd
import statsmodels.api as sm
from statsmodels.miscmodels.ordinal_model import OrderedModel
import os
import sys
import numpy as np
import itertools
from concurrent.futures import ProcessPoolExecutor, as_completed
import matplotlib.pyplot as plt
from tqdm import tqdm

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
RECRUITMENT_VARS = [
    'year_joined', 'knew_platoon_commander', 'platoon_commander_same_tribe',
    'brigade_commander_tribal_family', 'previous_unit_different',
    'where_joined', 'knew_platoon_members', 'who_introduced',
    'had_friends_before', 'joined_alone_or_group', 'feel_safer',
    'threats_if_not_join', 'brigade_commander_knows', 'provided_own_gun'
]

OPTIONAL_CONTROLS = [
    'age', 'education_level', 'material_disadvantage_index', 'party_member_flag',
    'rank_code', 'service_resid', 'coalition_trained_flag', 'IngroupIdentification',
    'isis_evil_ideology_index', 'always_all_arabs', 'victim_benefits',
    'early_contact', 'tribal_identity'
]

# --- Global DataFrame for Multiprocessing ---
df_main = None

# --- Data Loading ---
def load_and_prepare_data():
    """Loads and prepares a base DataFrame, carefully handling column overlaps."""
    print("Loading and preparing base data...")
    
    # Base dataframe with verified controls
    df = pd.read_csv(MASTER_CONTROLS_CSV)

    with sqlite3.connect(DB_PATH) as con:
        # Load all other required data
        recruitment_df = pd.read_sql_query(f"SELECT * FROM unit_recruitment", con)
        intergroup_attitudes_df = pd.read_sql_query('SELECT * FROM intergroup_attitudes', con)
        training_combat_df = pd.read_sql_query('SELECT * FROM training_combat', con)
        background_df = pd.read_sql_query('SELECT * FROM background', con)
        metadata_df = pd.read_sql_query('SELECT response_id, team FROM survey_metadata', con) # Only need team and cluster from here

    # Merge new dataframes, ensuring no duplicate columns are created
    for new_df in [recruitment_df, intergroup_attitudes_df, training_combat_df, background_df, metadata_df]:
        # Identify new columns to add (all columns in new_df not in df, except the join key)
        new_cols = new_df.columns.difference(df.columns).tolist()
        df = pd.merge(df, new_df[['response_id'] + new_cols], on='response_id', how='left')

    # --- Create Analysis Variables from Raw Data ---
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

    # Create Dependent Variables
    df['like_to_kill'] = (df['feeling_killing_daesh'] == 1).astype(float)
    
    def clean_score(val):
        if pd.isna(val): return np.nan
        try: return float(str(val).split(',')[0].strip())
        except (ValueError, TypeError): return np.nan
    for col in [c for c in df.columns if 'punishment_daesh_supporters' in c]:
        df[col] = df[col].apply(clean_score)

    # Convert all specified control/factor columns to numeric, coercing errors
    for col in (RECRUITMENT_VARS + OPTIONAL_CONTROLS):
        if col in df.columns:
            df[col] = pd.to_numeric(df[col], errors='coerce')

    print("Data preparation complete.")
    return df

# --- Data Transformation & Regression Worker ---
def process_specification(combo):
    
    # Functions needed by the worker
    def get_long_df(df, value_vars_map, new_dv_name, condition_col_name):
        value_vars = list(value_vars_map.keys())
        id_vars = [c for c in df.columns if c not in value_vars]
        df_long = pd.melt(df, id_vars=id_vars, value_vars=value_vars, var_name=f"{condition_col_name}_raw", value_name=new_dv_name)
        df_long[condition_col_name] = df_long[f"{condition_col_name}_raw"].map(value_vars_map)
        return df_long.drop(columns=[f"{condition_col_name}_raw"]).dropna(subset=[new_dv_name])

    def run_single_regression(df, dv, controls, cluster_col, model_type):
        all_predictors = list(set(RECRUITMENT_VARS + controls))
        cols_to_na_check = all_predictors + [dv, cluster_col]
        df_model = df.dropna(subset=[c for c in cols_to_na_check if c in df.columns]).copy()
        
        X_vars = [v for v in all_predictors if v in df_model.columns]
        if len(df_model) < len(X_vars) + 50: return None
        
        X = sm.add_constant(df_model[X_vars], has_constant='add')
        y = df_model[dv]

        try:
            if model_type == 'logit':
                model = sm.Logit(y, X).fit(disp=0, cov_type='cluster', cov_kwds={'groups': df_model[cluster_col]})
            elif model_type == 'ordered':
                model = OrderedModel(y, X.drop(columns='const'), distr='logit').fit(method='bfgs', disp=0, cov_type='cluster', cov_kwds={'groups': df_model[cluster_col]})
            else: return None
            return {var: model.pvalues.get(var) for var in RECRUITMENT_VARS if var in model.pvalues}
        except Exception:
            return None

    optional_controls = list(combo)
    spec_results = []
    
    regression_specs = {
        'Desire to Kill': ('like_to_kill', 'team', 'logit'),
        'Medical Aid': ('medical_aid', 'team', 'ordered'),
        'Should Punish': ('should_punish_binary', 'response_id', 'logit'),
        'Supports Execution': ('supports_execution', 'team', 'logit'),
    }

    for name, (dv, cluster, model) in regression_specs.items():
        df_spec = df_main.copy()
        current_controls = optional_controls
        
        # Data reshaping for specific models
        if name == 'Medical Aid':
            scenarios = {'help_other_peshmerga': 'Other Peshmerga', 'help_displaced_sunni': 'Displaced Sunni', 'help_sunni_collaborator': 'Sunni Collaborator', 'help_local_daesh': 'Local ISIS Fighter', 'help_foreign_daesh': 'Foreign ISIS Fighter'}
            df_spec = get_long_df(df_spec, scenarios, 'medical_aid', 'scenario')
            df_spec = pd.get_dummies(df_spec, columns=['scenario'], drop_first=True, dtype=float)
            current_controls += [c for c in df_spec.columns if c.startswith('scenario_')]
        elif name == 'Should Punish':
            punish_vars = {'should_punish_pesh': 'General_ingroup', 'should_punish_unit70': 'unit70', 'should_punish_unit80': 'unit80', 'should_punish_hashd': 'Outgroup'}
            df_spec = get_long_df(df_spec, punish_vars, 'should_punish_val', 'punish_type')
            df_spec['should_punish_binary'] = df_spec['should_punish_val'] - 1
            puk = [1, 6, 8]; kdp = [2, 4]
            def get_cond(r):
                if r['punish_type'] == 'General_ingroup': return 'General_ingroup'
                if r['punish_type'] == 'Outgroup': return 'Outgroup'
                if pd.isna(r['current_unit']): return None
                if r['current_unit'] in puk: return 'Own_party' if r['punish_type'] == 'unit70' else 'Other_party'
                if r['current_unit'] in kdp: return 'Own_party' if r['punish_type'] == 'unit80' else 'Other_party'
                return None
            df_spec['condition'] = df_spec.apply(get_cond, axis=1)
            df_spec.dropna(subset=['condition'], inplace=True)
            df_spec = pd.get_dummies(df_spec, columns=['condition'], drop_first=True, dtype=float)
            current_controls += [c for c in df_spec.columns if c.startswith('condition_')]
        elif name == 'Supports Execution':
            scenarios = {'punishment_daesh_supporters_no': 'Control', 'punishment_daesh_supporters_coerced': 'Coerced', 'punishment_daesh_supporters_atr': 'Atrocity', 'punishment_daesh_supporters_rep': 'Repressed'}
            df_spec = get_long_df(df_spec, scenarios, 'punishment_score', 'punishment_scenario')
            df_spec['supports_execution'] = (df_spec['punishment_score'] == 1).astype(float)
            df_spec = pd.get_dummies(df_spec, columns=['punishment_scenario'], drop_first=True, dtype=float)
            current_controls += [c for c in df_spec.columns if c.startswith('punishment_scenario_')]

        p_values = run_single_regression(df_spec, dv, current_controls, cluster, model)
        if p_values:
            for var, p_val in p_values.items():
                spec_results.append({'outcome': name, 'variable': var, 'pvalue': p_val})
    return spec_results

def plot_significance_summary(results_df):
    """Generates and saves bar charts summarizing significance."""
    print("\nCalculating and plotting significance percentages...")
    
    all_vars = RECRUITMENT_VARS
    summary = results_df.groupby(['outcome', 'variable'])['pvalue'].apply(lambda p: (p < 0.05).mean() * 100).unstack()
    
    print("\n--- Percentage of Specifications w/ Significant (p<0.05) Coefficient ---")
    print(summary.reindex(columns=all_vars).to_string(float_format="%.1f%%"))

    for outcome in summary.index:
        fig, ax = plt.subplots(figsize=(10, 8))
        plot_data = summary.loc[outcome].reindex(all_vars).dropna().sort_values(ascending=True)
        
        plot_data.plot(kind='barh', ax=ax, color='skyblue', edgecolor='black')
        ax.set_title(f"Robustness of Recruitment Factors on '{outcome}'", fontsize=16, pad=20)
        ax.set_xlabel("Share of Specifications where Coefficient is Significant (p < 0.05)", fontsize=12)
        ax.set_ylabel("")
        ax.xaxis.set_major_formatter(plt.FuncFormatter('{:.0f}%'.format))
        ax.grid(axis='x', linestyle='--', alpha=0.6)
        ax.set_xlim(0, 100)
        
        for i, (var_name, v) in enumerate(plot_data.items()):
            ax.text(v + 2, i, f"{v:.1f}%", va='center', fontsize=10, color='black')
        
        plt.tight_layout()
        output_path = os.path.join(FIGURES_DIR, f'recruitment_spec_curve_{outcome.replace(" ", "_").lower()}.png')
        plt.savefig(output_path, dpi=300)
        print(f"\nPlot saved to: {output_path}")
        plt.close(fig)

def init_globals(data):
    """Initialize global dataframe for worker processes."""
    global df_main
    df_main = data

def main():
    data = load_and_prepare_data()
    
    control_combinations = [list(c) for i in range(len(OPTIONAL_CONTROLS) + 1) for c in itertools.combinations(OPTIONAL_CONTROLS, i)]
    
    all_results = []
    num_specs = len(control_combinations)
    print(f"Generated {num_specs} specifications.")
    print(f"Starting {num_specs * 4} regressions across multiple processes (this will take a while)...")
    
    max_workers = max(1, os.cpu_count() - 1 if os.cpu_count() else 4)
    
    with ProcessPoolExecutor(max_workers=max_workers, initializer=init_globals, initargs=(data,)) as executor:
        futures = executor.map(process_specification, control_combinations)
        
        for result_list in tqdm(futures, total=num_specs):
            if result_list:
                all_results.extend(result_list)

    results_df = pd.DataFrame(all_results)
    if results_df.empty:
        print("\nNo results were generated from any specification. This might be due to all regressions failing (e.g., insufficient data after dropping NaNs).")
        return

    plot_significance_summary(results_df)

if __name__ == '__main__':
    main()