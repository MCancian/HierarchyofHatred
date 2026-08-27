#!/usr/bin/env python3
"""
Attribute Decomposition Visualization (Figure 4b)
Shows the marginal percentage point effect of each binary attribute
on medical aid willingness, building from the Peshmerga baseline.

Uses the 3-attribute model (EthnicOutgroup, Betrayal, Combatant).

This visualizes the "hierarchy of hatred":
- Ethnic identity creates an initial but limited barrier
- Political behavior (Betrayal, Combatant) drives the steeper discrimination

Output: figures/figure_attribute_decomposition.png, figures/figure_attribute_decomposition.pdf
"""

import sqlite3
import pandas as pd
import numpy as np
import matplotlib
matplotlib.use('Agg')
import matplotlib.pyplot as plt
import os

# Paths relative to this script (2 levels deep: Analyses_Production/01_Outcomes/)
SCRIPT_DIR = os.path.dirname(os.path.abspath(__file__))
BASE_DIR = os.path.abspath(os.path.join(SCRIPT_DIR, '../..'))
DB_PATH = os.path.join(BASE_DIR, 'Survey_Data/peshmerga_survey.db')


def load_data():
    """Load the medical aid experiment data directly from the database.

    Reproduces the `condition_label` / `medical_aid` columns of the
    attribute-coded dataset (medical_aid is reverse-coded so that
    4 = 'Very Likely' to provide aid).
    """
    conn = sqlite3.connect(DB_PATH)
    query = """
    SELECT
        response_id,
        help_other_peshmerga,
        help_displaced_sunni,
        help_sunni_collaborator,
        help_local_daesh,
        help_foreign_daesh
    FROM intergroup_attitudes
    """
    df = pd.read_sql_query(query, conn)
    conn.close()

    df['condition'] = 0
    df.loc[df['help_other_peshmerga'].notna(), 'condition'] = 1
    df.loc[df['help_displaced_sunni'].notna(), 'condition'] = 2
    df.loc[df['help_sunni_collaborator'].notna(), 'condition'] = 3
    df.loc[df['help_local_daesh'].notna(), 'condition'] = 4
    df.loc[df['help_foreign_daesh'].notna(), 'condition'] = 5

    raw = (df['help_other_peshmerga']
           .fillna(df['help_displaced_sunni'])
           .fillna(df['help_sunni_collaborator'])
           .fillna(df['help_local_daesh'])
           .fillna(df['help_foreign_daesh']))

    # Reverse code so higher values = more willing to help
    df['medical_aid'] = 5 - raw

    df['condition_label'] = df['condition'].map({
        1: 'Peshmerga',
        2: 'Displaced Sunni Arab',
        3: 'Sunni Arab Collaborator',
        4: 'Local ISIS Fighter',
        5: 'Foreign ISIS Fighter',
    })

    df = df[df['medical_aid'].notna()].copy()
    print(f"Loaded {len(df):,} observations")
    return df


def compute_statistics(df):
    """Compute key statistics for the visualization."""
    
    condition_order = [
        'Peshmerga',
        'Displaced Sunni Arab',
        'Sunni Arab Collaborator',
        'Local ISIS Fighter',
        'Foreign ISIS Fighter'
    ]
    
    stats = {}
    for condition in condition_order:
        mask = df['condition_label'] == condition
        subset = df[mask]['medical_aid']
        very_likely = (subset == 4).mean() * 100
        stats[condition] = {'very_likely': very_likely, 'n': len(subset)}
    
    return stats


def compute_marginal_effects(stats):
    """
    Compute marginal effects for the 3-attribute model.
    
    3-Attribute coding:
    - Peshmerga:           [0, 0, 0]  (EthnicOutgroup, Betrayal, Combatant)
    - Displaced Sunni:     [1, 0, 0]  → EthnicOutgroup effect
    - Collaborator:        [1, 1, 0]  → Betrayal effect (vs Displaced)
    - Local ISIS:          [1, 1, 1]  → Combatant effect (vs Collaborator)
    - Foreign ISIS:        [1, 0, 1]  → Combatant effect (vs Displaced, no Betrayal)
    """
    
    effects = {
        'Peshmerga\n(Baseline)': {
            'drop': 0,
            'from_pct': stats['Peshmerga']['very_likely'],
            'to_pct': stats['Peshmerga']['very_likely'],
            'color': '#27ae60',  # Green for baseline
            'type': 'baseline'
        },
        'Ethnic\nOutgroup': {
            'drop': stats['Peshmerga']['very_likely'] - stats['Displaced Sunni Arab']['very_likely'],
            'from_pct': stats['Peshmerga']['very_likely'],
            'to_pct': stats['Displaced Sunni Arab']['very_likely'],
            'color': '#3498db',  # Blue for ethnic
            'type': 'ethnic'
        },
        'Betrayal': {
            'drop': stats['Displaced Sunni Arab']['very_likely'] - stats['Sunni Arab Collaborator']['very_likely'],
            'from_pct': stats['Displaced Sunni Arab']['very_likely'],
            'to_pct': stats['Sunni Arab Collaborator']['very_likely'],
            'color': '#e67e22',  # Orange for political
            'type': 'political'
        },
        'Combatant': {
            'drop': stats['Sunni Arab Collaborator']['very_likely'] - stats['Local ISIS Fighter']['very_likely'],
            'from_pct': stats['Sunni Arab Collaborator']['very_likely'],
            'to_pct': stats['Local ISIS Fighter']['very_likely'],
            'color': '#c0392b',  # Red for combatant
            'type': 'political'
        }
    }
    
    return effects


def create_hierarchy_figure(effects, stats):
    """Create vertical bar chart showing the hierarchy of hatred."""
    
    fig, ax = plt.subplots(figsize=(10, 7))
    
    # Prepare data
    labels = list(effects.keys())
    drops = [effects[k]['drop'] for k in labels]
    colors = [effects[k]['color'] for k in labels]
    
    x_pos = np.arange(len(labels))
    
    # Create vertical bars
    bars = ax.bar(x_pos, drops, color=colors, edgecolor='black', linewidth=1.5, alpha=0.9, width=0.65)
    
    # Add value labels on bars
    for i, (bar, val, label) in enumerate(zip(bars, drops, labels)):
        if val > 0:
            ax.text(bar.get_x() + bar.get_width()/2, bar.get_height() + 1, 
                    f'-{val:.0f}pp', ha='center', va='bottom', fontsize=12, fontweight='bold')
        elif i == 0:  # Peshmerga baseline
            ax.text(bar.get_x() + bar.get_width()/2, 2, 
                    '0pp\n(Reference)', ha='center', va='bottom', fontsize=10, fontweight='bold',
                    color='#27ae60')
    
    # Add transition annotations below bars
    for i, (label, data) in enumerate(effects.items()):
        if data['type'] != 'baseline':
            annotation = f"({data['from_pct']:.0f}%→{data['to_pct']:.0f}%)"
            ax.text(i, -3, annotation, ha='center', va='top', fontsize=9, color='gray', style='italic')
    
    # Add brackets for ethnic vs political
    # Ethnic bracket
    ax.annotate('', xy=(0.7, -8), xytext=(1.3, -8),
                arrowprops=dict(arrowstyle='-[, widthB=0.8, lengthB=0.15', color='#3498db', lw=2.5),
                annotation_clip=False)
    ax.text(1, -10.5, 'ETHNIC\nIDENTITY', ha='center', va='top', fontsize=9, 
            fontweight='bold', color='#3498db')
    
    # Political bracket
    ax.annotate('', xy=(1.7, -8), xytext=(3.3, -8),
                arrowprops=dict(arrowstyle='-[, widthB=2.2, lengthB=0.15', color='#c0392b', lw=2.5),
                annotation_clip=False)
    ax.text(2.5, -10.5, 'POLITICAL\nBEHAVIOR', ha='center', va='top', fontsize=9, 
            fontweight='bold', color='#c0392b')
    
    # Formatting
    ax.set_xticks(x_pos)
    ax.set_xticklabels(labels, fontsize=11)
    ax.set_ylabel('Percentage Point Drop in "Very Likely"', fontsize=12, fontweight='bold')
    
    ax.set_title('The Hierarchy of Hatred: Attribute Decomposition\n' +
                 'Marginal Effects on Medical Aid Willingness',
                 fontsize=13, fontweight='bold', pad=15)
    
    ax.set_ylim(-5, 42)
    ax.set_xlim(-0.5, 3.8)
    
    # Add horizontal line at 0
    ax.axhline(y=0, color='black', linewidth=1)
    
    # Remove top and right spines
    ax.spines['top'].set_visible(False)
    ax.spines['right'].set_visible(False)
    
    # Add summary box
    ethnic_effect = effects['Ethnic\nOutgroup']['drop']
    political_effect = effects['Betrayal']['drop'] + effects['Combatant']['drop']
    ratio = political_effect / ethnic_effect if ethnic_effect > 0 else 0
    
    summary_text = (f"Ethnic identity: -{ethnic_effect:.0f}pp\n"
                   f"Political behavior: -{political_effect:.0f}pp\n"
                   f"Ratio: {ratio:.1f}×")
    
    ax.text(0.98, 0.98, summary_text, transform=ax.transAxes, fontsize=10,
            verticalalignment='top', horizontalalignment='right', fontfamily='monospace',
            bbox=dict(boxstyle='round,pad=0.5', facecolor='#fef9e7', 
                     edgecolor='#7d6608', alpha=0.95))
    
    # Add note
    note_text = ("Each bar shows the marginal effect of adding that attribute.\n"
                 "Peshmerga baseline = 97.9% 'Very Likely' to provide aid.")
    fig.text(0.5, 0.01, note_text, ha='center', va='bottom', fontsize=9,
            style='italic', color='gray')
    
    plt.tight_layout(rect=[0, 0.05, 1, 1])
    
    return fig


def main():
    """Generate the hierarchy of hatred visualization."""
    
    print("=" * 80)
    print("HIERARCHY OF HATRED VISUALIZATION (Figure 4b)")
    print("3-Attribute Model: EthnicOutgroup, Betrayal, Combatant")
    print("=" * 80)
    
    # Load data
    df = load_data()
    
    # Compute statistics
    stats = compute_statistics(df)
    
    print("\n'Very Likely' by condition:")
    for cond, data in stats.items():
        print(f"  {cond:<25}: {data['very_likely']:.1f}%")
    
    # Compute marginal effects
    effects = compute_marginal_effects(stats)
    
    print("\nMarginal effects (3-attribute model):")
    for name, data in effects.items():
        if data['type'] != 'baseline':
            print(f"  {name.replace(chr(10), ' '):<20}: -{data['drop']:.1f}pp")
    
    # Calculate totals
    ethnic = effects['Ethnic\nOutgroup']['drop']
    political = effects['Betrayal']['drop'] + effects['Combatant']['drop']
    
    print("\n" + "-" * 60)
    print(f"ETHNIC IDENTITY:    -{ethnic:.1f}pp")
    print(f"POLITICAL BEHAVIOR: -{political:.1f}pp")
    print(f"  - Betrayal:       -{effects['Betrayal']['drop']:.1f}pp")
    print(f"  - Combatant:      -{effects['Combatant']['drop']:.1f}pp")
    print(f"RATIO: {political/ethnic:.1f}×")
    print("-" * 60)
    
    # Create figure
    fig = create_hierarchy_figure(effects, stats)
    
    # Save outputs
    figures_dir = os.path.join(BASE_DIR, 'figures')
    os.makedirs(figures_dir, exist_ok=True)
    
    # Save as both the new name and the old name for compatibility
    output_png = os.path.join(figures_dir, 'figure_attribute_gradient.png')
    output_pdf = os.path.join(figures_dir, 'figure_attribute_gradient.pdf')
    
    fig.savefig(output_png, dpi=300, bbox_inches='tight', facecolor='white')
    fig.savefig(output_pdf, bbox_inches='tight', facecolor='white')
    
    print(f"\nSaved: {output_png}")
    print(f"Saved: {output_pdf}")
    
    plt.close()
    
    print("\n" + "=" * 80)
    print("VISUALIZATION COMPLETE")
    print("=" * 80)


if __name__ == "__main__":
    main()
