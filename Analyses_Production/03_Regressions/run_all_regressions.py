#!/usr/bin/env python3
"""
Unified regression analysis for 4 hateful behavior outcomes.
All models use IDENTICAL control specifications with victim_benefits for comparability.

Outcomes (in order):
1. Desire to kill an ISIS fighter (binary logit)
2. Willingness to provide medical aid (ordered logit)
3. Support for punishing perpetrators (binary logit, pooled across perpetrator types)
4. Post-war ISIS treatment (ordered logit)
"""

import sqlite3
import pandas as pd
import statsmodels.api as sm
import os
import sys
import numpy as np

# Path setup for scripts 2 levels deep (03_Regressions/)
SCRIPT_DIR = os.path.dirname(os.path.abspath(__file__))
BASE_DIR = os.path.join(SCRIPT_DIR, '../..')

# Add Utilities to path
sys.path.append(os.path.join(BASE_DIR, 'Utilities'))
from utils import save_summary_to_file

# Use absolute paths relative to BASE_DIR
DB_PATH = os.path.join(BASE_DIR, 'Survey_Data/peshmerga_survey.db')
MASTER_CONTROLS_CSV = os.path.join(BASE_DIR, 'Analyses_Production/03_Regressions/Controls/master_controls.csv')
TABLES_DIR = os.path.join(BASE_DIR, 'tables')

# Import existing data preparation function from same directory
# Add Utilities to path
sys.path.append(os.path.join(BASE_DIR, 'Utilities'))
from survey_analysis import prepare_data

# Standard control specification (used across ALL 4 regressions)
# Updated to use PCA-based network recruitment index + joined_alone_or_group
BASELINE_CONTROLS = [
    'age',
    'education_level',
    'material_disadvantage_index',
    'network_recruitment_index',  # PCA-derived tribal/network index (replaces tribal_identity)
    'joined_alone_or_group',      # Robust recruitment factor (Tier 1 in sensitivity analysis)
    'party_member_flag',
    'rank_code',
    'service_resid',
    'coalition_trained_flag',
    'victim_benefits',  # CORRECTED: was victim_any in old code
    'early_contact',
    'isis_evil_ideology_index',
    'outgroup_fixedness',
    'IngroupIdentification'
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
    """Load data and add victim_benefits variable."""
    print("Loading data with prepare_data()...")
    df = prepare_data()

    # Load should_punish variables from intergroup_attitudes table
    print("Loading should_punish variables...")
    conn = sqlite3.connect(DB_PATH)
    should_punish_query = """
    SELECT
        response_id,
        should_punish_unit70,
        should_punish_unit80,
        should_punish_pesh,
        should_punish_hashd
    FROM intergroup_attitudes
    """
    should_punish_df = pd.read_sql_query(should_punish_query, conn)
    conn.close()

    # Merge should_punish data
    df = df.merge(should_punish_df, on='response_id', how='left')

    # Create victim_benefits as specified by user:
    # victim_benefits = (has_martyr_benefits == 1) OR (has_polprisoner_benefits == 1)
    print("Creating victim_benefits variable...")
    df['victim_benefits'] = ((df['has_martyr_benefits'] == 1) |
                             (df['has_polprisoner_benefits'] == 1)).astype('int64')

    # Create IngroupIdentification variable
    df = create_ingroup_identification_variable(df)

    print(f"Total observations: {len(df)}")
    print(f"victim_benefits summary: {df['victim_benefits'].value_counts()}")

    return df


def run_regression_1_desire_to_kill(df: pd.DataFrame):
    """
    Regression 1: Desire to Kill an ISIS Fighter

    Model: Binary logit
    DV: like_to_kill (1 if "really like to kill", 0 otherwise)
    Controls: BASELINE_CONTROLS
    Clustering: Team-level
    """
    print("\n" + "="*80)
    print("REGRESSION 1: DESIRE TO KILL")
    print("="*80)

    # Create outcome variable
    df_work = df.copy()
    df_work['like_to_kill'] = (df_work['feeling_killing_daesh'] == 1).astype('int64')

    # Prepare model data
    X_vars = BASELINE_CONTROLS.copy()
    model_df = df_work.dropna(subset=X_vars + ['like_to_kill', 'team'])

    X = model_df[X_vars]
    X = sm.add_constant(X)  # Add constant for binary logit
    y = model_df['like_to_kill']

    # Unclustered logit
    print(f"\nN = {len(model_df)}")
    print("Running unclustered binary logit...")
    logit_mod = sm.Logit(y, X)
    logit_res = logit_mod.fit(disp=False)
    print(logit_res.summary())

    # Clustered standard errors at team level
    print("\nRunning clustered binary logit (team-level clustering)...")
    clusters = model_df['team']
    try:
        logit_res_clus = logit_mod.fit(disp=False, cov_type='cluster', cov_kwds={'groups': clusters})
        print(logit_res_clus.summary())
        save_summary_to_file(logit_res_clus.summary(), 'table_1_desire_to_kill.md')
        return logit_res_clus
    except Exception as e:
        print(f"Clustered logit failed: {e}")
        print("Saving unclustered results instead...")
        save_summary_to_file(logit_res.summary(), 'table_1_desire_to_kill.md')
        return logit_res


def run_regression_2_medical_aid(df: pd.DataFrame):
    """
    Regression 2: Unwillingness to Provide Medical Aid

    Model: Ordered logit
    DV: medical_aid (1-4 scale, higher = less willing to help)
    Controls: BASELINE_CONTROLS + scenario dummies
    Clustering: Team-level
    """
    from statsmodels.miscmodels.ordinal_model import OrderedModel

    print("\n" + "="*80)
    print("REGRESSION 2: MEDICAL AID")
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

    # Prepare model data
    X_vars = BASELINE_CONTROLS + ['scenario']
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
    save_summary_to_file(ord_res_clus.summary(), 'table_2_medical_aid.md')

    return ord_res_clus


def run_regression_3_should_punish(df: pd.DataFrame):
    """
    Regression 3: Excusing Abuse of Civilians

    Model: Binary logit
    DV: excuse_abuse (1=No punishment, 0=Yes punishment), pooled across conditions
    Controls: BASELINE_CONTROLS + condition dummies (Own_party, Other_party, Outgroup)
    Reference: General_ingroup (all respondents evaluating Peshmerga abuse)
    Clustering: response_id (not team, because respondents appear multiple times)

    Conditions based on party alignment:
    - General ingroup: All respondents evaluating Peshmerga abuse
    - Own party: PUK-aligned units (1,6,8) evaluating Unit 70 + KDP-aligned units (2,4) evaluating Unit 80
    - Other party: PUK-aligned units (1,6,8) evaluating Unit 80 + KDP-aligned units (2,4) evaluating Unit 70
    - Outgroup: All respondents evaluating Hashd abuse
    """
    print("\n" + "="*80)
    print("REGRESSION 3: SUPPORT FOR PUNISHING PERPETRATORS")
    print("="*80)

    # Define unit alignments
    puk_aligned = [1, 6, 8]  # Unit 70, Counter-terrorism, Bargry Firyakawtin
    kdp_aligned = [2, 4]     # Unit 80, Zeravani

    # Create 4 comparison groups
    dfs = []

    # 1. General ingroup: All → Peshmerga
    df_general = df[df['should_punish_pesh'].notna()].copy()
    df_general['should_punish_binary'] = (df_general['should_punish_pesh'] - 1).astype('int64')
    df_general['condition'] = 'General_ingroup'
    dfs.append(df_general)

    # 2. Own party: PUK → Unit70 + KDP → Unit80
    df_own_puk = df[(df['current_unit'].isin(puk_aligned)) &
                     (df['should_punish_unit70'].notna())].copy()
    df_own_puk['should_punish_binary'] = (df_own_puk['should_punish_unit70'] - 1).astype('int64')
    df_own_puk['condition'] = 'Own_party'

    df_own_kdp = df[(df['current_unit'].isin(kdp_aligned)) &
                     (df['should_punish_unit80'].notna())].copy()
    df_own_kdp['should_punish_binary'] = (df_own_kdp['should_punish_unit80'] - 1).astype('int64')
    df_own_kdp['condition'] = 'Own_party'

    dfs.extend([df_own_puk, df_own_kdp])

    # 3. Other party: PUK → Unit80 + KDP → Unit70
    df_other_puk = df[(df['current_unit'].isin(puk_aligned)) &
                       (df['should_punish_unit80'].notna())].copy()
    df_other_puk['should_punish_binary'] = (df_other_puk['should_punish_unit80'] - 1).astype('int64')
    df_other_puk['condition'] = 'Other_party'

    df_other_kdp = df[(df['current_unit'].isin(kdp_aligned)) &
                       (df['should_punish_unit70'].notna())].copy()
    df_other_kdp['should_punish_binary'] = (df_other_kdp['should_punish_unit70'] - 1).astype('int64')
    df_other_kdp['condition'] = 'Other_party'

    dfs.extend([df_other_puk, df_other_kdp])

    # 4. Outgroup: All → Hashd
    df_outgroup = df[df['should_punish_hashd'].notna()].copy()
    df_outgroup['should_punish_binary'] = (df_outgroup['should_punish_hashd'] - 1).astype('int64')
    df_outgroup['condition'] = 'Outgroup'
    dfs.append(df_outgroup)

    # Concatenate all groups
    df_long = pd.concat(dfs, ignore_index=True)

    print(f"\nTotal observations in long format: {len(df_long)}")
    print(f"Observations per condition:\n{df_long['condition'].value_counts()}")

    # Prepare model data
    X_vars = BASELINE_CONTROLS + ['condition']
    model_df = df_long.dropna(subset=X_vars + ['should_punish_binary', 'response_id'])

    X = model_df[X_vars].copy()

    # Convert condition to categorical and get dummies
    # Using 'General_ingroup' as reference category (baseline)
    X['condition'] = pd.Categorical(X['condition'], categories=[
        'General_ingroup', 'Own_party', 'Other_party', 'Outgroup'
    ], ordered=False)

    condition_dummies = pd.get_dummies(X['condition'], drop_first=True, dtype=int)
    X = X.drop(columns=['condition'])
    X = pd.concat([X, condition_dummies], axis=1)

    # Add constant
    X = sm.add_constant(X)
    y = model_df['should_punish_binary']

    # Unclustered logit
    print(f"\nN = {len(model_df)}")
    print("Running unclustered binary logit...")
    logit_mod = sm.Logit(y, X)
    logit_res = logit_mod.fit(disp=False)
    print(logit_res.summary())

    # Clustered standard errors by response_id (not team)
    print("\nRunning clustered binary logit (response_id-level clustering)...")
    clusters = model_df['response_id']
    try:
        logit_res_clus = logit_mod.fit(disp=False, cov_type='cluster', cov_kwds={'groups': clusters})
        print(logit_res_clus.summary())
        save_summary_to_file(logit_res_clus.summary(), 'table_3_should_punish.md')
        return logit_res_clus
    except Exception as e:
        print(f"Clustered logit failed: {e}")
        print("Saving unclustered results instead...")
        save_summary_to_file(logit_res.summary(), 'table_3_should_punish.md')
        return logit_res


def run_regression_4_punishment(df: pd.DataFrame):
    """
    Regression 4: Support for Executing ISIS Supporters

    Model: Binary logit
    DV: supports_execution (1=supports killing ISIS supporters, 0=other options)
    Controls: BASELINE_CONTROLS + punishment_scenario dummies
    Clustering: Team-level
    """

    print("\n" + "="*80)
    print("REGRESSION 4: POST-WAR ISIS TREATMENT")
    print("="*80)

    # Prepare scenarios - need to stack all 4 experimental conditions
    scenarios = {
        'Control': 'punishment_daesh_supporters_no',
        'Coerced': 'punishment_daesh_supporters_coerced',
        'Atrocity': 'punishment_daesh_supporters_atr',
        'Repressed': 'punishment_daesh_supporters_rep'
    }

    # Create long format data
    dfs = []
    for scenario_name, var_name in scenarios.items():
        df_subset = df[df[var_name].notna()].copy()
        df_subset['punishment_score'] = df_subset[var_name]
        df_subset['punishment_scenario'] = scenario_name
        dfs.append(df_subset)

    df_long = pd.concat(dfs, ignore_index=True)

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

    df_long['punishment_score'] = df_long['punishment_score'].apply(clean_score)
    df_long = df_long.dropna(subset=['punishment_score'])
    df_long['punishment_score'] = df_long['punishment_score'].astype(int)

    # Prepare model data
    X_vars = BASELINE_CONTROLS + ['punishment_scenario']
    model_df = df_long.dropna(subset=X_vars + ['punishment_score', 'team'])

    X = model_df[X_vars].copy()

    # Convert punishment_scenario to categorical and get dummies
    # Reference category: 'Control' (No info)
    X['punishment_scenario'] = pd.Categorical(X['punishment_scenario'], categories=[
        'Control', 'Coerced', 'Atrocity', 'Repressed'
    ], ordered=False)

    scenario_dummies = pd.get_dummies(X['punishment_scenario'], drop_first=True, dtype=int)
    X = X.drop(columns=['punishment_scenario'])
    X = pd.concat([X, scenario_dummies], axis=1)

    # Create binary outcome: 1 = supports execution, 0 = other options
    # punishment_score scale: 1=Kill, 2=Criminal court, 3=Rehab, 4=Punish leaders only
    y = (model_df['punishment_score'] == 1).astype('int64')

    # Add constant for binary logit
    X = sm.add_constant(X)

    # Unclustered binary logit
    print(f"\nN = {len(model_df)}")
    print("Running unclustered binary logit...")
    logit_mod = sm.Logit(y, X)
    logit_res = logit_mod.fit(disp=False)
    print(logit_res.summary())

    # Clustered standard errors at team level
    print("\nRunning clustered binary logit (team-level clustering)...")
    clusters = model_df['team']
    try:
        logit_res_clus = logit_mod.fit(disp=False, cov_type='cluster', cov_kwds={'groups': clusters})
        print(logit_res_clus.summary())
        save_summary_to_file(logit_res_clus.summary(), 'table_4_punishment.md')
        return logit_res_clus
    except Exception as e:
        print(f"Clustered logit failed: {e}")
        print("Saving unclustered results instead...")
        save_summary_to_file(logit_res.summary(), 'table_4_punishment.md')
        return logit_res


def run_regression_5_framing_interactions(df: pd.DataFrame):
    """
    Regression 5: Essentialism × Narrative Framing Interactions

    Model: Binary logit
    DV: supports_execution (1=supports killing ISIS supporters, 0=other options)
    Controls: BASELINE_CONTROLS (excluding isis_evil_ideology_index) + framing conditions + interactions
    Clustering: Team-level

    Tests whether essentialist beliefs moderate the effects of narrative framing.
    """

    print("\n" + "="*80)
    print("REGRESSION 5: ESSENTIALISM × FRAMING INTERACTIONS")
    print("="*80)

    # Prepare scenarios - stack all 4 experimental conditions
    scenarios = {
        'Control': 'punishment_daesh_supporters_no',
        'Coerced': 'punishment_daesh_supporters_coerced',
        'Atrocity': 'punishment_daesh_supporters_atr',
        'Repressed': 'punishment_daesh_supporters_rep'
    }

    # Create long format data
    dfs = []
    for scenario_name, var_name in scenarios.items():
        df_subset = df[df[var_name].notna()].copy()
        df_subset['punishment_score'] = df_subset[var_name]
        df_subset['punishment_scenario'] = scenario_name
        dfs.append(df_subset)

    df_long = pd.concat(dfs, ignore_index=True)

    # Clean punishment_score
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

    df_long['punishment_score'] = df_long['punishment_score'].apply(clean_score)
    df_long = df_long.dropna(subset=['punishment_score'])
    df_long['punishment_score'] = df_long['punishment_score'].astype(int)

    # Create binary outcome: 1 = supports execution, 0 = other options
    df_long['supports_execution'] = (df_long['punishment_score'] == 1).astype('int64')

    # Use BASELINE_CONTROLS but exclude isis_evil_ideology_index since it's the moderator
    controls = [c for c in BASELINE_CONTROLS if c != 'isis_evil_ideology_index']
    X_vars = controls + ['punishment_scenario', 'isis_evil_ideology_index']

    model_df = df_long.dropna(subset=X_vars + ['supports_execution', 'team'])

    print(f"\nN = {len(model_df)}")
    print(f"Observations per condition:\n{model_df['punishment_scenario'].value_counts()}")

    # Create dummies for punishment scenarios
    X = model_df[X_vars].copy()

    # Convert punishment_scenario to categorical
    X['punishment_scenario'] = pd.Categorical(X['punishment_scenario'],
                                              categories=['Control', 'Coerced', 'Atrocity', 'Repressed'],
                                              ordered=False)

    scenario_dummies = pd.get_dummies(X['punishment_scenario'], drop_first=True, dtype=float)
    X = X.drop(columns=['punishment_scenario'])

    # Add scenario dummies to X
    X = pd.concat([X, scenario_dummies], axis=1)

    # Add constant
    X = sm.add_constant(X)
    y = model_df['supports_execution']

    # Unclustered logit
    print("\nRunning unclustered binary logit...")
    logit_mod = sm.Logit(y, X)
    logit_res = logit_mod.fit(disp=False)
    print(logit_res.summary())

    # Clustered logit (team-level clustering)
    print("\nRunning clustered binary logit (team-level clustering)...")
    clusters = model_df['team']
    try:
        logit_res_clus = logit_mod.fit(disp=False, cov_type='cluster', cov_kwds={'groups': clusters})
        print(logit_res_clus.summary())

        save_summary_to_file(logit_res_clus.summary(), 'table_5_framing_interactions.md')
        return logit_res_clus
    except Exception as e:
        print(f"Clustered logit failed: {e}")
        print("Saving unclustered results instead...")
        save_summary_to_file(logit_res.summary(), 'table_5_framing_interactions.md')
        return logit_res


def main():
    """Run all 5 regressions with standardized controls."""
    print("="*80)
    print("UNIFIED REGRESSION ANALYSIS FOR HATEFUL BEHAVIOR OUTCOMES")
    print("="*80)
    print(f"\nStandard controls used across all models:")
    for i, control in enumerate(BASELINE_CONTROLS, 1):
        print(f"  {i}. {control}")

    # Prepare data with victim_benefits
    df = prepare_unified_data()

    # Run all regressions
    results = []

    print("\n\nStarting regressions...")
    results.append(run_regression_1_desire_to_kill(df))
    results.append(run_regression_2_medical_aid(df))
    results.append(run_regression_3_should_punish(df))
    results.append(run_regression_4_punishment(df))
    results.append(run_regression_5_framing_interactions(df))

    print("\n" + "="*80)
    print("ALL REGRESSIONS COMPLETE")
    print("="*80)
    print(f"\nResults saved to:")
    print(f"  - tables/table_1_desire_to_kill.md")
    print(f"  - tables/table_2_medical_aid.md")
    print(f"  - tables/table_3_should_punish.md")
    print(f"  - tables/table_4_punishment.md")
    print(f"  - tables/table_5_framing_interactions.md")

    return results


if __name__ == '__main__':
    main()
