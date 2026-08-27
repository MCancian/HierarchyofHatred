#!/usr/bin/env python3
"""
Generate coefficient plots for all 4 hateful behavior regressions.
Reads results from tables/ directory and creates forest plots.
"""

import os
import sys
import re
import pandas as pd
import numpy as np
import matplotlib.pyplot as plt

# Path setup for scripts 2 levels deep (03_Regressions/)
SCRIPT_DIR = os.path.dirname(os.path.abspath(__file__))
BASE_DIR = os.path.join(SCRIPT_DIR, '../..')

TABLES_DIR = os.path.join(BASE_DIR, 'tables')
FIGURES_DIR = os.path.join(BASE_DIR, 'figures/Regressions')
os.makedirs(FIGURES_DIR, exist_ok=True)

# Strict significance threshold
P_THRESHOLD = 0.005

# ============================================================================
# ENHANCED FOREST PLOT CONFIGURATION
# ============================================================================

# Category label colors (for y-axis labels and section headers)
CATEGORY_COLORS = {
    'controls': '#000000',        # Black
    'psychological': '#8e44ad',   # Purple
    'experimental': '#16a085',    # Teal
    'framing': '#16a085',         # Teal (same as experimental)
    'interactions': '#16a085'     # Teal (same as experimental)
}

# Coefficient colors (based on p-value and direction)
COEF_COLORS = {
    'pos_high_sig': '#27ae60',    # Green: positive & p < 0.005
    'pos_sig': '#3498db',         # Blue: positive & 0.005 ≤ p < 0.05
    'neg_high_sig': '#e74c3c',    # Red: negative & p < 0.005
    'neg_sig': '#e67e22',         # Orange: negative & 0.005 ≤ p < 0.05
    'ns': '#95a5a6'               # Gray: p ≥ 0.05
}

# Base control variables (always black)
CONTROLS_BASE = [
    'age', 'education_level', 'material_disadvantage_index',
    'network_recruitment_index', 'joined_alone_or_group',
    'party_member_flag', 'rank_code',
    'service_resid', 'coalition_trained_flag'
]

# Outgroup Beliefs: Cognitive frameworks about the outgroup
OUTGROUP_BELIEFS = [
    'isis_evil_ideology_index', 'outgroup_fixedness'
]

# Subjective Characteristics: Personal experiences and traits
SUBJECTIVE_CHARACTERISTICS = [
    'early_contact', 'victim_benefits', 'IngroupIdentification'
]

# Psychological factor variables (always purple)
PSYCHOLOGICAL_BASE = OUTGROUP_BELIEFS + SUBJECTIVE_CHARACTERISTICS

# Regression-specific configurations
REGRESSION_CONFIGS = {
    'desire_to_kill': {
        'categories': ['controls', 'psychological'],
        'category_labels': {
            'controls': 'Controls',
            'psychological': 'Psychological Factors'
        },
        'gap_size': 2.5
    },
    'medical_aid': {
        'categories': ['controls', 'psychological', 'experimental'],
        'category_labels': {
            'controls': 'Controls',
            'psychological': 'Psychological Factors',
            'experimental': 'Target Identity\n(vs. rival Peshmerga)'
        },
        'gap_size': 2.5
    },
    'should_punish': {
        'categories': ['controls', 'psychological', 'experimental'],
        'category_labels': {
            'controls': 'Controls',
            'psychological': 'Psychological Factors',
            'experimental': 'Perpetrator Condition\n(vs. Peshmerga)'
        },
        'gap_size': 2.5
    },
    'framing_interactions': {
        'categories': ['controls', 'psychological', 'framing', 'interactions'],
        'category_labels': {
            'controls': 'Controls',
            'psychological': 'Psychological Factors',
            'framing': 'Framing Conditions\n(vs. Control)',
            'interactions': 'Essentialism × Framing'
        },
        'gap_size': 2.0  # Smaller gap for 4 categories
    }
}

# Variable name mappings for prettier labels
VAR_LABELS = {
    'const': 'Constant',
    'age': 'Age',
    'education_level': 'Education Level',
    'material_disadvantage_index': 'Material Disadvantage',
    'network_recruitment_index': 'Network Recruitment Index',
    'joined_alone_or_group': 'Joined Alone or in Group',
    'party_member_flag': 'Party Member',
    'rank_code': 'Rank',
    'service_resid': 'Service (Residualized)',
    'coalition_trained_flag': 'Coalition Trained',
    'victim_benefits': 'Victimization',
    'isis_evil_ideology_index': 'Negative Outgroup Attribution',
    'outgroup_fixedness': 'Outgroup Fixedness',
    'early_contact': 'Contact with Sunni Arabs',
    'IngroupIdentification': 'Strong Ingroup Identification',
    'Displaced Sunni': 'Displaced Sunni',
    'Sunni Collaborator': 'Sunni Collaborator',
    'Local ISIS Fighter': 'Local ISIS Fighter',
    'Foreign ISIS Fighter': 'Foreign ISIS Fighter',
    'Unit70': 'Unit 70',
    'Unit80': 'Unit 80',
    'Hashd': 'Hashd al-Shaabi',
    'Own_party': 'Own Party',
    'Other_party': 'Other Party',
    'Outgroup': 'Outgroup',
    'Coerced': 'Coerced Frame',
    'Atrocity': 'Atrocity Frame',
    'Repressed': 'Repressed Frame',
    'ess_x_Coerced': 'Essentialism × Coerced',
    'ess_x_Atrocity': 'Essentialism × Atrocity',
    'ess_x_Repressed': 'Essentialism × Repressed',
}


# ============================================================================
# HELPER FUNCTIONS FOR ENHANCED FOREST PLOTS
# ============================================================================

def categorize_variable(var_name, regression_type):
    """
    Determine which category a variable belongs to.

    Parameters:
    -----------
    var_name : str
        Variable name from regression output
    regression_type : str
        One of: 'desire_to_kill', 'medical_aid', 'should_punish', 'framing_interactions'

    Returns:
    --------
    str : Category name ('controls', 'psychological', 'experimental', 'framing', 'interactions')
    """
    # Controls (first 8 baseline controls)
    if var_name in CONTROLS_BASE:
        return 'controls'

    # Psychological factors
    if var_name in PSYCHOLOGICAL_BASE:
        return 'psychological'

    # Interaction terms (for framing_interactions regression)
    if var_name.startswith('ess_x_'):
        return 'interactions'

    # Framing conditions (for framing_interactions regression)
    if regression_type == 'framing_interactions' and var_name in ['Coerced', 'Atrocity', 'Repressed']:
        return 'framing'

    # All other experimental conditions (scenario dummies, perpetrator conditions, etc.)
    return 'experimental'


def get_significance_color(coef, pval):
    """
    Determine coefficient color based on direction and p-value.

    Parameters:
    -----------
    coef : float
        Coefficient estimate
    pval : float
        P-value

    Returns:
    --------
    str : Hex color code
    """
    if pval >= 0.05:
        return COEF_COLORS['ns']
    elif coef > 0:
        if pval < 0.005:
            return COEF_COLORS['pos_high_sig']
        else:
            return COEF_COLORS['pos_sig']
    else:  # Negative effect
        if pval < 0.005:
            return COEF_COLORS['neg_high_sig']
        else:
            return COEF_COLORS['neg_sig']


def calculate_y_positions(plot_df, regression_type):
    """
    Calculate y-positions with gaps between variable groups.

    Parameters:
    -----------
    plot_df : pd.DataFrame
        Dataframe with variables in reverse order (first variable at top)
    regression_type : str
        Regression identifier

    Returns:
    --------
    list : Y-positions for each variable
    """
    config = REGRESSION_CONFIGS[regression_type]
    gap_size = config['gap_size']
    categories = config['categories']

    y_positions = []
    current_y = 0

    for i, (idx, row) in enumerate(plot_df.iterrows()):
        var = row['variable']
        current_category = categorize_variable(var, regression_type)

        # Check if transitioning to new category
        if i > 0:
            prev_var = plot_df.iloc[i-1]['variable']
            prev_category = categorize_variable(prev_var, regression_type)

            # Find positions in category order
            if current_category != prev_category:
                try:
                    curr_idx = categories.index(current_category)
                    prev_idx = categories.index(prev_category)
                    # Add gap when moving to previous category in sequence
                    # (data is reversed, so we move backwards through categories)
                    if curr_idx == prev_idx - 1:
                        current_y += gap_size
                except ValueError:
                    pass

        y_positions.append(current_y)
        current_y += 1

    return y_positions


def create_coef_plot(coefs, std_errs, pvals, var_names, title, filename,
                     is_ordered=False, skip_thresholds=True, separator_after=None):
    """Create a coefficient plot with significant effects highlighted."""

    # Filter out threshold parameters for ordered models if requested
    if is_ordered and skip_thresholds:
        mask = [not (v.endswith('/2.0') or v.endswith('/3.0') or v.endswith('/4.0')
                    or v == '1.0/2.0' or v == '2.0/3.0' or v == '3.0/4.0'
                    or v == '1/2' or v == '2/3' or v == '3/4')
                for v in var_names]
        coefs = [c for c, m in zip(coefs, mask) if m]
        std_errs = [s for s, m in zip(std_errs, mask) if m]
        pvals = [p for p, m in zip(pvals, mask) if m]
        var_names = [v for v, m in zip(var_names, mask) if m]

    # Calculate 99.5% confidence intervals (corresponding to p < 0.005 two-tailed)
    # z-score for 99.5% CI = 2.807
    z_score = 2.807
    ci_lower = [c - z_score * s for c, s in zip(coefs, std_errs)]
    ci_upper = [c + z_score * s for c, s in zip(coefs, std_errs)]

    # Create figure
    fig, ax = plt.subplots(figsize=(10, max(6, len(var_names) * 0.4)))

    y_pos = np.arange(len(var_names))

    # Color based on significance and direction
    colors = []
    for c, p in zip(coefs, pvals):
        if p < P_THRESHOLD:
            colors.append('#2ecc71' if c > 0 else '#e74c3c')  # Green positive, red negative
        elif p < 0.05:
            colors.append('#f1c40f')  # Yellow for marginally significant
        else:
            colors.append('#95a5a6')  # Gray for non-significant

    # Plot horizontal bars for confidence intervals
    for i, (cl, cu, c, color) in enumerate(zip(ci_lower, ci_upper, coefs, colors)):
        ax.plot([cl, cu], [i, i], color=color, linewidth=2, alpha=0.7)
        ax.scatter([c], [i], color=color, s=80, zorder=5, edgecolor='black', linewidth=0.5)

    # Add vertical line at 0
    ax.axvline(x=0, color='black', linestyle='--', linewidth=1, alpha=0.5)

    # Add horizontal separator line if specified
    if separator_after is not None:
        ax.axhline(y=separator_after + 0.5, color='gray', linestyle='--',
                   linewidth=1.5, alpha=0.7)

    # Labels
    ax.set_yticks(y_pos)
    ax.set_yticklabels(var_names, fontsize=12)
    ax.set_xlabel('Coefficient (with 99.5% CI)', fontweight='bold', fontsize=11)
    ax.set_title(title, fontweight='bold', fontsize=12)

    # Add legend
    from matplotlib.patches import Patch
    legend_elements = [
        Patch(facecolor='#2ecc71', edgecolor='black', label=f'Significant positive (p<{P_THRESHOLD})'),
        Patch(facecolor='#e74c3c', edgecolor='black', label=f'Significant negative (p<{P_THRESHOLD})'),
        Patch(facecolor='#f1c40f', edgecolor='black', label='Marginal (0.005≤p<0.05)'),
        Patch(facecolor='#95a5a6', edgecolor='black', label='Not significant (p≥0.05)')
    ]
    ax.legend(handles=legend_elements, loc='lower left', fontsize=9)

    ax.grid(axis='x', alpha=0.3)
    plt.tight_layout()

    # Save
    output_path = os.path.join(FIGURES_DIR, filename)
    plt.savefig(output_path, dpi=300, bbox_inches='tight')
    plt.savefig(output_path.replace('.png', '.pdf'), bbox_inches='tight')
    print(f"Saved: {output_path}")
    plt.close()


def create_enhanced_coef_plot(coefs, std_errs, pvals, var_names, title, filename,
                              regression_type, is_ordered=False, skip_thresholds=True):
    """
    Create an enhanced coefficient plot with category grouping and spacing.

    Parameters:
    -----------
    coefs : list
        Coefficient estimates
    std_errs : list
        Standard errors
    pvals : list
        P-values
    var_names : list
        Variable names
    title : str
        Plot title
    filename : str
        Output filename
    regression_type : str
        One of: 'desire_to_kill', 'medical_aid', 'should_punish', 'framing_interactions'
    is_ordered : bool
        Whether this is an ordered logit model
    skip_thresholds : bool
        Whether to skip threshold parameters in ordered models
    """
    import matplotlib.patches as mpatches

    # Filter thresholds for ordered models
    if is_ordered and skip_thresholds:
        mask = [not (v.endswith('/2.0') or v.endswith('/3.0') or v.endswith('/4.0')
                    or v == '1.0/2.0' or v == '2.0/3.0' or v == '3.0/4.0'
                    or v == '1/2' or v == '2/3' or v == '3/4')
                for v in var_names]
        coefs = [c for c, m in zip(coefs, mask) if m]
        std_errs = [s for s, m in zip(std_errs, mask) if m]
        pvals = [p for p, m in zip(pvals, mask) if m]
        var_names = [v for v, m in zip(var_names, mask) if m]

    # Create dataframe
    plot_df = pd.DataFrame({
        'variable': var_names,
        'coef': coefs,
        'se': std_errs,
        'pvalue': pvals
    })

    # Calculate 99.5% confidence intervals (corresponding to p < 0.005 two-tailed)
    z_score = 2.807
    plot_df['ci_lower'] = plot_df['coef'] - z_score * plot_df['se']
    plot_df['ci_upper'] = plot_df['coef'] + z_score * plot_df['se']

    # Apply prettier labels
    plot_df['label'] = plot_df['variable'].map(lambda x: VAR_LABELS.get(x, x))

    # Reverse order (first variable at top)
    plot_df = plot_df.iloc[::-1].reset_index(drop=True)

    # Categorize variables
    plot_df['category'] = plot_df['variable'].apply(
        lambda x: categorize_variable(x, regression_type)
    )

    # Calculate y-positions with gaps
    y_positions = calculate_y_positions(plot_df, regression_type)

    # Assign coefficient colors
    colors = [get_significance_color(row['coef'], row['pvalue'])
              for _, row in plot_df.iterrows()]

    # Create figure with fixed size
    fig, ax = plt.subplots(figsize=(11, 14))

    # Plot confidence intervals
    for i, row in plot_df.iterrows():
        ax.plot([row['ci_lower'], row['ci_upper']], [y_positions[i], y_positions[i]],
                color=colors[i], linewidth=2, alpha=0.6)

    # Plot point estimates
    ax.scatter(plot_df['coef'], y_positions,
               c=colors, s=100, zorder=3, edgecolors='black', linewidths=1)

    # Add vertical line at 0
    ax.axvline(x=0, color='black', linestyle='--', linewidth=1, alpha=0.5)

    # Add reference lines at ±0.69 (ln(2)) for 2× and 0.5× odds
    ax.axvline(x=0.69, color='gray', linestyle=':', linewidth=2, alpha=0.7)
    ax.axvline(x=-0.69, color='gray', linestyle=':', linewidth=2, alpha=0.7)

    # Add text labels for reference lines
    y_label_pos = ax.get_ylim()[1] * 0.98  # Near top of plot
    ax.text(0.69, y_label_pos, '2× odds', ha='center', va='top',
            fontsize=8, color='gray', style='italic')
    ax.text(-0.69, y_label_pos, '0.5× odds', ha='center', va='top',
            fontsize=8, color='gray', style='italic')

    # Add category section labels
    config = REGRESSION_CONFIGS[regression_type]
    for category in config['categories']:
        # Find variables in this category
        category_indices = [i for i, cat in enumerate(plot_df['category']) if cat == category]

        if category_indices:
            # Place label at top of category section
            label_y = y_positions[max(category_indices)] + 0.35
            label_text = config['category_labels'][category]
            label_color = CATEGORY_COLORS.get(category, CATEGORY_COLORS['controls'])

            ax.text(-0.02, label_y, label_text,
                   transform=ax.get_yaxis_transform(),
                   ha='right', va='bottom', fontsize=11, style='italic',
                   fontweight='bold', color=label_color)

    # Set y-axis labels with category-specific colors
    ax.set_yticks(y_positions)
    ax.set_yticklabels(plot_df['label'])

    for i, (idx, row) in enumerate(plot_df.iterrows()):
        category = row['category']
        color = CATEGORY_COLORS.get(category, CATEGORY_COLORS['controls'])
        ax.get_yticklabels()[i].set_color(color)

    # Labels and title
    ax.set_xlabel('Coefficient Estimate (99.5% CI)', fontsize=11, fontweight='bold')
    ax.set_title(title, fontsize=14, fontweight='bold', pad=20)

    # Add legend
    legend_elements = [
        mpatches.Patch(color=COEF_COLORS['pos_high_sig'], label='Positive, p < 0.005'),
        mpatches.Patch(color=COEF_COLORS['pos_sig'], label='Positive, 0.005 ≤ p < 0.05'),
        mpatches.Patch(color=COEF_COLORS['neg_high_sig'], label='Negative, p < 0.005'),
        mpatches.Patch(color=COEF_COLORS['neg_sig'], label='Negative, 0.005 ≤ p < 0.05'),
        mpatches.Patch(color=COEF_COLORS['ns'], label='Not significant (p ≥ 0.05)')
    ]
    ax.legend(handles=legend_elements, loc='upper right', framealpha=0.95, fontsize=9)

    # Grid
    ax.grid(axis='x', alpha=0.3, linestyle=':')

    # Set axis limits
    x_min = min(plot_df['ci_lower'].min(), 0) - 0.5
    x_max = max(plot_df['ci_upper'].max(), 0) + 0.5
    ax.set_xlim(x_min, x_max)

    y_min = min(y_positions) - 1
    y_max = max(y_positions) + 1
    ax.set_ylim(y_min, y_max)

    # Disable autoscaling
    ax.autoscale(enable=False, axis='y')

    plt.tight_layout()

    # Save WITHOUT bbox_inches='tight' to preserve spacing
    output_path = os.path.join(FIGURES_DIR, filename)
    plt.savefig(output_path, dpi=300)
    plt.savefig(output_path.replace('.png', '.pdf'))
    print(f"Saved: {output_path}")
    plt.close()


def parse_regression_table(filepath):
    """
    Parse a regression table file and extract coefficients, SEs, and p-values.
    Handles statsmodels text format output.

    Returns:
        tuple: (var_names, coefs, std_errs, pvals, is_ordered)
    """
    with open(filepath, 'r') as f:
        content = f.read()

    # Determine if it's ordered or binary logit
    is_ordered = 'OrderedModel' in content

    lines = content.split('\n')

    var_names = []
    coefs = []
    std_errs = []
    pvals = []

    in_table = False
    for line in lines:
        # Start of coefficient table (statsmodels format)
        if 'coef    std err' in line:
            in_table = True
            continue

        # Skip separator line
        if in_table and ('---' in line or '===' in line):
            continue

        # End of table
        if in_table and (line.strip() == '' or line.startswith('===')):
            break

        # Parse data line (statsmodels format: "var_name    coef    std err    z    P>|z|    [CI]")
        if in_table:
            # Handle multi-word variable names by looking for numeric parts
            parts = line.split()
            if len(parts) >= 5:
                # Find where the numeric values start by looking for the coefficient
                numeric_start = None
                for i, part in enumerate(parts):
                    try:
                        float(part)
                        numeric_start = i
                        break
                    except ValueError:
                        continue

                if numeric_start is None or numeric_start < 1:
                    continue

                # Variable name is everything before the first numeric value
                var_name = ' '.join(parts[:numeric_start])

                try:
                    coef = float(parts[numeric_start])
                    se = float(parts[numeric_start + 1])
                    # z-stat is parts[numeric_start + 2]
                    pval_str = parts[numeric_start + 3]

                    # Parse p-value (handle 0.000 format which means <0.001)
                    if pval_str == '0.000':
                        pval = 0.0001
                    else:
                        pval = float(pval_str)

                    var_names.append(var_name)
                    coefs.append(coef)
                    std_errs.append(se)
                    pvals.append(pval)
                except (ValueError, IndexError):
                    continue

    return var_names, coefs, std_errs, pvals, is_ordered


def get_variable_label(var):
    """Get pretty label for variable."""
    # Custom labels for scenario/perpetrator dummies
    custom_labels = {
        'Displaced Sunni': 'Displaced Sunni (vs Other Pesh)',
        'Sunni Collaborator': 'Sunni Collaborator (vs Other Pesh)',
        'Local ISIS Fighter': 'Local ISIS Fighter (vs Other Pesh)',
        'Foreign ISIS Fighter': 'Foreign ISIS Fighter (vs Other Pesh)',
        'Local ISIS Fighter': 'Local ISIS Fighter (vs Other Pesh)',
        'Foreign ISIS Fighter': 'Foreign ISIS Fighter (vs Other Pesh)',
        'Unit70': 'Unit 70 (vs Peshmerga)',
        'Unit80': 'Unit 80 (vs Peshmerga)',
        'Hashd': 'Hashd al-Shaabi (vs Peshmerga)',
        'Own_party': 'Perpetrators: Own Party',
        'Other_party': 'Perpetrators: Other Party',
        'Outgroup': 'Perpetrators: Outgroup',
        'Coerced': 'Coerced Frame (vs Control)',
        'Atrocity': 'Atrocity Frame (vs Control)',
        'Repressed': 'Repressed Frame (vs Control)',
        'ess_x_Coerced': 'Essentialism × Coerced Frame',
        'ess_x_Atrocity': 'Essentialism × Atrocity Frame',
        'ess_x_Repressed': 'Essentialism × Repressed Frame'
    }

    if var in custom_labels:
        return custom_labels[var]
    elif var in VAR_LABELS:
        return VAR_LABELS[var]
    else:
        return var


def generate_plot_1_desire_to_kill():
    """Generate coefficient plot for Table 1: Desire to Kill."""
    print("\nGenerating plot for Table 1: Desire to Kill...")

    filepath = os.path.join(TABLES_DIR, 'table_1_desire_to_kill.md')
    var_names, coefs, std_errs, pvals, is_ordered = parse_regression_table(filepath)

    # Filter out const
    mask = [v != 'const' for v in var_names]
    var_names = [v for i, v in enumerate(var_names) if mask[i]]
    coefs = [c for i, c in enumerate(coefs) if mask[i]]
    std_errs = [s for i, s in enumerate(std_errs) if mask[i]]
    pvals = [p for i, p in enumerate(pvals) if mask[i]]

    create_enhanced_coef_plot(
        coefs=coefs,
        std_errs=std_errs,
        pvals=pvals,
        var_names=var_names,
        title='"I Would Really Like to Kill an ISIS Fighter" (Binary Logit)',
        filename='coef_plot_table1_desire_to_kill.png',
        regression_type='desire_to_kill',
        is_ordered=False,
        skip_thresholds=True
    )

    print(f"  Saved to {FIGURES_DIR}/coef_plot_table1_desire_to_kill.png")


def generate_plot_2_medical_aid():
    """Generate coefficient plot for Table 2: Medical Aid."""
    print("\nGenerating plot for Table 2: Medical Aid...")

    filepath = os.path.join(TABLES_DIR, 'table_2_medical_aid.md')
    var_names, coefs, std_errs, pvals, is_ordered = parse_regression_table(filepath)

    create_enhanced_coef_plot(
        coefs=coefs,
        std_errs=std_errs,
        pvals=pvals,
        var_names=var_names,
        title='Unwillingness to Provide Medical Aid (Ordered Logit)',
        filename='coef_plot_table2_medical_aid.png',
        regression_type='medical_aid',
        is_ordered=True,
        skip_thresholds=True
    )

    print(f"  Saved to {FIGURES_DIR}/coef_plot_table2_medical_aid.png")


def generate_plot_3_should_punish():
    """Generate coefficient plot for Table 3: Should Punish."""
    print("\nGenerating plot for Table 3: Should Punish...")

    filepath = os.path.join(TABLES_DIR, 'table_3_should_punish.md')
    var_names, coefs, std_errs, pvals, is_ordered = parse_regression_table(filepath)

    # Filter out const
    mask = [v != 'const' for v in var_names]
    var_names = [v for i, v in enumerate(var_names) if mask[i]]
    coefs = [c for i, c in enumerate(coefs) if mask[i]]
    std_errs = [s for i, s in enumerate(std_errs) if mask[i]]
    pvals = [p for i, p in enumerate(pvals) if mask[i]]

    create_enhanced_coef_plot(
        coefs=coefs,
        std_errs=std_errs,
        pvals=pvals,
        var_names=var_names,
        title='Excusing Abuse of Civilians (Binary Logit)',
        filename='coef_plot_table3_should_punish.png',
        regression_type='should_punish',
        is_ordered=False,
        skip_thresholds=True
    )

    print(f"  Saved to {FIGURES_DIR}/coef_plot_table3_should_punish.png")


def generate_plot_4_punishment():
    """Generate coefficient plot for Table 4: Punishment."""
    print("\nGenerating plot for Table 4: Post-War ISIS Treatment...")

    filepath = os.path.join(TABLES_DIR, 'table_4_punishment.md')
    var_names, coefs, std_errs, pvals, is_ordered = parse_regression_table(filepath)

    # Apply labels
    var_labels = [get_variable_label(v) for v in var_names]

    create_coef_plot(
        coefs=coefs,
        std_errs=std_errs,
        pvals=pvals,
        var_names=var_labels,
        title='Support for Executing ISIS Supporters (Binary Logit)',
        filename='coef_plot_table4_punishment.png',
        is_ordered=False,
        skip_thresholds=True
    )

    print(f"  Saved to {FIGURES_DIR}/coef_plot_table4_punishment.png")


def generate_plot_5_framing_interactions():
    """Generate coefficient plot for Table 5: Essentialism × Framing Interactions."""
    print("\nGenerating plot for Table 5: Essentialism × Framing Interactions...")

    filepath = os.path.join(TABLES_DIR, 'table_5_framing_interactions.md')
    var_names, coefs, std_errs, pvals, is_ordered = parse_regression_table(filepath)

    # Filter out const
    mask = [v != 'const' for v in var_names]
    var_names = [v for i, v in enumerate(var_names) if mask[i]]
    coefs = [c for i, c in enumerate(coefs) if mask[i]]
    std_errs = [s for i, s in enumerate(std_errs) if mask[i]]
    pvals = [p for i, p in enumerate(pvals) if mask[i]]

    create_enhanced_coef_plot(
        coefs=coefs,
        std_errs=std_errs,
        pvals=pvals,
        var_names=var_names,
        title='Post-War ISIS Treatment (Binary Logit)',
        filename='coef_plot_table5_framing_interactions.png',
        regression_type='framing_interactions',
        is_ordered=False,
        skip_thresholds=True
    )

    print(f"  Saved to {FIGURES_DIR}/coef_plot_table5_framing_interactions.png")


def main():
    """Generate all coefficient plots."""
    print("="*80)
    print("GENERATING COEFFICIENT PLOTS FOR ALL REGRESSION TABLES")
    print("="*80)

    generate_plot_1_desire_to_kill()      # Figure 8
    generate_plot_2_medical_aid()         # Figure 9
    generate_plot_3_should_punish()       # Figure 10
    generate_plot_4_punishment()          # Table 4 (supplementary)
    generate_plot_5_framing_interactions() # Figure 11

    print("\n" + "="*80)
    print("ALL PLOTS GENERATED")
    print("="*80)
    print(f"\nPlots saved to {FIGURES_DIR}/")


if __name__ == '__main__':
    main()
