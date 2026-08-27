import pandas as pd
import statsmodels.api as sm
import numpy as np
import os
import sys

# Path setup for scripts 2 levels deep (03_Regressions/)
SCRIPT_DIR = os.path.dirname(os.path.abspath(__file__))
BASE_DIR = os.path.join(SCRIPT_DIR, '../..')

# Import from same directory
# Add Utilities to path
sys.path.append(os.path.join(BASE_DIR, 'Utilities'))
from survey_analysis import prepare_data

# Add Utilities to path
sys.path.append(os.path.join(BASE_DIR, 'Utilities'))
from utils import save_summary_to_file

def run_belief_models(df):
    # Define controls
    controls = [
        'age',
        'education_level',
        'material_disadvantage_index',
        'tribal_identity',
        'party_member_flag',
        'rank_code',
        'service_resid',
        'coalition_trained_flag',
        'victim_any',
        'early_contact'
    ]

    # ------------------------------------------------------------------------
    # Model 1: Predict Essentialism Index (OLS)
    # ------------------------------------------------------------------------
    print("\n" + "="*80)
    print("MODEL 1: PREDICTORS OF ESSENTIALISM INDEX (OLS)")
    print("="*80)

    # Drop NAs for this model
    df_ols = df.dropna(subset=controls + ['isis_evil_ideology_index', 'team']).copy()

    X = df_ols[controls]
    X = sm.add_constant(X)
    y = df_ols['isis_evil_ideology_index']
    clusters = df_ols['team']

    print(f"N = {len(df_ols)}")

    # Fit OLS with clustered standard errors at team level
    model_ols = sm.OLS(y, X)
    results_ols = model_ols.fit(cov_type='cluster', cov_kwds={'groups': clusters})
    print(results_ols.summary())
    save_summary_to_file(results_ols.summary(), 'table_4_essentialism_index.md')

    # ------------------------------------------------------------------------
    # Model 2: Predict Always_All_Arabs (Logit)
    # ------------------------------------------------------------------------
    print("\n" + "="*80)
    print("MODEL 2: PREDICTORS OF OUTGROUP_FIXEDNESS (LOGIT)")
    print("Dependent Variable: outgroup_fixedness (1 = >75% support 2014 AND now, 0 = Otherwise)")
    print("="*80)

    # Drop NAs for this model
    df_logit = df.dropna(subset=controls + ['outgroup_fixedness', 'team']).copy()

    X_logit = df_logit[controls]
    X_logit = sm.add_constant(X_logit)
    y_logit = df_logit['outgroup_fixedness']
    clusters_logit = df_logit['team']

    print(f"N = {len(df_logit)}")
    print(f"Value Counts of DV:\n{y_logit.value_counts()}")

    # Fit Logit with clustered standard errors at team level
    model_logit = sm.Logit(y_logit, X_logit)
    results_logit = model_logit.fit(cov_type='cluster', cov_kwds={'groups': clusters_logit})
    print(results_logit.summary())
    save_summary_to_file(results_logit.summary(), 'table_5_outgroup_fixedness.md')

if __name__ == "__main__":
    print("Loading and preparing data...")
    df = prepare_data()
    run_belief_models(df)
