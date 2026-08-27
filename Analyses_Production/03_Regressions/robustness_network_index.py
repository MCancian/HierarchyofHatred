#!/usr/bin/env python3
"""
Robustness Check: Network Recruitment Index vs. Original Specification

Compares three model specifications:
1. Original: tribal_identity only
2. New (Primary): network_recruitment_index + joined_alone_or_group
3. Full: network_recruitment_index + joined_alone_or_group + all 7 component variables

Tests whether psychological factor coefficients remain stable across specifications.
"""

import os
import sys
import sqlite3
import pandas as pd
import numpy as np
import statsmodels.api as sm
from statsmodels.miscmodels.ordinal_model import OrderedModel

# Setup paths
SCRIPT_DIR = os.path.dirname(os.path.abspath(__file__))
BASE_DIR = os.path.join(SCRIPT_DIR, '../..')
DB_PATH = os.path.join(BASE_DIR, 'Survey_Data/peshmerga_survey.db')
MASTER_CONTROLS_CSV = os.path.join(BASE_DIR, 'Analyses_Production/03_Regressions/Controls/master_controls.csv')
TABLES_DIR = os.path.join(BASE_DIR, 'tables')

# Import data preparation from run_all_regressions
sys.path.insert(0, SCRIPT_DIR)
from run_all_regressions import prepare_unified_data

# Define specifications
PSYCH_FACTORS = [
    'isis_evil_ideology_index',
    'outgroup_fixedness',
    'early_contact',
    'victim_benefits',
    'IngroupIdentification'
]

STANDARD_CONTROLS = [
    'age',
    'education_level',
    'material_disadvantage_index',
    'party_member_flag',
    'rank_code',
    'service_resid',
    'coalition_trained_flag'
]

NETWORK_COMPONENTS = [
    'tribal_identity',
    'platoon_commander_same_tribe',
    'knew_platoon_commander',
    'knew_platoon_members',
    'had_friends_before',
    'brigade_commander_knows',
    'family_any_in_unit'
]

# Three specifications to compare
SPEC_1_ORIGINAL = STANDARD_CONTROLS + ['tribal_identity'] + PSYCH_FACTORS

SPEC_2_NEW = STANDARD_CONTROLS + ['network_recruitment_index', 'joined_alone_or_group'] + PSYCH_FACTORS

SPEC_3_FULL = (STANDARD_CONTROLS + ['network_recruitment_index', 'joined_alone_or_group'] +
               NETWORK_COMPONENTS + PSYCH_FACTORS)


def load_data():
    """Load data using prepare_unified_data from run_all_regressions."""
    # Use the same data prep function as the main regressions
    df = prepare_unified_data()

    # Create outcome
    df['like_to_kill'] = (df['feeling_killing_daesh'] == 1).astype(float)

    return df


def run_comparison(df, outcome='like_to_kill', cluster='team'):
    """
    Run three model specifications and compare results.

    Parameters:
    - df: DataFrame with all variables
    - outcome: Binary outcome variable
    - cluster: Clustering variable
    """

    results = []

    for spec_name, spec_vars in [
        ('Original (tribal_identity)', SPEC_1_ORIGINAL),
        ('New (network_recruitment_index)', SPEC_2_NEW)
    ]:

        print(f"\nRunning: {spec_name}")
        print(f"Variables: {len(spec_vars)}")

        # Prepare data
        cols_needed = spec_vars + [outcome, cluster]
        df_reg = df[[c for c in cols_needed if c in df.columns]].dropna()

        if len(df_reg) < len(spec_vars) + 50:
            print(f"  Insufficient data (N={len(df_reg)})")
            continue

        print(f"  N = {len(df_reg)}")

        # Run regression
        X = sm.add_constant(df_reg[spec_vars])
        y = df_reg[outcome]
        groups = df_reg[cluster]

        try:
            model = sm.Logit(y, X).fit(
                disp=0,
                cov_type='cluster',
                cov_kwds={'groups': groups},
                maxiter=200
            )

            # Extract psychological factor coefficients
            for var in PSYCH_FACTORS:
                if var in model.params:
                    results.append({
                        'specification': spec_name,
                        'variable': var,
                        'coef': model.params[var],
                        'se': model.bse[var],
                        'pvalue': model.pvalues[var],
                        'n_obs': len(df_reg),
                        'aic': model.aic,
                        'bic': model.bic
                    })

            print(f"  AIC: {model.aic:.1f}, BIC: {model.bic:.1f}")

        except Exception as e:
            print(f"  Error: {e}")

    return pd.DataFrame(results)


def main():
    print("="*80)
    print("ROBUSTNESS CHECK: Network Recruitment Index")
    print("="*80)
    print("\nComparing two specifications:")
    print("  1. Original: tribal_identity")
    print("  2. New: network_recruitment_index + joined_alone_or_group")

    # Load data
    print("\nLoading data...")
    df = load_data()

    # Run comparison
    results_df = run_comparison(df)

    if results_df.empty:
        print("\nNo results generated. Check data availability.")
        return

    # Create comparison table
    print("\n" + "="*80)
    print("RESULTS: Psychological Factor Coefficients")
    print("="*80)

    # Pivot to wide format
    comparison = results_df.pivot(
        index='variable',
        columns='specification',
        values=['coef', 'pvalue']
    )

    # Print coefficients
    print("\n### Coefficients")
    print(comparison['coef'].to_string(float_format=lambda x: f"{x:+.4f}"))

    print("\n### P-values")
    print(comparison['pvalue'].to_string(float_format=lambda x: f"{x:.4f}"))

    # Calculate % change from original to new
    print("\n### % Change (Original → New)")
    if 'Original (tribal_identity)' in comparison['coef'].columns and \
       'New (network_recruitment_index)' in comparison['coef'].columns:
        pct_change = (
            (comparison['coef']['New (network_recruitment_index)'] -
             comparison['coef']['Original (tribal_identity)']) /
            comparison['coef']['Original (tribal_identity)'].abs() * 100
        )
        print(pct_change.to_string(float_format=lambda x: f"{x:+.1f}%"))

        # Check stability (within ±20%)
        print("\n### Stability Check (±20% threshold)")
        stable = pct_change.abs() <= 20
        for var in stable.index:
            status = "✓ STABLE" if stable[var] else "⚠ LARGE CHANGE"
            print(f"  {var:30s}: {status}")

    # Model fit comparison
    print("\n### Model Fit (First spec only)")
    fit_df = results_df.drop_duplicates(subset=['specification'])[['specification', 'n_obs', 'aic', 'bic']]
    print(fit_df.to_string(index=False))

    # Save results
    output_path = os.path.join(TABLES_DIR, 'robustness_network_index.csv')
    results_df.to_csv(output_path, index=False)
    print(f"\n✓ Saved detailed results: {output_path}")

    # Create markdown summary
    md = "# Robustness Check: Network Recruitment Index\n\n"
    md += "Comparison of two model specifications testing stability of psychological factor coefficients.\n\n"
    md += "## Specifications\n\n"
    md += "1. **Original**: `tribal_identity` only\n"
    md += "2. **New (Primary)**: `network_recruitment_index` + `joined_alone_or_group`\n\n"
    md += "## Psychological Factor Coefficients\n\n"
    md += comparison['coef'].to_markdown(floatfmt="+.4f") + "\n\n"
    md += "## P-values\n\n"
    md += comparison['pvalue'].to_markdown(floatfmt=".4f") + "\n\n"

    if 'Original (tribal_identity)' in comparison['coef'].columns:
        md += "## % Change (Original → New)\n\n"
        md += pct_change.to_markdown(floatfmt="+.1f") + "%\n\n"
        md += "## Stability Assessment\n\n"
        md += "Coefficients within ±20% are considered stable:\n\n"
        for var in stable.index:
            status = "✓ STABLE" if stable[var] else "⚠ LARGE CHANGE"
            md += f"- **{var}**: {status} ({pct_change[var]:+.1f}%)\n"

    md += "\n## Model Fit\n\n"
    md += fit_df.to_markdown(index=False) + "\n"

    md_path = os.path.join(TABLES_DIR, 'robustness_network_index.md')
    with open(md_path, 'w') as f:
        f.write(md)
    print(f"✓ Saved markdown summary: {md_path}")


if __name__ == '__main__':
    main()
