"""
Mediation Analysis for Essentialism and Belief Rigidity Effects

This script tests whether essentialist beliefs and/or belief rigidity (non-updating)
mediate the relationship between upstream predictors (rank, tribal identity, victimization)
and behavioral outcomes (medical aid willingness, desire to kill).

Implements:
1. Parallel mediation analysis (both mediators tested simultaneously)
2. Bootstrap confidence intervals for indirect effects
3. E-value sensitivity analysis for robustness to unmeasured confounding
"""

import pandas as pd
import numpy as np
import statsmodels.api as sm
from scipy import stats
import matplotlib.pyplot as plt
import matplotlib.patches as mpatches
from pathlib import Path
import warnings
import sys
import os

# Paths relative to this script (2 levels deep: Analyses_Production/03_Regressions/)
SCRIPT_DIR = os.path.dirname(os.path.abspath(__file__))
BASE_DIR = os.path.abspath(os.path.join(SCRIPT_DIR, '../..'))

sys.path.append(SCRIPT_DIR)
sys.path.append(os.path.join(BASE_DIR, 'Utilities'))

from survey_analysis import prepare_data
from utils import save_markdown_to_file

warnings.filterwarnings('ignore')

# Output directories
TABLES_DIR = Path(BASE_DIR) / 'tables'
FIGURES_DIR = Path(BASE_DIR) / 'figures'
TABLES_DIR.mkdir(exist_ok=True)
FIGURES_DIR.mkdir(exist_ok=True)


def bootstrap_indirect_effect(X, M, Y, covariates, n_bootstrap=5000, random_state=42):
    """
    Bootstrap the indirect effect X -> M -> Y with covariates.

    Returns:
        dict with indirect effect estimate, SE, CI, and p-value
    """
    np.random.seed(random_state)
    n = len(X)
    indirect_effects = []

    # Prepare data
    data = pd.DataFrame({
        'X': X.values if hasattr(X, 'values') else X,
        'M': M.values if hasattr(M, 'values') else M,
        'Y': Y.values if hasattr(Y, 'values') else Y
    })
    for col in covariates.columns:
        data[col] = covariates[col].values

    data = data.dropna()
    n = len(data)

    cov_cols = list(covariates.columns)

    for _ in range(n_bootstrap):
        # Resample with replacement
        idx = np.random.choice(n, size=n, replace=True)
        boot_data = data.iloc[idx]

        try:
            # Path a: X -> M (controlling for covariates)
            X_a = sm.add_constant(boot_data[['X'] + cov_cols])
            model_a = sm.OLS(boot_data['M'], X_a).fit()
            a = model_a.params['X']

            # Path b: M -> Y (controlling for X and covariates)
            X_b = sm.add_constant(boot_data[['X', 'M'] + cov_cols])
            model_b = sm.OLS(boot_data['Y'], X_b).fit()
            b = model_b.params['M']

            indirect_effects.append(a * b)
        except:
            continue

    indirect_effects = np.array(indirect_effects)

    # Calculate statistics
    point_estimate = np.mean(indirect_effects)
    se = np.std(indirect_effects)
    ci_lower = np.percentile(indirect_effects, 2.5)
    ci_upper = np.percentile(indirect_effects, 97.5)

    # P-value (proportion of bootstrap samples with opposite sign or zero)
    if point_estimate > 0:
        p_value = np.mean(indirect_effects <= 0) * 2
    else:
        p_value = np.mean(indirect_effects >= 0) * 2
    p_value = min(p_value, 1.0)

    return {
        'indirect_effect': point_estimate,
        'se': se,
        'ci_lower': ci_lower,
        'ci_upper': ci_upper,
        'p_value': p_value,
        'significant': (ci_lower > 0) or (ci_upper < 0)
    }


def run_mediation_analysis(df, predictor_name, predictor_col, outcome_name, outcome_col,
                           covariates_cols, n_bootstrap=5000):
    """
    Run parallel mediation analysis with two mediators:
    - M1: Essentialism Index (isis_evil_ideology_index)
    - M2: Belief Rigidity (same_sunni_support_q52_q53)
    """

    print(f"\n{'='*80}")
    print(f"PARALLEL MEDIATION: {predictor_name} -> [Essentialism + Rigidity] -> {outcome_name}")
    print(f"{'='*80}")

    # Prepare analysis data
    all_cols = [predictor_col, 'isis_evil_ideology_index', 'same_sunni_support_q52_q53',
                outcome_col] + covariates_cols
    analysis_df = df[all_cols].dropna()

    X = analysis_df[predictor_col]
    M1 = analysis_df['isis_evil_ideology_index']  # Essentialism
    M2 = analysis_df['same_sunni_support_q52_q53']  # Belief Rigidity
    Y = analysis_df[outcome_col]
    covariates = analysis_df[covariates_cols]

    print(f"Sample size: N = {len(analysis_df)}")

    results = {
        'predictor': predictor_name,
        'outcome': outcome_name,
        'n': len(analysis_df)
    }

    # ========================================================================
    # Step 1: Total effect (c path): X -> Y
    # ========================================================================
    X_total = sm.add_constant(pd.concat([X, covariates], axis=1))
    model_total = sm.OLS(Y, X_total).fit()
    c_total = model_total.params[predictor_col]
    c_total_p = model_total.pvalues[predictor_col]
    c_total_se = model_total.bse[predictor_col]

    print(f"\n--- Total Effect (c path): {predictor_name} -> {outcome_name} ---")
    print(f"  c = {c_total:.4f} (SE = {c_total_se:.4f}, p = {c_total_p:.4f})")

    results['c_total'] = c_total
    results['c_total_p'] = c_total_p
    results['c_total_se'] = c_total_se

    # ========================================================================
    # Step 2: Path a1: X -> M1 (Essentialism)
    # ========================================================================
    X_a1 = sm.add_constant(pd.concat([X, covariates], axis=1))
    model_a1 = sm.OLS(M1, X_a1).fit()
    a1 = model_a1.params[predictor_col]
    a1_p = model_a1.pvalues[predictor_col]
    a1_se = model_a1.bse[predictor_col]

    print(f"\n--- Path a1: {predictor_name} -> Essentialism ---")
    print(f"  a1 = {a1:.4f} (SE = {a1_se:.4f}, p = {a1_p:.4f})")

    results['a1'] = a1
    results['a1_p'] = a1_p
    results['a1_se'] = a1_se

    # ========================================================================
    # Step 3: Path a2: X -> M2 (Belief Rigidity)
    # ========================================================================
    X_a2 = sm.add_constant(pd.concat([X, covariates], axis=1))
    model_a2 = sm.OLS(M2, X_a2).fit()
    a2 = model_a2.params[predictor_col]
    a2_p = model_a2.pvalues[predictor_col]
    a2_se = model_a2.bse[predictor_col]

    print(f"\n--- Path a2: {predictor_name} -> Belief Rigidity ---")
    print(f"  a2 = {a2:.4f} (SE = {a2_se:.4f}, p = {a2_p:.4f})")

    results['a2'] = a2
    results['a2_p'] = a2_p
    results['a2_se'] = a2_se

    # ========================================================================
    # Step 4: Paths b1, b2, and c' (direct effect) in one model
    # ========================================================================
    X_full = sm.add_constant(pd.concat([X, M1, M2, covariates], axis=1))
    X_full = X_full.rename(columns={'isis_evil_ideology_index': 'M1_essentialism',
                                     'same_sunni_support_q52_q53': 'M2_rigidity'})
    model_full = sm.OLS(Y, X_full).fit()

    b1 = model_full.params['M1_essentialism']
    b1_p = model_full.pvalues['M1_essentialism']
    b1_se = model_full.bse['M1_essentialism']

    b2 = model_full.params['M2_rigidity']
    b2_p = model_full.pvalues['M2_rigidity']
    b2_se = model_full.bse['M2_rigidity']

    c_prime = model_full.params[predictor_col]
    c_prime_p = model_full.pvalues[predictor_col]
    c_prime_se = model_full.bse[predictor_col]

    print(f"\n--- Path b1: Essentialism -> {outcome_name} (controlling for {predictor_name}, Rigidity) ---")
    print(f"  b1 = {b1:.4f} (SE = {b1_se:.4f}, p = {b1_p:.4f})")

    print(f"\n--- Path b2: Belief Rigidity -> {outcome_name} (controlling for {predictor_name}, Essentialism) ---")
    print(f"  b2 = {b2:.4f} (SE = {b2_se:.4f}, p = {b2_p:.4f})")

    print(f"\n--- Direct Effect (c' path): {predictor_name} -> {outcome_name} (controlling for mediators) ---")
    print(f"  c' = {c_prime:.4f} (SE = {c_prime_se:.4f}, p = {c_prime_p:.4f})")

    results['b1'] = b1
    results['b1_p'] = b1_p
    results['b1_se'] = b1_se
    results['b2'] = b2
    results['b2_p'] = b2_p
    results['b2_se'] = b2_se
    results['c_prime'] = c_prime
    results['c_prime_p'] = c_prime_p
    results['c_prime_se'] = c_prime_se

    # ========================================================================
    # Step 5: Bootstrap indirect effects
    # ========================================================================
    print(f"\n--- Bootstrapping Indirect Effects ({n_bootstrap} iterations) ---")

    # Indirect effect through Essentialism (a1 * b1)
    boot_m1 = bootstrap_indirect_effect(X, M1, Y, covariates, n_bootstrap)
    results['indirect_m1'] = boot_m1['indirect_effect']
    results['indirect_m1_se'] = boot_m1['se']
    results['indirect_m1_ci_lower'] = boot_m1['ci_lower']
    results['indirect_m1_ci_upper'] = boot_m1['ci_upper']
    results['indirect_m1_p'] = boot_m1['p_value']
    results['indirect_m1_sig'] = boot_m1['significant']

    print(f"\n  Indirect Effect via Essentialism (a1*b1):")
    print(f"    Effect = {boot_m1['indirect_effect']:.4f} (SE = {boot_m1['se']:.4f})")
    print(f"    95% CI = [{boot_m1['ci_lower']:.4f}, {boot_m1['ci_upper']:.4f}]")
    print(f"    Significant: {'Yes' if boot_m1['significant'] else 'No'}")

    # Indirect effect through Belief Rigidity (a2 * b2)
    boot_m2 = bootstrap_indirect_effect(X, M2, Y, covariates, n_bootstrap)
    results['indirect_m2'] = boot_m2['indirect_effect']
    results['indirect_m2_se'] = boot_m2['se']
    results['indirect_m2_ci_lower'] = boot_m2['ci_lower']
    results['indirect_m2_ci_upper'] = boot_m2['ci_upper']
    results['indirect_m2_p'] = boot_m2['p_value']
    results['indirect_m2_sig'] = boot_m2['significant']

    print(f"\n  Indirect Effect via Belief Rigidity (a2*b2):")
    print(f"    Effect = {boot_m2['indirect_effect']:.4f} (SE = {boot_m2['se']:.4f})")
    print(f"    95% CI = [{boot_m2['ci_lower']:.4f}, {boot_m2['ci_upper']:.4f}]")
    print(f"    Significant: {'Yes' if boot_m2['significant'] else 'No'}")

    # Total indirect effect
    total_indirect = boot_m1['indirect_effect'] + boot_m2['indirect_effect']
    results['total_indirect'] = total_indirect

    print(f"\n  Total Indirect Effect (sum of both paths):")
    print(f"    Effect = {total_indirect:.4f}")

    # Proportion mediated
    if abs(c_total) > 0.001:
        prop_mediated = total_indirect / c_total
        results['proportion_mediated'] = prop_mediated
        print(f"\n  Proportion Mediated: {prop_mediated:.2%}")
    else:
        results['proportion_mediated'] = np.nan

    return results


def calculate_evalue(rr, lo=None, hi=None):
    """
    Calculate E-value for a given risk ratio (or odds ratio approximation).

    The E-value is the minimum strength of association that an unmeasured
    confounder would need to have with both the treatment and outcome
    to fully explain away the observed association.

    For continuous outcomes, we convert standardized coefficients to approximate RR.
    """
    if rr < 1:
        rr = 1 / rr  # E-value is symmetric

    e_value = rr + np.sqrt(rr * (rr - 1))

    result = {'e_value': e_value, 'rr': rr}

    if lo is not None and hi is not None:
        # E-value for confidence interval bound closest to null
        if lo > 1:
            rr_ci = lo
        elif hi < 1:
            rr_ci = 1 / hi
        else:
            rr_ci = 1  # CI includes null

        if rr_ci > 1:
            e_value_ci = rr_ci + np.sqrt(rr_ci * (rr_ci - 1))
        else:
            e_value_ci = 1

        result['e_value_ci'] = e_value_ci

    return result


def coefficient_to_rr(coef, sd_y):
    """
    Convert a regression coefficient to an approximate risk ratio.
    Uses the formula: RR ≈ exp(0.91 * coef / sd_y) for standardized effect.
    """
    # Standardized coefficient
    std_coef = coef / sd_y
    # Approximate RR (Chinn 2000 conversion)
    rr = np.exp(0.91 * abs(std_coef))
    return rr


def run_sensitivity_analysis(df, outcome_col, outcome_name):
    """
    Calculate E-values for the Essentialism -> Outcome and Rigidity -> Outcome relationships.
    """
    print(f"\n{'='*80}")
    print(f"SENSITIVITY ANALYSIS (E-VALUES): Mediator Effects on {outcome_name}")
    print(f"{'='*80}")

    # Prepare data
    cols = ['isis_evil_ideology_index', 'same_sunni_support_q52_q53', outcome_col,
            'age', 'education_level', 'rank_code', 'tribal_identity']
    analysis_df = df[cols].dropna()

    Y = analysis_df[outcome_col]
    sd_y = Y.std()

    # Fit model with both mediators
    X = sm.add_constant(analysis_df[['isis_evil_ideology_index', 'same_sunni_support_q52_q53',
                                      'age', 'education_level', 'rank_code', 'tribal_identity']])
    model = sm.OLS(Y, X).fit()

    results = []

    # E-value for Essentialism
    coef_m1 = model.params['isis_evil_ideology_index']
    se_m1 = model.bse['isis_evil_ideology_index']
    rr_m1 = coefficient_to_rr(coef_m1, sd_y)
    ci_lo_m1 = coefficient_to_rr(coef_m1 - 1.96*se_m1, sd_y)
    ci_hi_m1 = coefficient_to_rr(coef_m1 + 1.96*se_m1, sd_y)

    ev_m1 = calculate_evalue(rr_m1, ci_lo_m1, ci_hi_m1)

    print(f"\n--- Essentialism -> {outcome_name} ---")
    print(f"  Coefficient: {coef_m1:.4f} (SE = {se_m1:.4f})")
    print(f"  Approx. RR: {rr_m1:.2f}")
    print(f"  E-value (point estimate): {ev_m1['e_value']:.2f}")
    print(f"  E-value (CI bound): {ev_m1.get('e_value_ci', 'N/A'):.2f}" if 'e_value_ci' in ev_m1 else "")

    results.append({
        'mediator': 'Essentialism',
        'outcome': outcome_name,
        'coefficient': coef_m1,
        'se': se_m1,
        'approx_rr': rr_m1,
        'e_value': ev_m1['e_value'],
        'e_value_ci': ev_m1.get('e_value_ci', np.nan)
    })

    # E-value for Belief Rigidity
    coef_m2 = model.params['same_sunni_support_q52_q53']
    se_m2 = model.bse['same_sunni_support_q52_q53']
    rr_m2 = coefficient_to_rr(coef_m2, sd_y)
    ci_lo_m2 = coefficient_to_rr(coef_m2 - 1.96*se_m2, sd_y)
    ci_hi_m2 = coefficient_to_rr(coef_m2 + 1.96*se_m2, sd_y)

    ev_m2 = calculate_evalue(rr_m2, ci_lo_m2, ci_hi_m2)

    print(f"\n--- Belief Rigidity -> {outcome_name} ---")
    print(f"  Coefficient: {coef_m2:.4f} (SE = {se_m2:.4f})")
    print(f"  Approx. RR: {rr_m2:.2f}")
    print(f"  E-value (point estimate): {ev_m2['e_value']:.2f}")
    print(f"  E-value (CI bound): {ev_m2.get('e_value_ci', 'N/A'):.2f}" if 'e_value_ci' in ev_m2 else "")

    results.append({
        'mediator': 'Belief Rigidity',
        'outcome': outcome_name,
        'coefficient': coef_m2,
        'se': se_m2,
        'approx_rr': rr_m2,
        'e_value': ev_m2['e_value'],
        'e_value_ci': ev_m2.get('e_value_ci', np.nan)
    })

    print(f"\n  Interpretation: An unmeasured confounder would need to be associated")
    print(f"  with both the mediator and outcome by a factor of {ev_m1['e_value']:.2f} (Essentialism)")
    print(f"  or {ev_m2['e_value']:.2f} (Rigidity) to explain away the observed effect.")

    return results


def create_mediation_path_diagram(results_list):
    """Create a visualization of the mediation paths."""
    print("\nCreating mediation path diagram...")

    fig, axes = plt.subplots(2, 2, figsize=(14, 10))

    for idx, results in enumerate(results_list):
        ax = axes[idx // 2, idx % 2]

        predictor = results['predictor']
        outcome = results['outcome']

        # Draw boxes
        box_props = dict(boxstyle='round,pad=0.3', facecolor='lightblue', edgecolor='black')
        med_props = dict(boxstyle='round,pad=0.3', facecolor='lightyellow', edgecolor='black')

        # Positions
        x_pred, y_pred = 0.1, 0.5
        x_m1, y_m1 = 0.5, 0.8
        x_m2, y_m2 = 0.5, 0.2
        x_out, y_out = 0.9, 0.5

        # Draw boxes
        ax.text(x_pred, y_pred, predictor, ha='center', va='center', fontsize=10,
                bbox=box_props, transform=ax.transAxes)
        ax.text(x_m1, y_m1, 'Essentialism', ha='center', va='center', fontsize=9,
                bbox=med_props, transform=ax.transAxes)
        ax.text(x_m2, y_m2, 'Belief Rigidity', ha='center', va='center', fontsize=9,
                bbox=med_props, transform=ax.transAxes)
        ax.text(x_out, y_out, outcome, ha='center', va='center', fontsize=10,
                bbox=box_props, transform=ax.transAxes)

        # Draw arrows with coefficients
        # a1 path
        ax.annotate('', xy=(x_m1-0.12, y_m1-0.05), xytext=(x_pred+0.08, y_pred+0.05),
                   arrowprops=dict(arrowstyle='->', color='blue', lw=1.5),
                   transform=ax.transAxes)
        a1_sig = '*' if results['a1_p'] < 0.05 else ''
        ax.text(0.28, 0.72, f"a1={results['a1']:.3f}{a1_sig}", fontsize=8,
                transform=ax.transAxes, color='blue')

        # a2 path
        ax.annotate('', xy=(x_m2-0.12, y_m2+0.05), xytext=(x_pred+0.08, y_pred-0.05),
                   arrowprops=dict(arrowstyle='->', color='green', lw=1.5),
                   transform=ax.transAxes)
        a2_sig = '*' if results['a2_p'] < 0.05 else ''
        ax.text(0.28, 0.28, f"a2={results['a2']:.3f}{a2_sig}", fontsize=8,
                transform=ax.transAxes, color='green')

        # b1 path
        ax.annotate('', xy=(x_out-0.08, y_out+0.05), xytext=(x_m1+0.1, y_m1-0.05),
                   arrowprops=dict(arrowstyle='->', color='blue', lw=1.5),
                   transform=ax.transAxes)
        b1_sig = '*' if results['b1_p'] < 0.05 else ''
        ax.text(0.7, 0.72, f"b1={results['b1']:.3f}{b1_sig}", fontsize=8,
                transform=ax.transAxes, color='blue')

        # b2 path
        ax.annotate('', xy=(x_out-0.08, y_out-0.05), xytext=(x_m2+0.12, y_m2+0.05),
                   arrowprops=dict(arrowstyle='->', color='green', lw=1.5),
                   transform=ax.transAxes)
        b2_sig = '*' if results['b2_p'] < 0.05 else ''
        ax.text(0.7, 0.28, f"b2={results['b2']:.3f}{b2_sig}", fontsize=8,
                transform=ax.transAxes, color='green')

        # c' path (direct)
        ax.annotate('', xy=(x_out-0.08, y_out), xytext=(x_pred+0.08, y_pred),
                   arrowprops=dict(arrowstyle='->', color='red', lw=1.5, linestyle='--'),
                   transform=ax.transAxes)
        cp_sig = '*' if results['c_prime_p'] < 0.05 else ''
        ax.text(0.5, 0.45, f"c'={results['c_prime']:.3f}{cp_sig}", fontsize=8,
                transform=ax.transAxes, color='red', ha='center')

        # Indirect effects summary
        m1_sig = '**' if results['indirect_m1_sig'] else ''
        m2_sig = '**' if results['indirect_m2_sig'] else ''
        summary = (f"Indirect via M1: {results['indirect_m1']:.4f}{m1_sig}\n"
                  f"Indirect via M2: {results['indirect_m2']:.4f}{m2_sig}")
        ax.text(0.5, 0.02, summary, fontsize=8, ha='center', transform=ax.transAxes,
               bbox=dict(boxstyle='round', facecolor='white', alpha=0.8))

        ax.set_xlim(0, 1)
        ax.set_ylim(0, 1)
        ax.axis('off')
        ax.set_title(f"{predictor} → {outcome}", fontsize=11, fontweight='bold')

    plt.suptitle('Parallel Mediation Analysis\n(* p<0.05, ** bootstrap CI excludes 0)',
                fontsize=12, fontweight='bold')
    plt.tight_layout()
    plt.savefig(FIGURES_DIR / 'mediation_parallel_paths.png', dpi=300, bbox_inches='tight')
    plt.savefig(FIGURES_DIR / 'mediation_parallel_paths.pdf', bbox_inches='tight')
    plt.close()

    print(f"  ✓ Saved to {FIGURES_DIR / 'mediation_parallel_paths.png'}")


def save_results_tables(mediation_results, sensitivity_results):
    """Save results to markdown tables."""

    # Mediation results table
    md = "# Parallel Mediation Analysis Results\n\n"
    md += "## Summary of Indirect Effects\n\n"
    md += "| Path | Predictor | Outcome | Indirect (M1) | 95% CI | Indirect (M2) | 95% CI | Total Indirect | % Mediated |\n"
    md += "|:-----|:----------|:--------|:--------------|:-------|:--------------|:-------|:---------------|:-----------|\n"

    for r in mediation_results:
        m1_ci = f"[{r['indirect_m1_ci_lower']:.4f}, {r['indirect_m1_ci_upper']:.4f}]"
        m2_ci = f"[{r['indirect_m2_ci_lower']:.4f}, {r['indirect_m2_ci_upper']:.4f}]"
        m1_sig = "**" if r['indirect_m1_sig'] else ""
        m2_sig = "**" if r['indirect_m2_sig'] else ""
        prop = f"{r['proportion_mediated']:.1%}" if not np.isnan(r.get('proportion_mediated', np.nan)) else "N/A"

        md += f"| {r['predictor']}→{r['outcome'][:8]} | {r['predictor']} | {r['outcome']} | "
        md += f"{r['indirect_m1']:.4f}{m1_sig} | {m1_ci} | "
        md += f"{r['indirect_m2']:.4f}{m2_sig} | {m2_ci} | "
        md += f"{r['total_indirect']:.4f} | {prop} |\n"

    md += "\n**Note:** M1 = Essentialism Index, M2 = Belief Rigidity. ** indicates 95% bootstrap CI excludes zero.\n"

    md += "\n## Path Coefficients\n\n"
    md += "| Path | a1 (X→M1) | a2 (X→M2) | b1 (M1→Y) | b2 (M2→Y) | c' (Direct) | c (Total) |\n"
    md += "|:-----|:----------|:----------|:----------|:----------|:------------|:----------|\n"

    for r in mediation_results:
        a1_sig = "*" if r['a1_p'] < 0.05 else ""
        a2_sig = "*" if r['a2_p'] < 0.05 else ""
        b1_sig = "*" if r['b1_p'] < 0.05 else ""
        b2_sig = "*" if r['b2_p'] < 0.05 else ""
        cp_sig = "*" if r['c_prime_p'] < 0.05 else ""
        c_sig = "*" if r['c_total_p'] < 0.05 else ""

        md += f"| {r['predictor']}→{r['outcome'][:8]} | "
        md += f"{r['a1']:.3f}{a1_sig} | {r['a2']:.3f}{a2_sig} | "
        md += f"{r['b1']:.3f}{b1_sig} | {r['b2']:.3f}{b2_sig} | "
        md += f"{r['c_prime']:.3f}{cp_sig} | {r['c_total']:.3f}{c_sig} |\n"

    md += "\n**Note:** * p < 0.05\n"

    save_markdown_to_file(md, 'mediation_parallel_results.md')

    # Sensitivity analysis table
    md_sens = "# Sensitivity Analysis: E-Values\n\n"
    md_sens += "E-values represent the minimum strength of association an unmeasured confounder "
    md_sens += "would need with both the mediator and outcome to explain away the observed effect.\n\n"
    md_sens += "| Mediator | Outcome | Coefficient | Approx. RR | E-value (point) | E-value (CI) |\n"
    md_sens += "|:---------|:--------|:------------|:-----------|:----------------|:-------------|\n"

    for r in sensitivity_results:
        ev_ci = f"{r['e_value_ci']:.2f}" if not np.isnan(r['e_value_ci']) else "N/A"
        md_sens += f"| {r['mediator']} | {r['outcome']} | {r['coefficient']:.4f} | "
        md_sens += f"{r['approx_rr']:.2f} | {r['e_value']:.2f} | {ev_ci} |\n"

    md_sens += "\n**Interpretation:** Higher E-values indicate more robust findings. "
    md_sens += "An E-value of 2.0 means a confounder would need to double the risk of both "
    md_sens += "the mediator and outcome to explain away the effect.\n"

    save_markdown_to_file(md_sens, 'sensitivity_evalues.md')


def main():
    print("="*80)
    print("MEDIATION & SENSITIVITY ANALYSIS")
    print("Testing: Predictor -> [Essentialism + Belief Rigidity] -> Outcome")
    print("="*80)

    # Load data
    print("\nLoading and preparing data...")
    df = prepare_data()
    print(f"Loaded {len(df)} observations")

    # Define covariates (controls)
    covariates = ['age', 'education_level', 'material_disadvantage_index',
                  'party_member_flag', 'service_resid', 'coalition_trained_flag', 'early_contact']

    # Run mediation analyses
    mediation_results = []

    # 1. Rank -> Mediators -> Medical Aid
    results = run_mediation_analysis(
        df, 'Rank', 'rank_code',
        'Medical Aid', 'medical_aid',
        covariates, n_bootstrap=5000
    )
    mediation_results.append(results)

    # 2. Rank -> Mediators -> Desire to Kill
    results = run_mediation_analysis(
        df, 'Rank', 'rank_code',
        'Desire to Kill', 'like_to_kill',
        covariates, n_bootstrap=5000
    )
    mediation_results.append(results)

    # 3. Tribal Identity -> Mediators -> Medical Aid
    results = run_mediation_analysis(
        df, 'Tribal Identity', 'tribal_identity',
        'Medical Aid', 'medical_aid',
        covariates, n_bootstrap=5000
    )
    mediation_results.append(results)

    # 4. Tribal Identity -> Mediators -> Desire to Kill
    results = run_mediation_analysis(
        df, 'Tribal Identity', 'tribal_identity',
        'Desire to Kill', 'like_to_kill',
        covariates, n_bootstrap=5000
    )
    mediation_results.append(results)

    # Run sensitivity analysis
    sensitivity_results = []
    sensitivity_results.extend(run_sensitivity_analysis(df, 'medical_aid', 'Medical Aid'))
    sensitivity_results.extend(run_sensitivity_analysis(df, 'like_to_kill', 'Desire to Kill'))

    # Create visualizations
    create_mediation_path_diagram(mediation_results)

    # Save results
    save_results_tables(mediation_results, sensitivity_results)

    print("\n" + "="*80)
    print("ANALYSIS COMPLETE")
    print("="*80)
    print(f"\nOutputs saved to:")
    print(f"  - {TABLES_DIR / 'mediation_parallel_results.md'}")
    print(f"  - {TABLES_DIR / 'sensitivity_evalues.md'}")
    print(f"  - {FIGURES_DIR / 'mediation_parallel_paths.png'}")


if __name__ == '__main__':
    main()
