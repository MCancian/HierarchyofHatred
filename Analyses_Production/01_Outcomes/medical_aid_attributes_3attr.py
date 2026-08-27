#!/usr/bin/env python3
"""
Medical Aid Attributes Analysis - 3-Attribute Model (without ISISAllied)

This script decomposes the 5 medical aid experimental conditions into 3 binary
target attributes and estimates their independent effects using ordered logistic
regression.

Attributes (simplified):
- EthnicOutgroup: Sunni Arab vs. Kurdish (Level 1 of hierarchy)
- Betrayal: Iraqi who collaborated with ISIS (neighborly betrayal)
- Combatant: Active fighter vs. civilian

Rationale for dropping ISISAllied:
- ISISAllied is collinear with the union of Betrayal and Combatant
- It's always ON when any other political attribute is ON
- The *type* of ISIS involvement (collaboration vs. combat) is more meaningful
  than the mere fact of association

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
    print("MEDICAL AID ATTRIBUTES ANALYSIS (3-Attribute Model)")
    print("Binary Decomposition: EthnicOutgroup, Betrayal, Combatant")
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

    # Construct 3 binary attributes (dropping ISISAllied)
    print("\n2. CONSTRUCTING BINARY ATTRIBUTES (3-Attribute Model)")
    print("-" * 80)

    df['EthnicOutgroup'] = 0
    df['Betrayal'] = 0
    df['Combatant'] = 0

    # EthnicOutgroup = 1 for all non-Peshmerga (2, 3, 4, 5)
    df.loc[df['condition'].isin([2, 3, 4, 5]), 'EthnicOutgroup'] = 1
    print("EthnicOutgroup: All non-Peshmerga conditions (Level 1)")

    # Betrayal = 1 for Collaborator (3) and Local ISIS (4)
    df.loc[df['condition'].isin([3, 4]), 'Betrayal'] = 1
    print("Betrayal: Sunni Arab Collaborator, Local ISIS Fighter")

    # Combatant = 1 for Local ISIS (4) and Foreign ISIS (5)
    df.loc[df['condition'].isin([4, 5]), 'Combatant'] = 1
    print("Combatant: Local ISIS Fighter, Foreign ISIS Fighter")

    # Filter to valid observations
    df_analysis = df[df['medical_aid'].notna()].copy()

    print(f"\nAnalysis sample: {len(df_analysis):,} observations")
    print(f"Teams: {df_analysis['team'].nunique()} unique enumerator teams")

    print("\nCondition distribution:")
    cond_dist = df_analysis['condition_label'].value_counts().sort_index()
    for label, count in cond_dist.items():
        pct = count / len(df_analysis) * 100
        print(f"  {label:25} {count:4d} ({pct:5.1f}%)")

    print("\n3-Attribute coding by condition:")
    print(f"{'Condition':<25} | EthnicOutgroup | Betrayal | Combatant")
    print("-" * 70)
    
    expected_patterns = {
        1: [0, 0, 0],  # Peshmerga
        2: [1, 0, 0],  # Displaced Sunni (ethnic only)
        3: [1, 1, 0],  # Collaborator (ethnic + betrayal)
        4: [1, 1, 1],  # Local ISIS (all three)
        5: [1, 0, 1],  # Foreign ISIS (ethnic + combatant, no betrayal)
    }
    
    for condition in [1, 2, 3, 4, 5]:
        mask = df_analysis['condition'] == condition
        if mask.sum() > 0:
            actual = df_analysis.loc[mask, ['EthnicOutgroup', 'Betrayal', 'Combatant']].iloc[0].tolist()
            cond_label = df_analysis.loc[mask, 'condition_label'].iloc[0]
            print(f"{cond_label:<25} | {actual[0]:^14d} | {actual[1]:^8d} | {actual[2]:^9d}")

    print("\nAttribute distributions:")
    for attr in ['EthnicOutgroup', 'Betrayal', 'Combatant']:
        n = df_analysis[attr].sum()
        pct = df_analysis[attr].mean() * 100
        print(f"  {attr:20} {n:4d} respondents ({pct:5.1f}%)")

    return df_analysis


def fit_attributes_model(df):
    """Fit ordered logit with 3 binary attributes and team-clustered SEs."""

    print("\n3. ORDERED LOGISTIC REGRESSION (3-Attribute Model)")
    print("-" * 80)

    # Prepare variables - ORDER: EthnicOutgroup first (Level 1), then political attributes
    attribute_vars = ['EthnicOutgroup', 'Betrayal', 'Combatant']
    X = df[attribute_vars].copy()
    y = df['medical_aid'].astype(int)
    clusters = df['team']

    # Ensure numeric types
    for col in X.columns:
        X[col] = pd.to_numeric(X[col], errors='coerce')
    X = X.astype(float)

    print(f"Sample size: N = {len(y):,}")
    print(f"Predictors: {', '.join(attribute_vars)}")
    print(f"Clustering: {clusters.nunique()} teams")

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
    print("MODEL RESULTS (3-Attribute)")
    print("-" * 80)
    print(result.summary())

    # Report key statistics
    print(f"\nModel fit:")
    print(f"  Log-Likelihood: {result.llf:.2f}")
    print(f"  AIC: {result.aic:.2f}")
    print(f"  BIC: {result.bic:.2f}")

    return result, attribute_vars


def create_results_table(result, var_names):
    """Format regression results as markdown table."""

    print("\n4. GENERATING TABLE")
    print("-" * 80)

    n_vars = len(var_names)

    lines = []
    lines.append("# Table 1b: Attribute Effects on Medical Aid Willingness (3-Attribute Model)")
    lines.append("## Ordered Logistic Regression (Proportional Odds Model)")
    lines.append("")
    lines.append("**Model specification:**")
    lines.append("- Outcome: Willingness to provide lifesaving medical aid (4=Very Likely, 1=Not at All Likely)")
    lines.append("- Predictors: 3 binary target attributes (EthnicOutgroup, Betrayal, Combatant)")
    lines.append("- Note: ISISAllied dropped due to collinearity with Betrayal ∪ Combatant")
    lines.append("- Standard errors: Clustered by enumerator team (5 teams)")
    lines.append(f"- Sample size: N = {int(result.nobs):,}")
    lines.append("")

    # Main table
    lines.append("| Attribute | Description | Coefficient | SE | Z | P-value |")
    lines.append("|-----------|-------------|-------------|-----|---|---------|")

    var_descriptions = {
        'EthnicOutgroup': 'Sunni Arab vs. Kurdish (Ethnic)',
        'Betrayal': 'Iraqi collaborator with ISIS',
        'Combatant': 'Active fighter vs. civilian'
    }

    for i, var in enumerate(var_names):
        coef = result.params.iloc[i]
        se = result.bse.iloc[i]
        z = result.tvalues.iloc[i]
        pval = result.pvalues.iloc[i]
        desc = var_descriptions.get(var, '')
        sig = "***" if pval < 0.005 else "†" if pval < 0.05 else ""
        lines.append(f"| {var} | {desc} | {coef:.3f}{sig} | {se:.3f} | {z:.2f} | {pval:.4f} |")

    lines.append("")
    lines.append("**Notes:** *** p<0.005, † p<0.05")

    return "\n".join(lines)


def create_forest_plot(result, var_names, filename='figure_medical_aid_attributes_3attr'):
    """Create forest plot for 3-attribute model."""

    print("\n5. CREATING FOREST PLOT")
    print("-" * 80)

    n_vars = len(var_names)
    coefs = result.params.iloc[:n_vars].tolist()
    std_errs = result.bse.iloc[:n_vars].tolist()
    pvals = result.pvalues.iloc[:n_vars].tolist()

    # Calculate 99.5% CIs
    ci_lower = [c - 2.807 * s for c, s in zip(coefs, std_errs)]
    ci_upper = [c + 2.807 * s for c, s in zip(coefs, std_errs)]

    # Pretty labels
    var_labels_map = {
        'EthnicOutgroup': 'Ethnic Outgroup\n(Level 1)',
        'Betrayal': 'Betrayal\n(Iraqi Collaborator)',
        'Combatant': 'Combatant\n(Active Fighter)'
    }
    var_labels = [var_labels_map.get(v, v) for v in var_names]

    fig, ax = plt.subplots(figsize=(10, 5))
    y_pos = np.arange(len(var_labels))

    # Color: ethnic blue, political red
    colors = []
    for v, p in zip(var_names, pvals):
        if p >= 0.05:
            colors.append('#95a5a6')  # Not significant
        elif v == 'EthnicOutgroup':
            colors.append('#3498db')  # Blue for ethnic
        else:
            colors.append('#c0392b')  # Red for political

    # Plot
    for i, (cl, cu, c, color) in enumerate(zip(ci_lower, ci_upper, coefs, colors)):
        ax.plot([cl, cu], [i, i], color=color, linewidth=2.5, alpha=0.7)
        ax.scatter([c], [i], color=color, s=100, zorder=5, edgecolor='black', linewidth=0.5)

    ax.axvline(x=0, color='black', linestyle='--', linewidth=1, alpha=0.5)

    ax.set_yticks(y_pos)
    ax.set_yticklabels(var_labels, fontsize=11)
    ax.set_xlabel('Log-Odds Coefficient (99.5% CI)', fontweight='bold', fontsize=11)
    ax.set_title('Attribute Effects on Medical Aid Willingness\n(3-Attribute Model: Hierarchy of Hatred)',
                 fontweight='bold', fontsize=12)

    from matplotlib.patches import Patch
    legend_elements = [
        Patch(facecolor='#3498db', edgecolor='black', label='Ethnic Identity'),
        Patch(facecolor='#c0392b', edgecolor='black', label='Political Behavior'),
    ]
    ax.legend(handles=legend_elements, loc='lower right', fontsize=9)

    ax.grid(axis='x', alpha=0.3)
    ax.spines['top'].set_visible(False)
    ax.spines['right'].set_visible(False)
    plt.tight_layout()

    figures_dir = os.path.join(BASE_DIR, 'figures')
    os.makedirs(figures_dir, exist_ok=True)
    plt.savefig(os.path.join(figures_dir, f'{filename}.png'), dpi=300, bbox_inches='tight')
    plt.savefig(os.path.join(figures_dir, f'{filename}.pdf'), bbox_inches='tight')
    print(f"Saved: figures/{filename}.png")
    plt.close()

    return coefs, std_errs, pvals


def export_data(df):
    """Export attribute-coded dataset (de-identified surrogate response_ids)."""

    output_cols = ['response_id', 'condition', 'condition_label', 'medical_aid',
                   'EthnicOutgroup', 'Betrayal', 'Combatant', 'team']
    output_path = os.path.join(BASE_DIR, 'Survey_Data/medical_aid_attributes_3attr_data.csv')

    df[output_cols].to_csv(output_path, index=False)
    print(f"\nSaved: {output_path}")


if __name__ == "__main__":

    # Load and prepare data
    df = load_and_prepare_data()

    # Fit 3-attribute model
    result, attribute_vars = fit_attributes_model(df)

    # Create table
    table_md = create_results_table(result, attribute_vars)
    save_markdown_to_file(table_md, 'table_1b_medical_aid_attributes_3attr.md', folder='tables')

    # Create forest plot
    coefs, std_errs, pvals = create_forest_plot(result, attribute_vars)

    # Export data
    export_data(df)

    print("\n" + "=" * 80)
    print("3-ATTRIBUTE ANALYSIS COMPLETE")
    print("=" * 80)
