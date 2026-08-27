#!/usr/bin/env python3
import os
import sys
import itertools
import csv

# MUST SET THESE BEFORE ANY OTHER IMPORTS
os.environ["OMP_NUM_THREADS"] = "1"
os.environ["MKL_NUM_THREADS"] = "1"
os.environ["OPENBLAS_NUM_THREADS"] = "1"
os.environ["VECLIB_MAXIMUM_THREADS"] = "1"
os.environ["NUMEXPR_NUM_THREADS"] = "1"

import sqlite3
import pandas as pd
import statsmodels.api as sm
from statsmodels.miscmodels.ordinal_model import OrderedModel
import numpy as np
from concurrent.futures import ProcessPoolExecutor, as_completed
import matplotlib.pyplot as plt
import seaborn as sns
from tqdm import tqdm

"""
Exhaustive Sensitivity Analysis: Robustness of Recruitment Factors across specifications.

This script inverts the analysis from psych_factors_recruitment_combinatorial.py:
- FIXED in all models: 14 recruitment variables
- VARIED across models: 13 control variables (5 psychological + 8 standard)
- Total specifications: 8,192 per outcome (exhaustive enumeration of 2^13 combinations)

Output: For each recruitment variable and outcome, reports % of specifications
where the variable is statistically significant (p < 0.05).
"""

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
TABLES_DIR = os.path.join(BASE_DIR, 'tables')
RESULTS_CSV = os.path.join(TABLES_DIR, 'sensitivity_recruitment_combinatorial.csv')

MAX_WORKERS = 120
BATCH_SIZE = 500  # Number of models per task to reduce overhead

# --- Variable Definitions ---

# Fixed predictors (included in EVERY model)
RECRUITMENT_VARS = [
    'year_joined', 'knew_platoon_commander', 'platoon_commander_same_tribe',
    'brigade_commander_tribal_family', 'previous_unit_different',
    'where_joined', 'knew_platoon_members', 'who_introduced',
    'had_friends_before', 'joined_alone_or_group', 'feel_safer',
    'threats_if_not_join', 'brigade_commander_knows', 'provided_own_gun'
]

# Variables to test across specifications
PSYCH_FACTORS = [
    'isis_evil_ideology_index', 'outgroup_fixedness', 'early_contact',
    'victim_benefits', 'IngroupIdentification'
]

STANDARD_CONTROLS = [
    'age', 'education_level', 'material_disadvantage_index', 'party_member_flag',
    'rank_code', 'service_resid', 'coalition_trained_flag', 'tribal_identity'
]

# Pool of variables to combine (5 + 8 = 13 variables)
VARYING_POOL = PSYCH_FACTORS + STANDARD_CONTROLS

# Global storage for pre-prepped data
datasets = {}

def load_and_prepare_base():
    df = pd.read_csv(MASTER_CONTROLS_CSV)
    with sqlite3.connect(DB_PATH) as con:
        recruitment_df = pd.read_sql_query(f"SELECT response_id, {', '.join(RECRUITMENT_VARS)} FROM unit_recruitment", con)
        intergroup_df = pd.read_sql_query('SELECT * FROM intergroup_attitudes', con)
        training_df = pd.read_sql_query('SELECT response_id, feeling_killing_daesh, motivation_in_combat FROM training_combat', con)
        background_df = pd.read_sql_query('SELECT response_id, governorate_grew_up FROM background', con)
        metadata_df = pd.read_sql_query('SELECT response_id, team FROM survey_metadata', con)

    for d in [recruitment_df, intergroup_df, training_df, background_df, metadata_df]:
        cols_to_use = d.columns.difference(df.columns).tolist()
        df = pd.merge(df, d[['response_id'] + cols_to_use], on='response_id', how='left')

    df['victim_benefits'] = ((df['has_martyr_benefits'] == 1) | (df['has_polprisoner_benefits'] == 1)).astype(float)

    def parse_reasons(value):
        if pd.isna(value) or str(value).strip() == '': return []
        return [r.strip() for r in str(value).split(',') if r.strip()]
    evil_codes = {'1', '2', '8', '10'}
    reasons = df['why_arabs_joined_daesh'].apply(parse_reasons)
    total_reasons = reasons.apply(len).replace(0, np.nan)
    df['isis_evil_ideology_index'] = reasons.apply(lambda r: sum(1 for c in r if c in evil_codes)) / total_reasons
    df['early_contact'] = (~df['governorate_grew_up'].isin([1, 2, 3])).astype(float)

    def has_code_7(value):
        if pd.isna(value): return np.nan
        codes = [code.strip() for code in str(value).split(',')]
        return 1 if '7' in codes else 0
    df['IngroupIdentification'] = df['motivation_in_combat'].apply(has_code_7)
    df['outgroup_fixedness'] = np.where(df['sunni_support_2014'].notna() & df['sunni_support_now'].notna(), ((df['sunni_support_2014'] == 1) & (df['sunni_support_now'] == 1)).astype(float), np.nan)
    df['like_to_kill'] = (df['feeling_killing_daesh'] == 1).astype(float)

    def clean_score(val):
        if pd.isna(val): return np.nan
        try: return float(str(val).split(',')[0].strip())
        except: return np.nan
    for col in [c for c in df.columns if 'punishment_daesh_supporters' in c]:
        df[col] = df[col].apply(clean_score)

    for col in (RECRUITMENT_VARS + PSYCH_FACTORS + STANDARD_CONTROLS):
        if col in df.columns:
            df[col] = pd.to_numeric(df[col], errors='coerce')
    return df

def get_long_df(df, value_vars_map, new_dv_name, condition_col_name):
    value_vars = list(value_vars_map.keys())
    id_vars = [c for c in df.columns if c not in value_vars]
    df_long = pd.melt(df, id_vars=id_vars, value_vars=value_vars, var_name=f"{condition_col_name}_raw", value_name=new_dv_name)
    df_long[condition_col_name] = df_long[f"{condition_col_name}_raw"].map(value_vars_map)
    return df_long.drop(columns=[f"{condition_col_name}_raw"]).dropna(subset=[new_dv_name])

def prepare_all_datasets():
    base = load_and_prepare_base()

    # 1. Desire to Kill
    datasets['Desire to Kill'] = (base.copy(), [])

    # 2. Medical Aid
    scenarios = {'help_other_peshmerga': 'Other Peshmerga', 'help_displaced_sunni': 'Displaced Sunni', 'help_sunni_collaborator': 'Sunni Collaborator', 'help_local_daesh': 'Local ISIS Fighter', 'help_foreign_daesh': 'Foreign ISIS Fighter'}
    df_med = get_long_df(base.copy(), scenarios, 'medical_aid', 'scenario')
    df_med = pd.get_dummies(df_med, columns=['scenario'], drop_first=True, dtype=float)
    datasets['Medical Aid'] = (df_med, [c for c in df_med.columns if c.startswith('scenario_')])

    # 3. Should Punish
    punish_vars = {'should_punish_pesh': 'General_ingroup', 'should_punish_unit70': 'unit70', 'should_punish_unit80': 'unit80', 'should_punish_hashd': 'Outgroup'}
    df_pun = get_long_df(base.copy(), punish_vars, 'should_punish_val', 'punish_type')
    df_pun['should_punish_binary'] = df_pun['should_punish_val'] - 1
    puk, kdp = [1, 6, 8], [2, 4]
    def get_cond(r):
        if r['punish_type'] == 'General_ingroup': return 'General_ingroup'
        if r['punish_type'] == 'Outgroup': return 'Outgroup'
        if pd.isna(r['current_unit']): return None
        if r['current_unit'] in puk: return 'Own_party' if r['punish_type'] == 'unit70' else 'Other_party'
        if r['current_unit'] in kdp: return 'Own_party' if r['punish_type'] == 'unit80' else 'Other_party'
        return None
    df_pun['condition'] = df_pun.apply(get_cond, axis=1)
    df_pun.dropna(subset=['condition'], inplace=True)
    df_pun = pd.get_dummies(df_pun, columns=['condition'], drop_first=True, dtype=float)
    datasets['Should Punish'] = (df_pun, [c for c in df_pun.columns if c.startswith('condition_')])

    # 4. Supports Execution
    scenarios_exec = {'punishment_daesh_supporters_no': 'Control', 'punishment_daesh_supporters_coerced': 'Coerced', 'punishment_daesh_supporters_atr': 'Atrocity', 'punishment_daesh_supporters_rep': 'Repressed'}
    df_exec = get_long_df(base.copy(), scenarios_exec, 'punishment_score', 'punishment_scenario')
    df_exec['supports_execution'] = (df_exec['punishment_score'] == 1).astype(float)
    df_exec = pd.get_dummies(df_exec, columns=['punishment_scenario'], drop_first=True, dtype=float)
    datasets['Supports Execution'] = (df_exec, [c for c in df_exec.columns if c.startswith('punishment_scenario_')])

def run_batch(args):
    # Lazy load data in each worker to avoid serialization overhead
    global datasets
    if not datasets:
        prepare_all_datasets()

    outcome, batch_controls = args
    df_use, fixed_controls = datasets[outcome]

    dv_map = {'Desire to Kill': 'like_to_kill', 'Medical Aid': 'medical_aid', 'Should Punish': 'should_punish_binary', 'Supports Execution': 'supports_execution'}
    cluster_map = {'Desire to Kill': 'team', 'Medical Aid': 'team', 'Should Punish': 'response_id', 'Supports Execution': 'team'}
    model_type = 'ordered' if outcome == 'Medical Aid' else 'logit'

    dv, cluster = dv_map[outcome], cluster_map[outcome]

    batch_results = []

    for controls in batch_controls:
        predictors = RECRUITMENT_VARS + list(controls) + fixed_controls

        # Fast subset - check column availability first
        cols_needed = predictors + [dv, cluster]
        cols_available = [c for c in cols_needed if c in df_use.columns]
        if len(cols_available) != len(cols_needed):
            continue
        df_reg = df_use[cols_available].dropna()

        if len(df_reg) < len(predictors) + 50:
            continue

        X = sm.add_constant(df_reg[predictors], has_constant='add')
        y = df_reg[dv]
        groups = df_reg[cluster]

        try:
            if model_type == 'logit':
                # Increase iteration limit to improve convergence
                model = sm.Logit(y, X).fit(disp=0, cov_type='cluster', cov_kwds={'groups': groups}, maxiter=200)
            else:
                model = OrderedModel(y, X.drop(columns='const'), distr='logit').fit(method='bfgs', disp=0, cov_type='cluster', cov_kwds={'groups': groups}, maxiter=200)

            # Store results for all predictors
            for var in predictors:
                if var in model.params:
                    batch_results.append((outcome, var, model.params[var], model.pvalues[var], len(controls)))
        except Exception as e:
            continue

    return batch_results, len(batch_controls)

def combinations_generator_exhaustive(pool):
    """
    Generate ALL control combinations exhaustively.

    With 13 variables in the pool (5 psychological + 8 standard controls),
    this yields exactly 2^13 = 8,192 unique specifications.

    Args:
        pool: List of 13 variables to combine

    Yields:
        tuple: Control variable combinations (sizes 0 to 13)
    """
    for r in range(len(pool) + 1):
        combos_at_r = list(itertools.combinations(pool, r))
        print(f"  Control size {r}: {len(combos_at_r)} combinations")

        for combo in combos_at_r:
            yield combo

def main():
    # DRY RUN MODE - Set to False for full run
    DRY_RUN = False  # Full exhaustive analysis (8,192 specs/outcome)
    DRY_RUN_LIMIT = 500

    # Don't prepare datasets here - each worker will load its own copy
    outcomes = ['Desire to Kill', 'Medical Aid', 'Should Punish', 'Supports Execution']

    # Create CSV file
    os.makedirs(TABLES_DIR, exist_ok=True)
    with open(RESULTS_CSV, 'w', newline='') as f:
        writer = csv.writer(f)
        writer.writerow(['outcome', 'variable', 'coef', 'pvalue', 'n_controls'])

    pool = VARYING_POOL

    # Each worker will load its own data - no initializer needed (avoids serialization overhead)
    with ProcessPoolExecutor(max_workers=MAX_WORKERS) as executor:
        for outcome in outcomes:
            if DRY_RUN:
                print(f"\n*** DRY RUN MODE *** Starting test for: {outcome} (max {DRY_RUN_LIMIT} specs)")
            else:
                print(f"\nStarting Exhaustive Analysis for: {outcome} (8,192 specifications)")

            # Create iterator for this outcome using exhaustive enumeration
            combos = combinations_generator_exhaustive(pool)

            # We need to chunk the iterator without consuming it all into memory
            batch = []
            futures = []

            # Exact total: 2^13 = 8,192
            estimated_total = DRY_RUN_LIMIT if DRY_RUN else 8192
            pbar = tqdm(total=estimated_total, desc=f"Progress {outcome}", unit="specs", mininterval=1.0)

            spec_count = 0
            for combo in combos:
                # Dry-run limit check
                if DRY_RUN and spec_count >= DRY_RUN_LIMIT:
                    print(f"\n*** DRY RUN COMPLETE for {outcome}: Processed {spec_count} specs ***")
                    break

                spec_count += 1
                batch.append(combo)
                if len(batch) >= BATCH_SIZE:
                    futures.append(executor.submit(run_batch, (outcome, batch)))
                    batch = []

                    # Manage futures memory
                    if len(futures) > MAX_WORKERS * 2:
                        done_futures = []
                        for f in as_completed(futures):
                            res, count = f.result()
                            if res:
                                with open(RESULTS_CSV, 'a', newline='') as f_csv:
                                    writer = csv.writer(f_csv)
                                    writer.writerows(res)
                            pbar.update(count)
                            done_futures.append(f)
                            if len(futures) - len(done_futures) < MAX_WORKERS:
                                break

                        # Remove done futures
                        for df in done_futures:
                            futures.remove(df)

            # Submit final partial batch
            if batch:
                futures.append(executor.submit(run_batch, (outcome, batch)))

            # Process remaining
            for f in as_completed(futures):
                res, count = f.result()
                if res:
                    with open(RESULTS_CSV, 'a', newline='') as f_csv:
                        writer = csv.writer(f_csv)
                        writer.writerows(res)
                pbar.update(count)

            pbar.close()

    if DRY_RUN:
        print(f"\n*** DRY RUN COMPLETE: Processed {DRY_RUN_LIMIT} specs per outcome ***")
        print("Review outputs in tables/ and figures/ to validate before full run.")
        print("To run full analysis: Set DRY_RUN = False in main()")
    else:
        print("\nExhaustive Combinatorial Analysis Complete!")
        print(f"Tested all 8,192 specifications per outcome (32,768 total models)")

    # Generate Summary Report
    print("Generating Summary Table...")
    try:
        df_res = pd.read_csv(RESULTS_CSV)

        # Focus on recruitment variables
        summary = df_res[df_res['variable'].isin(RECRUITMENT_VARS)].groupby(['outcome', 'variable'])['pvalue'].apply(lambda x: (x < 0.05).mean() * 100).reset_index()
        summary.rename(columns={'pvalue': 'pct_significant'}, inplace=True)
        table_pivot = summary.pivot(index='variable', columns='outcome', values='pct_significant').reindex(RECRUITMENT_VARS)

        md_table = "# Robustness of Recruitment Factors\n\n"
        md_table += f"Exhaustive analysis of all 8,192 model specifications per outcome.\n"
        md_table += f"Each specification includes the 14 recruitment variables plus a unique subset of {len(pool)} control variables.\n\n"
        md_table += "### % of models where recruitment variable is significant (p < 0.05)\n\n"
        md_table += table_pivot.to_markdown(floatfmt=".1f")

        with open(os.path.join(TABLES_DIR, 'recruitment_combinatorial_analysis.md'), 'w') as f:
            f.write(md_table)

        # Generate Plots
        print("Generating Distribution Plots...")
        plt.style.use('seaborn-v0_8-whitegrid')

        # Split recruitment variables for better visualization
        RECRUITMENT_VARS_GROUP1 = RECRUITMENT_VARS[:7]
        RECRUITMENT_VARS_GROUP2 = RECRUITMENT_VARS[7:]

        for outcome in outcomes:
            subset = df_res[(df_res['outcome'] == outcome) &
                            (df_res['variable'].isin(RECRUITMENT_VARS))].copy()
            if subset.empty:
                continue

            # Create two-panel figure
            fig, (ax1, ax2) = plt.subplots(1, 2, figsize=(16, 8))

            # Left panel: First 7 recruitment variables
            subset1 = subset[subset['variable'].isin(RECRUITMENT_VARS_GROUP1)]
            subset1['variable'] = pd.Categorical(subset1['variable'],
                                                 categories=RECRUITMENT_VARS_GROUP1,
                                                 ordered=True)
            sns.boxplot(data=subset1, y='variable', x='coef', ax=ax1,
                        showfliers=False, color='lightblue', width=0.5)
            ax1.axvline(0, color='red', linestyle='--', alpha=0.7)
            ax1.set_xlabel('Coefficient Value')
            ax1.set_ylabel('')
            ax1.set_title('Recruitment Factors (1/2)')

            # Right panel: Last 7 recruitment variables
            subset2 = subset[subset['variable'].isin(RECRUITMENT_VARS_GROUP2)]
            subset2['variable'] = pd.Categorical(subset2['variable'],
                                                 categories=RECRUITMENT_VARS_GROUP2,
                                                 ordered=True)
            sns.boxplot(data=subset2, y='variable', x='coef', ax=ax2,
                        showfliers=False, color='lightcoral', width=0.5)
            ax2.axvline(0, color='red', linestyle='--', alpha=0.7)
            ax2.set_xlabel('Coefficient Value')
            ax2.set_ylabel('')
            ax2.set_title('Recruitment Factors (2/2)')

            # Overall title
            fig.suptitle(f'Recruitment Factor Stability: {outcome}\n(Exhaustive Combinatorial Analysis - 8,192 specs)',
                         fontsize=16, y=1.02)

            plt.tight_layout()
            safe_name = outcome.replace(' ', '_').lower()
            plt.savefig(os.path.join(FIGURES_DIR, f'recruitment_combinatorial_{safe_name}.png'),
                        dpi=300, bbox_inches='tight')
            plt.close()

    except Exception as e:
        print(f"Error generating summary: {e}")

if __name__ == '__main__':
    main()
