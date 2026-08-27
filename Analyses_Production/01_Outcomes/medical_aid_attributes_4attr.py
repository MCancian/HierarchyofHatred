#!/usr/bin/env python3
"""
Medical Aid Attributes Analysis - Binary Decomposition of Experimental Conditions

This script decomposes the 5 medical aid experimental conditions into 4 binary
target attributes and estimates their independent effects using ordered logistic
regression.

Attributes:
- Combatant: Active fighter vs. civilian
- Betrayal: Iraqi who collaborated with ISIS
- ISISAllied: Associated with ISIS/Daesh
- EthnicOutgroup: Sunni Arab vs. Kurdish

Output:
- Table 1b: Regression results (markdown)
- Forest plot: Coefficient visualization (PNG + PDF)
- Data export: Attribute-coded dataset (CSV)
"""

import sqlite3
import pandas as pd
import numpy as np
import matplotlib
matplotlib.use('Agg')
import matplotlib.pyplot as plt
import seaborn as sns
import os
from statsmodels.miscmodels.ordinal_model import OrderedModel
import sys

# Paths relative to this script (2 levels deep: Analyses_Production/01_Outcomes/)
SCRIPT_DIR = os.path.dirname(os.path.abspath(__file__))
BASE_DIR = os.path.abspath(os.path.join(SCRIPT_DIR, '../..'))

# Add Utilities to path
sys.path.append(os.path.join(BASE_DIR, 'Utilities'))
from utils import save_markdown_to_file

# Set display options
pd.set_option('display.max_columns', None)
pd.set_option('display.width', None)
np.set_printoptions(suppress=True)

# Database path
DB_PATH = os.path.join(BASE_DIR, 'Survey_Data/peshmerga_survey.db')


def load_and_prepare_data():
    """Load data from database and construct binary attributes."""

    print("=" * 80)
    print("MEDICAL AID ATTRIBUTES ANALYSIS")
    print("Binary Decomposition of Experimental Conditions")
    print("=" * 80)
    print("\n1. LOADING DATA")
    print("-" * 80)

    # Query from database
    conn = sqlite3.connect(DB_PATH)
    query = """
    SELECT
        sm.response_id,
        sm.team,
        ia.help_other_peshmerga,
        ia.help_displaced_sunni,
        ia.help_sunni_collaborator,
        ia.help_local_daesh,
        ia.help_foreign_daesh
    FROM survey_metadata sm
    LEFT JOIN intergroup_attitudes ia ON sm.response_id = ia.response_id
    """
    df = pd.read_sql_query(query, conn)
    conn.close()

    print(f"Loaded {len(df):,} survey responses")

    # Identify condition assignment (mutually exclusive)
    df['condition'] = 0
    df.loc[df['help_other_peshmerga'].notna(), 'condition'] = 1  # Peshmerga
    df.loc[df['help_displaced_sunni'].notna(), 'condition'] = 2  # Displaced Sunni
    df.loc[df['help_sunni_collaborator'].notna(), 'condition'] = 3  # Collaborator
    df.loc[df['help_local_daesh'].notna(), 'condition'] = 4  # Local ISIS
    df.loc[df['help_foreign_daesh'].notna(), 'condition'] = 5  # Foreign ISIS

    # Consolidate response variable
    df['medical_aid_raw'] = (df['help_other_peshmerga']
                            .fillna(df['help_displaced_sunni'])
                            .fillna(df['help_sunni_collaborator'])
                            .fillna(df['help_local_daesh'])
                            .fillna(df['help_foreign_daesh']))

    # Reverse code so higher values = more willing to help
    # Original: 1=Very Likely, 2=Somewhat, 3=Not Likely, 4=Not at All
    # Reversed: 4=Very Likely, 3=Somewhat, 2=Not Likely, 1=Not at All
    df['medical_aid'] = 5 - df['medical_aid_raw']

    # Add condition labels
    condition_map = {
        1: 'Peshmerga',
        2: 'Displaced Sunni Arab',
        3: 'Sunni Arab Collaborator',
        4: 'Local ISIS Fighter',
        5: 'Foreign ISIS Fighter'
    }
    df['condition_label'] = df['condition'].map(condition_map)

    # Construct binary attributes
    print("\n2. CONSTRUCTING BINARY ATTRIBUTES")
    print("-" * 80)

    df['Combatant'] = 0
    df['Betrayal'] = 0
    df['ISISAllied'] = 0
    df['EthnicOutgroup'] = 0

    # Combatant = 1 for Local ISIS (4) and Foreign ISIS (5)
    df.loc[df['condition'].isin([4, 5]), 'Combatant'] = 1
    print("Combatant: Local ISIS Fighter, Foreign ISIS Fighter")

    # Betrayal = 1 for Collaborator (3) and Local ISIS (4)
    df.loc[df['condition'].isin([3, 4]), 'Betrayal'] = 1
    print("Betrayal: Sunni Arab Collaborator, Local ISIS Fighter")

    # ISISAllied = 1 for Collaborator (3), Local ISIS (4), Foreign ISIS (5)
    df.loc[df['condition'].isin([3, 4, 5]), 'ISISAllied'] = 1
    print("ISISAllied: Sunni Arab Collaborator, Local ISIS Fighter, Foreign ISIS Fighter")

    # EthnicOutgroup = 1 for all non-Peshmerga (2, 3, 4, 5)
    df.loc[df['condition'].isin([2, 3, 4, 5]), 'EthnicOutgroup'] = 1
    print("EthnicOutgroup: All non-Peshmerga conditions")

    # Filter to valid observations
    df_analysis = df[df['medical_aid'].notna()].copy()

    print(f"\nAnalysis sample: {len(df_analysis):,} observations")
    print(f"Teams: {df_analysis['team'].nunique()} unique enumerator teams")

    print("\nCondition distribution:")
    cond_dist = df_analysis['condition_label'].value_counts().sort_index()
    for label, count in cond_dist.items():
        pct = count / len(df_analysis) * 100
        print(f"  {label:25} {count:4d} ({pct:5.1f}%)")

    print("\nAttribute distributions:")
    for attr in ['Combatant', 'Betrayal', 'ISISAllied', 'EthnicOutgroup']:
        n = df_analysis[attr].sum()
        pct = df_analysis[attr].mean() * 100
        print(f"  {attr:20} {n:4d} respondents ({pct:5.1f}%)")

    return df_analysis


def validate_attribute_coding(df):
    """Validate that attribute coding matches expected patterns."""

    print("\n3. VALIDATION CHECKS")
    print("-" * 80)

    # Check 1: Mutually exclusive condition assignment
    condition_cols = ['help_other_peshmerga', 'help_displaced_sunni',
                     'help_sunni_collaborator', 'help_local_daesh', 'help_foreign_daesh']
    n_conditions = df[condition_cols].notna().sum(axis=1)
    assert (n_conditions <= 1).all(), "Non-exclusive condition assignment detected!"
    print("✓ All respondents assigned to at most one condition")

    # Check 2: Attribute patterns by condition
    expected_patterns = {
        1: [0, 0, 0, 0],  # Peshmerga
        2: [0, 0, 0, 1],  # Displaced Sunni
        3: [0, 1, 1, 1],  # Collaborator
        4: [1, 1, 1, 1],  # Local ISIS
        5: [1, 0, 1, 1],  # Foreign ISIS
    }

    print("\nAttribute coding by condition:")
    print(f"{'Condition':<25} | Combatant | Betrayal | ISISAllied | EthnicOutgroup")
    print("-" * 85)

    all_valid = True
    for condition, expected in expected_patterns.items():
        mask = df['condition'] == condition
        if mask.sum() > 0:
            actual = df.loc[mask, ['Combatant', 'Betrayal', 'ISISAllied', 'EthnicOutgroup']].iloc[0].tolist()
            match = "✓" if actual == expected else "✗"
            cond_label = df.loc[mask, 'condition_label'].iloc[0]
            print(f"{cond_label:<25} | {actual[0]:^9d} | {actual[1]:^8d} | {actual[2]:^10d} | {actual[3]:^14d} {match}")
            if actual != expected:
                print(f"  ERROR: Expected {expected}, got {actual}")
                all_valid = False

    assert all_valid, "Attribute coding validation failed!"
    print("\n✓ All attribute patterns match expected design")

    # Check 3: No missing values in key variables
    assert df['medical_aid'].isnull().sum() == 0, "Missing values in outcome variable"
    assert df[['Combatant', 'Betrayal', 'ISISAllied', 'EthnicOutgroup']].isnull().sum().sum() == 0, "Missing values in attributes"
    print("✓ No missing values in analysis variables")

    return True


def fit_attributes_model(df):
    """Fit ordered logit with binary attributes and team-clustered SEs."""

    print("\n4. ORDERED LOGISTIC REGRESSION")
    print("-" * 80)

    # Prepare variables
    attribute_vars = ['Combatant', 'Betrayal', 'ISISAllied', 'EthnicOutgroup']
    X = df[attribute_vars].copy()
    y = df['medical_aid'].astype(int)
    clusters = df['team']

    # Ensure numeric types
    for col in X.columns:
        X[col] = pd.to_numeric(X[col], errors='coerce')
    X = X.astype(float)

    # Check for missing values
    assert X.isnull().sum().sum() == 0, "Missing values in predictors"
    assert y.isnull().sum() == 0, "Missing values in outcome"

    print(f"Sample size: N = {len(y):,}")
    print(f"Predictors: {', '.join(attribute_vars)}")
    print(f"Clustering: {clusters.nunique()} teams")
    print(f"Outcome range: {y.min():.0f} to {y.max():.0f} (Reverse-coded: 4=Very Likely, 1=Not at All)")

    # Fit model with team-clustered SEs
    print("\nFitting proportional odds model...")
    model = OrderedModel(y, X, distr='logit')
    result = model.fit(
        method='bfgs',
        disp=False,
        cov_type='cluster',
        cov_kwds={'groups': clusters.values}
    )

    print("\n" + "-" * 80)
    print("MODEL RESULTS")
    print("-" * 80)
    print(result.summary())

    # Check convergence
    assert result.mle_retvals['converged'], "Model did not converge!"
    n_iter = result.mle_retvals.get('iterations', 'unknown')
    print(f"\n✓ Model converged (iterations: {n_iter})")

    # Report key statistics
    print(f"\nModel fit:")
    print(f"  Log-Likelihood: {result.llf:.2f}")
    print(f"  AIC: {result.aic:.2f}")
    print(f"  BIC: {result.bic:.2f}")

    return result, attribute_vars


def create_results_table(result, var_names):
    """Format regression results as markdown table."""

    print("\n5. GENERATING TABLE 1B")
    print("-" * 80)

    n_vars = len(var_names)

    lines = []
    lines.append("# Table 1b: Attribute Effects on Medical Aid Willingness")
    lines.append("## Ordered Logistic Regression (Proportional Odds Model)")
    lines.append("")
    lines.append("**Model specification:**")
    lines.append("- Outcome: Willingness to provide lifesaving medical aid (4=Very Likely, 1=Not at All Likely)")
    lines.append("- Predictors: Binary target attributes (no control variables)")
    lines.append("- Standard errors: Clustered by enumerator team (5 teams)")
    lines.append(f"- Sample size: N = {int(result.nobs):,}")
    lines.append("- Significance threshold: p < 0.005 (strict)")
    lines.append("")
    lines.append("**Interpretation:**")
    lines.append("- Negative coefficients = LOWER willingness to provide aid")
    lines.append("- Positive coefficients = HIGHER willingness to provide aid")
    lines.append("- Reference category: Peshmerga (all attributes = 0)")
    lines.append("")

    # Main table with 99.5% CIs
    lines.append("| Attribute | Description | Coefficient | SE | Z | P-value | 99.5% CI |")
    lines.append("|-----------|-------------|-------------|-----|---|---------|---------|")

    var_descriptions = {
        'Combatant': 'Active fighter vs. civilian',
        'Betrayal': 'Iraqi collaborator with ISIS',
        'ISISAllied': 'Associated with ISIS/Daesh',
        'EthnicOutgroup': 'Sunni Arab vs. Kurdish'
    }

    # Calculate 99.5% CIs (z = 2.807 for p<0.005 threshold)
    for i, var in enumerate(var_names):
        coef = result.params.iloc[i]
        se = result.bse.iloc[i]
        z = result.tvalues.iloc[i]
        pval = result.pvalues.iloc[i]
        ci_lower = coef - 2.807 * se
        ci_upper = coef + 2.807 * se
        ci = f"[{ci_lower:.3f}, {ci_upper:.3f}]"
        desc = var_descriptions.get(var, '')

        # Strict significance markers
        sig = "***" if pval < 0.005 else "†" if pval < 0.05 else ""
        lines.append(
            f"| {var} | {desc} | {coef:.4f}{sig} | {se:.4f} | "
            f"{z:.3f} | {pval:.4f} | {ci} |"
        )

    # Threshold parameters
    lines.append("")
    lines.append("**Threshold parameters:**")
    lines.append("| Threshold | Estimate | SE |")
    lines.append("|-----------|----------|-----|")

    threshold_names = ['1|2 (Very Likely / Somewhat)',
                       '2|3 (Somewhat / Unlikely)',
                       '3|4 (Unlikely / Not at All)']
    for j, name in enumerate(threshold_names):
        idx = n_vars + j
        if idx < len(result.params):
            lines.append(f"| {name} | {result.params.iloc[idx]:.4f} | {result.bse.iloc[idx]:.4f} |")

    # Model fit
    lines.append("")
    lines.append("**Model fit:**")
    lines.append(f"- Log-Likelihood: {result.llf:.2f}")
    lines.append(f"- AIC: {result.aic:.2f}")
    lines.append(f"- BIC: {result.bic:.2f}")

    lines.append("")
    lines.append("**Notes:**")
    lines.append("- Significance: *** p<0.005 (strict threshold), † p<0.05 (suggestive)")
    lines.append("- Following Benjamin et al. (2018), we use p<0.005 as the threshold for claiming significance")
    lines.append("- Confidence intervals are 99.5% CIs corresponding to the p<0.005 threshold (z=2.807)")
    lines.append("- This model decomposes categorical conditions into additive binary attributes")
    lines.append("- All coefficients represent effects relative to Peshmerga (all attributes = 0)")

    return "\n".join(lines)


def create_forest_plot(result, var_names, filename='figure_medical_aid_attributes'):
    """Create forest plot with 99.5% CIs and strict significance thresholds."""

    print("\n6. CREATING FOREST PLOT")
    print("-" * 80)

    # Extract coefficients for attributes only (not thresholds)
    n_vars = len(var_names)
    coefs = result.params.iloc[:n_vars].tolist()
    std_errs = result.bse.iloc[:n_vars].tolist()
    pvals = result.pvalues.iloc[:n_vars].tolist()

    # Calculate 99.5% CIs (z = 2.807 for p<0.005 threshold)
    ci_lower = [c - 2.807 * s for c, s in zip(coefs, std_errs)]
    ci_upper = [c + 2.807 * s for c, s in zip(coefs, std_errs)]

    # Pretty labels
    var_labels_map = {
        'Combatant': 'Combatant\n(vs. Civilian)',
        'Betrayal': 'Betrayal\n(Iraqi Collaborator)',
        'ISISAllied': 'ISIS-Allied',
        'EthnicOutgroup': 'Ethnic Outgroup\n(Sunni Arab)'
    }
    var_labels = [var_labels_map.get(v, v) for v in var_names]

    # Create figure
    fig, ax = plt.subplots(figsize=(10, 6))
    y_pos = np.arange(len(var_labels))

    # Color by significance with strict threshold (p<0.005)
    colors = []
    for c, p in zip(coefs, pvals):
        if p < 0.005:
            # Strict significance: red for negative (less willing), green for positive (more willing)
            colors.append('#e74c3c' if c < 0 else '#2ecc71')
        elif p < 0.05:
            # Suggestive evidence: yellow
            colors.append('#f1c40f')
        else:
            # Not significant: gray
            colors.append('#95a5a6')

    # Plot error bars and points
    for i, (cl, cu, c, color) in enumerate(zip(ci_lower, ci_upper, coefs, colors)):
        ax.plot([cl, cu], [i, i], color=color, linewidth=2, alpha=0.7)
        ax.scatter([c], [i], color=color, s=80, zorder=5,
                   edgecolor='black', linewidth=0.5)

    # Vertical line at 0
    ax.axvline(x=0, color='black', linestyle='--', linewidth=1, alpha=0.5)

    # Formatting
    ax.set_yticks(y_pos)
    ax.set_yticklabels(var_labels, fontsize=11)
    ax.set_xlabel('Log-Odds Coefficient (99.5% CI)', fontweight='bold', fontsize=11)
    ax.set_title('Attribute Effects on Medical Aid Willingness\n' +
                 '(Ordered Logit, Team-Clustered SEs)',
                 fontweight='bold', fontsize=12)

    # Legend with strict significance thresholds
    from matplotlib.patches import Patch
    legend_elements = [
        Patch(facecolor='#e74c3c', edgecolor='black',
              label='Significant (p<0.005)'),
        Patch(facecolor='#f1c40f', edgecolor='black',
              label='Suggestive (0.005≤p<0.05)'),
        Patch(facecolor='#95a5a6', edgecolor='black',
              label='Not significant (p≥0.05)')
    ]
    ax.legend(handles=legend_elements, loc='lower right', fontsize=9)

    ax.grid(axis='x', alpha=0.3)
    ax.spines['top'].set_visible(False)
    ax.spines['right'].set_visible(False)
    plt.tight_layout()

    # Save outputs
    figures_dir = os.path.join(BASE_DIR, 'figures')
    os.makedirs(figures_dir, exist_ok=True)

    output_png = os.path.join(figures_dir, f'{filename}.png')
    output_pdf = os.path.join(figures_dir, f'{filename}.pdf')

    plt.savefig(output_png, dpi=300, bbox_inches='tight')
    plt.savefig(output_pdf, bbox_inches='tight')

    print(f"Saved: {output_png}")
    print(f"Saved: {output_pdf}")
    plt.close()


def export_data(df):
    """Export attribute-coded dataset for reproducibility."""

    print("\n7. EXPORTING DATA")
    print("-" * 80)

    output_cols = ['response_id', 'condition', 'condition_label', 'medical_aid',
                   'Combatant', 'Betrayal', 'ISISAllied', 'EthnicOutgroup', 'team']
    output_path = os.path.join(BASE_DIR, 'Survey_Data/medical_aid_attributes_4attr_data.csv')

    df[output_cols].to_csv(output_path, index=False)
    print(f"Saved attribute-coded data: {output_path}")
    print(f"  Rows: {len(df):,}")
    print(f"  Columns: {len(output_cols)}")


if __name__ == "__main__":

    # 1. Load and prepare data
    df = load_and_prepare_data()

    # 2. Validate attribute coding
    validate_attribute_coding(df)

    # 3. Fit ordered logit model
    result, attribute_vars = fit_attributes_model(df)

    # 4. Create and save results table
    table_md = create_results_table(result, attribute_vars)
    save_markdown_to_file(table_md, 'table_1b_medical_aid_attributes_4attr.md', folder='tables')

    # 5. Create forest plot
    create_forest_plot(result, attribute_vars)

    # 6. Export attribute-coded dataset
    export_data(df)

    print("\n" + "=" * 80)
    print("ANALYSIS COMPLETE")
    print("=" * 80)
    print("\nOutputs:")
    print("  - Table: tables/table_1b_medical_aid_attributes_4attr.md")
    print("  - Figure (PNG): figures/figure_medical_aid_attributes.png")
    print("  - Figure (PDF): figures/figure_medical_aid_attributes.pdf")
    print("  - Data: Survey_Data/medical_aid_attributes_4attr_data.csv")
    print("\n" + "=" * 80)
