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
import random
from concurrent.futures import ProcessPoolExecutor, as_completed
import matplotlib.pyplot as plt
import seaborn as sns
from tqdm import tqdm

"""
Exhaustive Sensitivity Analysis: Tracking robustness of Psych Factors and Controls.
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
RESULTS_CSV = os.path.join(TABLES_DIR, 'sensitivity_results_combinatorial.csv')

MAX_WORKERS = 120
BATCH_SIZE = 500  # Number of models per task to reduce overhead

# --- Variable Definitions ---

PSYCH_FACTORS = [
    'isis_evil_ideology_index', 'outgroup_fixedness', 'early_contact', 
    'victim_benefits', 'IngroupIdentification'
]

RECRUITMENT_VARS = [
    'year_joined', 'knew_platoon_commander', 'platoon_commander_same_tribe',
    'brigade_commander_tribal_family', 'previous_unit_different',
    'where_joined', 'knew_platoon_members', 'who_introduced',
    'had_friends_before', 'joined_alone_or_group', 'feel_safer',
    'threats_if_not_join', 'brigade_commander_knows', 'provided_own_gun'
]

STANDARD_CONTROLS = [
    'age', 'education_level', 'material_disadvantage_index', 'party_member_flag',
    'rank_code', 'service_resid', 'coalition_trained_flag', 'tribal_identity'
]

VARYING_POOL = RECRUITMENT_VARS + STANDARD_CONTROLS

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

    for col in (PSYCH_FACTORS + VARYING_POOL):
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
    outcome, batch_controls = args
    df_use, fixed_controls = datasets[outcome]
    
    dv_map = {'Desire to Kill': 'like_to_kill', 'Medical Aid': 'medical_aid', 'Should Punish': 'should_punish_binary', 'Supports Execution': 'supports_execution'}
    cluster_map = {'Desire to Kill': 'team', 'Medical Aid': 'team', 'Should Punish': 'response_id', 'Supports Execution': 'team'}
    model_type = 'ordered' if outcome == 'Medical Aid' else 'logit'
    
    dv, cluster = dv_map[outcome], cluster_map[outcome]
    
    # Optimization: Drop missing data ONCE for the maximal set if possible, 
    # but here sets vary. We'll drop individually or find common ground.
    # To be safe and correct, we do it per spec, but we can try to minimize copies.
    
    batch_results = []
    
    for controls in batch_controls:
        predictors = PSYCH_FACTORS + list(controls) + fixed_controls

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
            
            # Store results
            for var in predictors:
                if var in model.params:
                    # We store tuple (outcome, variable, coef, pvalue, num_controls)
                    # num_controls is useful to see if robustness depends on complexity
                    batch_results.append((outcome, var, model.params[var], model.pvalues[var], len(controls)))
        except Exception as e:
            continue

    return batch_results, len(batch_controls)

def init_worker(prepped_datasets):
    global datasets
    datasets = prepped_datasets

def combinations_generator_stratified(pool, n_per_size=2300):
    """
    Generate stratified random sample of control combinations.

    Samples ~2300 combinations per control count (0 to 22) to get ~50K total.
    Ensures all complexity levels are tested.

    Args:
        pool: List of variables to combine
        n_per_size: Number of samples per control count (default 2300)

    Yields:
        tuple: Control variable combinations
    """
    random.seed(42)  # For reproducibility

    for r in range(len(pool) + 1):
        # Get all combinations of size r
        all_combos_r = list(itertools.combinations(pool, r))

        # Sample up to n_per_size (or all if fewer exist)
        sample_size = min(n_per_size, len(all_combos_r))
        sampled = random.sample(all_combos_r, sample_size)

        print(f"  Control size {r}: Sampling {sample_size} / {len(all_combos_r)} combinations")

        for combo in sampled:
            yield combo

def main():
    # DRY RUN MODE - Set to False for full run
    DRY_RUN = False  # Full 50K stratified analysis
    DRY_RUN_LIMIT = 1000

    prepare_all_datasets()
    outcomes = ['Desire to Kill', 'Medical Aid', 'Should Punish', 'Supports Execution']

    # Using stratified sampling: ~2300 specs per control size × 23 sizes ≈ 50K total
    # This is 10x more than the existing 5K analysis and ensures all complexity
    # levels are tested while being computationally feasible (~2-3 hours)
    
    # Create CSV file
    os.makedirs(TABLES_DIR, exist_ok=True)
    with open(RESULTS_CSV, 'w', newline='') as f:
        writer = csv.writer(f)
        writer.writerow(['outcome', 'variable', 'coef', 'pvalue', 'n_controls'])

    pool = VARYING_POOL
    # We'll batch combinations
    
    with ProcessPoolExecutor(max_workers=MAX_WORKERS, initializer=init_worker, initargs=(datasets,)) as executor:
        for outcome in outcomes:
            if DRY_RUN:
                print(f"\n*** DRY RUN MODE *** Starting test for: {outcome} (max {DRY_RUN_LIMIT} specs)")
            else:
                print(f"\nStarting Stratified Sampling for: {outcome}")

            # Create iterator for this outcome using stratified sampling
            combos = combinations_generator_stratified(pool, n_per_size=2300)

            # We need to chunk the iterator without consuming it all into memory
            batch = []
            futures = []

            # Estimate total for progress bar: ~2300 per size × 23 sizes ≈ 50K
            # (or DRY_RUN_LIMIT if in dry-run mode)
            estimated_total = DRY_RUN_LIMIT if DRY_RUN else 50000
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
                    
                    # Manage futures memory - process completed ones
                    # Ideally we don't let futures list grow to 4 million/BATCH_SIZE = 8000
                    if len(futures) > MAX_WORKERS * 2:
                        # Wait for some to finish
                        # This is a bit blocking, but keeps memory safe
                        done_futures = []
                        for f in as_completed(futures):
                            res, count = f.result()
                            if res:
                                with open(RESULTS_CSV, 'a', newline='') as f_csv:
                                    writer = csv.writer(f_csv)
                                    writer.writerows(res)
                            pbar.update(count)
                            done_futures.append(f)
                            # Break if we just wanted to clear the pipe a bit? 
                            # as_completed yields as they finish.
                            # We should probably clear all currently done.
                            # Actually, as_completed blocks until at least one is done.
                            # To keep pipeline full, we can return to filling batch.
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
        print("\nStratified Combinatorial Analysis Complete!")
    
    # Generate Summary Report
    print("Generating Summary Table...")
    try:
        df_res = pd.read_csv(RESULTS_CSV)
        target_vars = PSYCH_FACTORS + RECRUITMENT_VARS + STANDARD_CONTROLS
        summary = df_res[df_res['variable'].isin(target_vars)].groupby(['outcome', 'variable'])['pvalue'].apply(lambda x: (x < 0.05).mean() * 100).reset_index()
        summary.rename(columns={'pvalue': 'pct_significant'}, inplace=True)
        table_pivot = summary.pivot(index='variable', columns='outcome', values='pct_significant').reindex(target_vars)
        
        md_table = "# Robustness of Psychological Factors\n\n"
        md_table += f"Analysis based on stratified random sample of model specifications per outcome.\n"
        md_table += f"Each specification includes the 5 psychological factors plus a random subset of {len(pool)} context/control variables.\n\n"
        md_table += "### % of models where variable is significant (p < 0.05)\n\n"
        md_table += table_pivot.to_markdown(floatfmt=".1f")
        
        with open(os.path.join(TABLES_DIR, 'sensitivity_combinatorial_analysis.md'), 'w') as f:
            f.write(md_table)
        
        # Generate Plots
        print("Generating Distribution Plots...")
        plt.style.use('seaborn-v0_8-whitegrid')
        for outcome in outcomes:
            subset = df_res[(df_res['outcome'] == outcome) & (df_res['variable'].isin(PSYCH_FACTORS))].copy()
            if subset.empty: continue
            
            plt.figure(figsize=(12, 8))
            subset['variable'] = pd.Categorical(subset['variable'], categories=PSYCH_FACTORS, ordered=True)
            sns.boxplot(data=subset, y='variable', x='coef', showfliers=False, color='lightblue', width=0.5)
            plt.title(f'Psych Factor Stability: {outcome}\n(Stratified Combinatorial Analysis)', fontsize=15)
            plt.xlabel('Coefficient Value')
            plt.ylabel('')
            plt.axvline(0, color='red', linestyle='--', alpha=0.7)
            plt.tight_layout()
            safe_name = outcome.replace(' ', '_').lower()
            plt.savefig(os.path.join(FIGURES_DIR, f'sensitivity_combinatorial_{safe_name}.png'), dpi=300)
            plt.close()

    except Exception as e:
        print(f"Error generating summary: {e}")

if __name__ == '__main__':
    main()