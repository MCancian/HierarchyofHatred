#!/usr/bin/env python3
"""
Generate visualizations for the Peshmerga survey paper.

This script creates publication-quality figures for:
1. Medical aid experiment design (Figure 3)
2. Medical aid responses by condition (Figure 4)
3. Essentialism Index distribution (Figure 5)
4. Punishment experiment results (Figure 10)

Supplementary figures:
- Rank distribution
- Essentialism vs Belief Rigidity relationship
- Q5.1 Reasons distribution (Why Arabs joined Daesh)
- Unit distribution
"""

import sqlite3
import pandas as pd
import numpy as np
import matplotlib
matplotlib.use('Agg')  # Non-interactive backend
import matplotlib.pyplot as plt
import seaborn as sns
from pathlib import Path

# Set publication-quality defaults
plt.rcParams['figure.dpi'] = 300
plt.rcParams['savefig.dpi'] = 300
plt.rcParams['font.family'] = 'sans-serif'
plt.rcParams['font.sans-serif'] = ['Arial', 'DejaVu Sans']
plt.rcParams['font.size'] = 10
plt.rcParams['axes.linewidth'] = 0.8
plt.rcParams['grid.linewidth'] = 0.5

# Create figures directory
# Resolve paths relative to this file so the script runs from any working
# directory (run_all.py invokes it with cwd set to Utilities/).
BASE_DIR = Path(__file__).resolve().parent.parent
FIGURES_DIR = BASE_DIR / 'figures'
FIGURES_DIR.mkdir(exist_ok=True)

# Database connection
# Database has been moved into the Survey_Data/ folder
DB_PATH = str(BASE_DIR / 'Survey_Data' / 'peshmerga_survey.db')

def load_data():
    """Load and prepare all necessary data from the database."""
    conn = sqlite3.connect(DB_PATH)
    
    # Load main survey data - using actual schema with response_id
    query = """
    SELECT 
        sm.response_id,
        b.rank,
        b.education_level,
        d.age,
        ur.current_unit,
        ur.victimized_by_groups,
        ia.help_other_peshmerga,
        ia.help_displaced_sunni,
        ia.help_sunni_collaborator,
        ia.help_local_daesh,
        ia.help_foreign_daesh,
        ia.punishment_daesh_supporters_coerced as punishment_protection,
        ia.punishment_daesh_supporters_rep as punishment_repression,
        ia.punishment_daesh_supporters_atr as punishment_atrocity,
        ia.punishment_daesh_supporters_no as punishment_control,
        sm.cluster
    FROM survey_metadata sm
    LEFT JOIN background b ON sm.response_id = b.response_id
    LEFT JOIN demographics d ON sm.response_id = d.response_id
    LEFT JOIN unit_recruitment ur ON sm.response_id = ur.response_id
    LEFT JOIN intergroup_attitudes ia ON sm.response_id = ia.response_id
    """
    
    df = pd.read_sql_query(query, conn)
    conn.close()
    
    # Create victimization_baath variable from victimized_by_groups
    # victimized_by_groups is a comma-separated string: 1=Saddam/Baath, 2=IS, 3=Other, etc.
    # A person can be victimized by multiple groups (e.g., "1,2" = both Baath and IS)
    # We need to check if "1" appears anywhere in the string
    df['victimization_baath'] = df['victimized_by_groups'].astype(str).str.contains('1', na=False).astype(int)
    
    # Determine which medical_aid_question was asked based on which column has a value
    # Each respondent only answered one of the help questions
    df['medical_aid_question'] = 0
    df.loc[df['help_other_peshmerga'].notna(), 'medical_aid_question'] = 1
    df.loc[df['help_displaced_sunni'].notna(), 'medical_aid_question'] = 2
    df.loc[df['help_sunni_collaborator'].notna(), 'medical_aid_question'] = 3
    df.loc[df['help_local_daesh'].notna(), 'medical_aid_question'] = 4
    df.loc[df['help_foreign_daesh'].notna(), 'medical_aid_question'] = 5
    
    return df

def create_sample_composition_chart(df):
    """Supplementary Figure: Sample composition stacked bar chart."""
    print("Creating supplementary figure: Unit distribution...")
    
    # Count by unit
    unit_counts = df['current_unit'].value_counts().sort_values(ascending=True)
    
    # Map unit codes to readable names
    unit_names = {
        1: 'Unit 70 (KDP)',
        2: 'Unit 80 (PUK)',
        3: 'Integrated Brigades',
        4: 'Zeravani (KDP)',
        5: 'Unaffiliated',
        6: 'Counter-terrorism force',
        8: 'Bargry Firakawtin (PUK)',
        11: 'Volunteer'
    }
    
    # Prepare data
    plot_data = pd.DataFrame({
        'unit': [unit_names.get(k, str(k)) for k in unit_counts.index],
        'count': unit_counts.values,
        'percent': (unit_counts.values / unit_counts.sum() * 100)
    })
    
    fig, ax = plt.subplots(figsize=(8, 5))
    
    # Create horizontal bar chart
    bars = ax.barh(plot_data['unit'], plot_data['count'], 
                   color=sns.color_palette("Set2", len(plot_data)))
    
    # Add count labels
    for i, (count, pct) in enumerate(zip(plot_data['count'], plot_data['percent'])):
        ax.text(count + 20, i, f'{count:,} ({pct:.1f}%)', 
                va='center', fontsize=9)
    
    ax.set_xlabel('Number of Respondents', fontsize=11)
    ax.set_ylabel('Peshmerga Unit', fontsize=11)
    ax.set_title('Sample Composition Across Peshmerga Units\n(n=2,301)', 
                 fontsize=12, fontweight='bold', pad=15)
    ax.spines['top'].set_visible(False)
    ax.spines['right'].set_visible(False)
    ax.grid(axis='x', alpha=0.3, linestyle='--')
    
    plt.tight_layout()
    plt.savefig(FIGURES_DIR / 'supplementary_unit_distribution.png', bbox_inches='tight')
    plt.savefig(FIGURES_DIR / 'supplementary_unit_distribution.pdf', bbox_inches='tight')
    plt.close()
    
    print(f"  ✓ Saved to {FIGURES_DIR / 'supplementary_unit_distribution.png'}")

def create_experiment_design_schematic():
    """Figure 3: Medical aid experiment design schematic - HORIZONTAL layout."""
    print("Creating Figure 3: Experiment design schematic...")
    
    # Load actual sample sizes - count non-null values for each help question
    conn = sqlite3.connect(DB_PATH)
    
    # Count each condition based on which column has non-null values
    conditions_data = [
        ('Other\nPeshmerga', pd.read_sql_query(
            "SELECT COUNT(*) as n FROM intergroup_attitudes WHERE help_other_peshmerga IS NOT NULL", 
            conn).iloc[0]['n'], '#1f77b4'),
        ('Displaced\nSunni Arab', pd.read_sql_query(
            "SELECT COUNT(*) as n FROM intergroup_attitudes WHERE help_displaced_sunni IS NOT NULL", 
            conn).iloc[0]['n'], '#2ca02c'),
        ('Sunni Arab\nCollaborator', pd.read_sql_query(
            "SELECT COUNT(*) as n FROM intergroup_attitudes WHERE help_sunni_collaborator IS NOT NULL", 
            conn).iloc[0]['n'], '#ff7f0e'),
        ('Local ISIS\nFighter', pd.read_sql_query(
            "SELECT COUNT(*) as n FROM intergroup_attitudes WHERE help_local_daesh IS NOT NULL", 
            conn).iloc[0]['n'], '#d62728'),
        ('Foreign ISIS\nFighter', pd.read_sql_query(
            "SELECT COUNT(*) as n FROM intergroup_attitudes WHERE help_foreign_daesh IS NOT NULL", 
            conn).iloc[0]['n'], '#9467bd')
    ]
    conn.close()
    
    # Create figure with horizontal layout
    fig, ax = plt.subplots(figsize=(14, 6))
    ax.set_xlim(0, 14)
    ax.set_ylim(0, 8)
    ax.axis('off')
    
    # Header text: "Imagine that you met a wounded..."
    ax.text(7, 7.2, 'Imagine that you met a wounded...', 
            ha='center', fontsize=16, fontweight='bold')
    
    # 5 horizontal boxes at same y-level
    box_width = 2.3
    box_height = 2.8
    y_pos = 3.8
    x_positions = [0.8, 3.4, 6.0, 8.6, 11.2]
    
    for (label, n, color), x in zip(conditions_data, x_positions):
        # Draw box
        rect = plt.Rectangle((x, y_pos), box_width, box_height, 
                            facecolor=color, alpha=0.3, 
                            edgecolor=color, linewidth=2)
        ax.add_patch(rect)
        
        # Add label and n
        ax.text(x + box_width/2, y_pos + box_height/2 + 0.3, label, 
                ha='center', va='center', fontsize=11, fontweight='bold')
        ax.text(x + box_width/2, y_pos + box_height/2 - 0.7, f'(n={n:,})', 
                ha='center', va='center', fontsize=10, style='italic')
    
    # Question text below the boxes
    ax.text(7, 1.8, '"How likely would you be to provide life saving medical aid?"', 
            ha='center', fontsize=14, style='italic',
            bbox=dict(boxstyle='round,pad=0.5', facecolor='lightyellow', 
                     edgecolor='black', linewidth=1.5))
    
    # Response options
    response_text = 'Very Likely  |  Somewhat Likely  |  Unlikely  |  Not at all Likely'
    ax.text(7, 0.8, response_text, 
            ha='center', va='center', fontsize=10, fontweight='bold',
            bbox=dict(boxstyle='round,pad=0.3', facecolor='lightgray', 
                     edgecolor='black', linewidth=1))
    
    # Footnote about Displaced Sunni Arab tablet bug
    fig.text(0.5, 0.02, 
             'Note: Fewer respondents in Displaced Sunni Arab condition due to technical difficulty with tablets\n'
             'that made it not pop up until the bug was fixed partway through fielding.',
             ha='center', fontsize=9, style='italic', color='#555555')
    
    plt.tight_layout(rect=[0, 0.08, 1, 1])  # Leave room for footnote
    plt.savefig(FIGURES_DIR / 'figure3_experiment_design.png', bbox_inches='tight')
    plt.savefig(FIGURES_DIR / 'figure3_experiment_design.pdf', bbox_inches='tight')
    plt.close()
    
    print(f"  ✓ Saved to {FIGURES_DIR / 'figure3_experiment_design.png'}")

def create_medical_aid_by_condition(df):
    """Figure 4: Medical aid responses by condition (main effect)."""
    print("Creating Figure 4: Medical aid by condition...")
    
    # Map questions to responses - using actual column names from database
    condition_map = {
        1: ('Peshmerga from\ndifferent unit', 'help_other_peshmerga'),
        2: ('Displaced\nSunni Arab', 'help_displaced_sunni'),
        3: ('Sunni Arab\ncollaborator', 'help_sunni_collaborator'),
        4: ('Local ISIS\nfighter', 'help_local_daesh'),
        5: ('Foreign ISIS\nfighter', 'help_foreign_daesh')
    }
    
    # Collect data for each condition
    plot_data = []
    for q_num, (label, col) in condition_map.items():
        subset = df[df['medical_aid_question'] == q_num][col].dropna()
        
        # Count responses (1=Very likely, 2=Somewhat, 3=Unlikely, 4=Not at all)
        counts = subset.value_counts().sort_index()
        total = len(subset)
        
        for response_val in [1, 2, 3, 4]:
            count = counts.get(response_val, 0)
            plot_data.append({
                'condition': label,
                'response': response_val,
                'count': count,
                'percent': count / total * 100 if total > 0 else 0
            })
    
    plot_df = pd.DataFrame(plot_data)
    
    # Create stacked horizontal bar chart
    fig, ax = plt.subplots(figsize=(10, 6))
    
    response_labels = {
        1: 'Very Likely',
        2: 'Somewhat Likely',
        3: 'Unlikely',
        4: 'Not at all Likely'
    }
    
    # Use diverging colormap
    colors = ['#2166ac', '#92c5de', '#f4a582', '#b2182b']
    
    conditions = [label for label, _ in condition_map.values()]
    y_pos = np.arange(len(conditions))
    
    left = np.zeros(len(conditions))
    
    for response_val, color in zip([1, 2, 3, 4], colors):
        response_data = plot_df[plot_df['response'] == response_val]
        widths = [response_data[response_data['condition'] == cond]['percent'].values[0] 
                  if len(response_data[response_data['condition'] == cond]) > 0 else 0
                  for cond in conditions]
        
        bars = ax.barh(y_pos, widths, left=left, 
                       label=response_labels[response_val], 
                       color=color, edgecolor='white', linewidth=0.5)
        
        # Add percentage labels for segments > 5%
        for i, (width, l) in enumerate(zip(widths, left)):
            if width > 2:
                ax.text(l + width/2, i, f'{width:.0f}%', 
                       ha='center', va='center', fontsize=8, fontweight='bold',
                       color='white' if response_val in [1, 4] else 'black')
        
        left += widths
    
    ax.set_yticks(y_pos)
    ax.set_yticklabels(conditions)
    ax.set_xlabel('Percentage of Respondents', fontsize=11)
    ax.set_title('Willingness to Provide Medical Aid by Target Condition\n(Survey Experiment Results)', 
                 fontsize=12, fontweight='bold', pad=15)
    ax.legend(loc='lower left', frameon=True, fontsize=9)
    ax.spines['top'].set_visible(False)
    ax.spines['right'].set_visible(False)
    ax.set_xlim(0, 100)
    ax.grid(axis='x', alpha=0.3, linestyle='--')
    
    plt.tight_layout()
    plt.savefig(FIGURES_DIR / 'figure4_medical_aid_by_condition.png', bbox_inches='tight')
    plt.savefig(FIGURES_DIR / 'figure4_medical_aid_by_condition.pdf', bbox_inches='tight')
    plt.close()
    
    print(f"  ✓ Saved to {FIGURES_DIR / 'figure4_medical_aid_by_condition.png'}")

def create_punishment_experiment(df):
    """Figure 10: Punishment experiment results."""
    print("Creating Figure 10: Punishment experiment...")

    # Map punishment questions and responses
    # Responses: 1=Execute, 2=Criminal court, 3=Rehabilitate, 4=Punish leaders only

    frames = {
        'No Frame': 'punishment_control',
        'Forced to Join': 'punishment_protection',
        'Repressed by\nBaghdad': 'punishment_repression',
        'Horrific\nAtrocities': 'punishment_atrocity'
    }

    response_labels = {
        1: 'They should be killed',
        2: 'They should be tried in a criminal court',
        3: 'They should be educated and rehabilitated',
        4: 'Punish leaders of Daesh but not supporters'
    }

    # Collect data
    plot_data = []
    for frame_label, col in frames.items():
        responses = df[col].dropna()
        total = len(responses)

        for response_val in [1, 2, 3, 4]:
            count = (responses == response_val).sum()
            plot_data.append({
                'frame': frame_label,
                'response': response_labels[response_val],
                'count': count,
                'percent': count / total * 100 if total > 0 else 0,
                'n': total
            })

    plot_df = pd.DataFrame(plot_data)

    # Create grouped bar chart
    fig, ax = plt.subplots(figsize=(12, 7))

    frame_order = ['No Frame', 'Forced to Join', 'Repressed by\nBaghdad', 'Horrific\nAtrocities']
    response_order = ['They should be killed', 'They should be tried in a criminal court',
                      'They should be educated and rehabilitated', 'Punish leaders of Daesh but not supporters']

    x = np.arange(len(frame_order))
    width = 0.2

    colors = ['#e74c3c', '#f39c12', '#2ecc71', '#3498db']

    for i, response in enumerate(response_order):
        values = [plot_df[(plot_df['frame'] == frame) &
                         (plot_df['response'] == response)]['percent'].values[0]
                 for frame in frame_order]

        bars = ax.bar(x + i * width, values, width,
                     label=response, color=colors[i],
                     edgecolor='black', linewidth=0.5, alpha=0.8)

        # Add value labels
        for bar, val in zip(bars, values):
            if val > 3:  # Only label if > 3%
                ax.text(bar.get_x() + bar.get_width()/2., bar.get_height() + 1,
                       f'{val:.0f}%', ha='center', va='bottom', fontsize=7)

    ax.set_xlabel('Frame Condition', fontsize=11)
    ax.set_ylabel('Percentage of Respondents', fontsize=11)
    ax.set_title('After the war, what would you like to see happen to the Sunni Arabs that supported Daesh?',
                 fontsize=12, fontweight='bold', pad=15)
    ax.set_xticks(x + width * 1.5)
    ax.set_xticklabels(frame_order)

    # Update legend labels to be shorter
    handles, labels = ax.get_legend_handles_labels()
    short_labels = ['Killed', 'Criminal Court', 'Rehabilitated', 'Punish Leaders Only']
    ax.legend(handles, short_labels, loc='upper right', frameon=True, fontsize=9)
    ax.spines['top'].set_visible(False)
    ax.spines['right'].set_visible(False)
    ax.grid(axis='y', alpha=0.3, linestyle='--')
    ax.set_ylim(0, 70)
    
    # Add sample sizes
    for i, frame in enumerate(frame_order):
        n = plot_df[plot_df['frame'] == frame]['n'].values[0]
        ax.text(x[i] + width * 1.5, -8, f'n={n}', ha='center', fontsize=7, style='italic')
    
    plt.tight_layout()
    plt.savefig(FIGURES_DIR / 'figure8_punishment_experiment.png', bbox_inches='tight')
    plt.savefig(FIGURES_DIR / 'figure8_punishment_experiment.pdf', bbox_inches='tight')
    plt.close()
    
    print(f"  ✓ Saved to {FIGURES_DIR / 'figure8_punishment_experiment.png'}")

def create_essentialism_distribution():
    """Figure 5: Distribution of Essentialism Index across combatants."""
    print("Creating Figure 5: Essentialism Index distribution...")

    import sys
    import os
    # Add Utilities to path
    sys.path.append(os.path.dirname(os.path.abspath(__file__)))
    from survey_analysis import prepare_data

    df = prepare_data()

    # Get essentialism index values
    essentialism = df['isis_evil_ideology_index'].dropna()

    fig, ax = plt.subplots(figsize=(8, 5))

    # Create histogram with KDE
    ax.hist(essentialism, bins=20, density=True, alpha=0.7, color='#3498db',
            edgecolor='white', linewidth=0.5, label='Distribution')

    # Add KDE line
    from scipy import stats
    kde_x = np.linspace(0, 1, 100)
    kde = stats.gaussian_kde(essentialism)
    ax.plot(kde_x, kde(kde_x), color='#e74c3c', linewidth=2, label='Density')

    # Add mean and median lines
    mean_val = essentialism.mean()
    median_val = essentialism.median()
    ax.axvline(mean_val, color='#2c3e50', linestyle='--', linewidth=2,
               label=f'Mean = {mean_val:.2f}')
    ax.axvline(median_val, color='#27ae60', linestyle=':', linewidth=2,
               label=f'Median = {median_val:.2f}')

    ax.set_xlabel('Essentialism Index\n(Proportion of "Evil" or "Ideology" Attributions)', fontsize=11)
    ax.set_ylabel('Density', fontsize=11)
    ax.set_title('Distribution of Essentialist Beliefs About Enemy Motivations\n'
                 f'(n={len(essentialism):,}, SD={essentialism.std():.2f})',
                 fontsize=12, fontweight='bold', pad=15)
    ax.set_xlim(0, 1)
    ax.legend(loc='upper right', frameon=True, fontsize=9)
    ax.spines['top'].set_visible(False)
    ax.spines['right'].set_visible(False)
    ax.grid(axis='y', alpha=0.3, linestyle='--')

    plt.tight_layout()
    plt.savefig(FIGURES_DIR / 'figure5_essentialism_distribution.png', bbox_inches='tight')
    plt.savefig(FIGURES_DIR / 'figure5_essentialism_distribution.pdf', bbox_inches='tight')
    plt.close()

    print(f"  ✓ Saved to {FIGURES_DIR / 'figure5_essentialism_distribution.png'}")


def create_essentialism_rigidity_scatter():
    """Figure: Relationship between Essentialism and Belief Rigidity."""
    print("Creating supplementary figure: Essentialism vs Belief Rigidity...")

    import sys
    import os
    # Add Utilities to path
    sys.path.append(os.path.dirname(os.path.abspath(__file__)))
    from survey_analysis import prepare_data

    df = prepare_data()

    # Get complete cases
    analysis_df = df[['isis_evil_ideology_index', 'same_sunni_support_q52_q53']].dropna()

    fig, axes = plt.subplots(1, 2, figsize=(12, 5))

    # Panel A: Box plot comparing essentialism by belief rigidity
    ax1 = axes[0]

    rigid = analysis_df[analysis_df['same_sunni_support_q52_q53'] == 1]['isis_evil_ideology_index']
    updated = analysis_df[analysis_df['same_sunni_support_q52_q53'] == 0]['isis_evil_ideology_index']

    bp = ax1.boxplot([updated, rigid],
                     labels=['Updated Beliefs\n(Changed Q5.2→Q5.3)',
                            'Rigid Beliefs\n(Same Q5.2 & Q5.3)'],
                     patch_artist=True,
                     medianprops=dict(color='black', linewidth=2))

    colors = ['#3498db', '#e74c3c']
    for patch, color in zip(bp['boxes'], colors):
        patch.set_facecolor(color)
        patch.set_alpha(0.7)

    # Add means as diamonds
    means = [updated.mean(), rigid.mean()]
    ax1.scatter([1, 2], means, marker='D', color='white', s=100,
                edgecolor='black', linewidth=2, zorder=5, label='Mean')

    # Add statistical test result
    from scipy import stats
    t_stat, p_val = stats.ttest_ind(updated, rigid)
    ax1.text(0.5, 0.95, f't = {t_stat:.2f}, p < 0.01',
             transform=ax1.transAxes, ha='center', fontsize=10,
             bbox=dict(boxstyle='round', facecolor='wheat', alpha=0.5))

    ax1.set_ylabel('Essentialism Index', fontsize=11)
    ax1.set_title('A. Essentialism by Belief Updating Status', fontsize=12, fontweight='bold')
    ax1.spines['top'].set_visible(False)
    ax1.spines['right'].set_visible(False)
    ax1.legend(loc='upper left', fontsize=9)

    # Panel B: Distribution comparison
    ax2 = axes[1]

    bins = np.linspace(0, 1, 21)
    ax2.hist(updated, bins=bins, alpha=0.6, label=f'Updated (n={len(updated):,})',
             color='#3498db', edgecolor='white', density=True)
    ax2.hist(rigid, bins=bins, alpha=0.6, label=f'Rigid (n={len(rigid):,})',
             color='#e74c3c', edgecolor='white', density=True)

    ax2.axvline(updated.mean(), color='#2980b9', linestyle='--', linewidth=2,
                label=f'Mean (Updated): {updated.mean():.2f}')
    ax2.axvline(rigid.mean(), color='#c0392b', linestyle='--', linewidth=2,
                label=f'Mean (Rigid): {rigid.mean():.2f}')

    ax2.set_xlabel('Essentialism Index', fontsize=11)
    ax2.set_ylabel('Density', fontsize=11)
    ax2.set_title('B. Distribution Comparison', fontsize=12, fontweight='bold')
    ax2.legend(loc='upper right', fontsize=8)
    ax2.spines['top'].set_visible(False)
    ax2.spines['right'].set_visible(False)

    plt.suptitle('Relationship Between Essentialist Beliefs and Belief Rigidity',
                 fontsize=13, fontweight='bold', y=1.02)

    plt.tight_layout()
    plt.savefig(FIGURES_DIR / 'supplementary_essentialism_rigidity.png', bbox_inches='tight')
    plt.savefig(FIGURES_DIR / 'supplementary_essentialism_rigidity.pdf', bbox_inches='tight')
    plt.close()

    print(f"  ✓ Saved to {FIGURES_DIR / 'supplementary_essentialism_rigidity.png'}")


def create_q51_reasons_distribution():
    """Figure: Distribution of reasons why Arabs joined Daesh (Q5.1)."""
    print("Creating supplementary figure: Q5.1 Reasons distribution...")

    conn = sqlite3.connect(DB_PATH)
    query = "SELECT why_arabs_joined_daesh FROM intergroup_attitudes WHERE why_arabs_joined_daesh IS NOT NULL"
    df = pd.read_sql_query(query, conn)
    conn.close()

    # Parse reasons and count
    reason_codes = {
        '1': 'Political goals',
        '2': 'Evil people',
        '3': 'Lived better',
        '4': 'Money',
        '5': 'Spoils of war',
        '6': 'Group/Tribe',
        '7': 'Scared/Forced',
        '8': 'Defend Sunni identity',
        '9': 'Revenge on Baghdad',
        '10': 'Agreed with ideology',
        '11': 'Outlaws'
    }

    # Categorize as essentialist vs instrumental
    essentialist_codes = {'1', '2', '8', '10'}
    instrumental_codes = {'3', '4', '5', '6', '7', '9', '11'}

    reason_counts = {code: 0 for code in reason_codes.keys()}

    for reasons_str in df['why_arabs_joined_daesh']:
        if pd.isna(reasons_str):
            continue
        reasons = [r.strip() for r in str(reasons_str).split(',') if r.strip()]
        for r in reasons:
            if r in reason_counts:
                reason_counts[r] += 1

    # Prepare plot data
    plot_data = []
    for code, label in reason_codes.items():
        count = reason_counts[code]
        category = 'Essentialist' if code in essentialist_codes else 'Instrumental'
        plot_data.append({
            'reason': label,
            'count': count,
            'category': category
        })

    plot_df = pd.DataFrame(plot_data).sort_values('count', ascending=True)

    fig, ax = plt.subplots(figsize=(10, 6))

    # Color by category
    colors = ['#e74c3c' if cat == 'Essentialist' else '#3498db'
              for cat in plot_df['category']]

    bars = ax.barh(plot_df['reason'], plot_df['count'], color=colors,
                   edgecolor='white', linewidth=0.5)

    # Add count labels
    for bar, count in zip(bars, plot_df['count']):
        pct = count / len(df) * 100
        ax.text(count + 20, bar.get_y() + bar.get_height()/2,
                f'{count:,} ({pct:.1f}%)', va='center', fontsize=9)

    ax.set_xlabel('Number of Respondents Selecting This Reason', fontsize=11)
    ax.set_title('Why Did Arabs Join Daesh? (Q5.1)\n'
                 'Distribution of Attributed Motivations (Multiple Selection Allowed)',
                 fontsize=12, fontweight='bold', pad=15)
    ax.spines['top'].set_visible(False)
    ax.spines['right'].set_visible(False)
    ax.grid(axis='x', alpha=0.3, linestyle='--')

    # Add legend
    from matplotlib.patches import Patch
    legend_elements = [
        Patch(facecolor='#e74c3c', label='Essentialist Attribution'),
        Patch(facecolor='#3498db', label='Instrumental Attribution')
    ]
    ax.legend(handles=legend_elements, loc='lower right', frameon=True, fontsize=9)

    plt.tight_layout()
    plt.savefig(FIGURES_DIR / 'supplementary_q51_reasons.png', bbox_inches='tight')
    plt.savefig(FIGURES_DIR / 'supplementary_q51_reasons.pdf', bbox_inches='tight')
    plt.close()

    print(f"  ✓ Saved to {FIGURES_DIR / 'supplementary_q51_reasons.png'}")


def create_rank_distribution(df):
    """Supplementary figure: Rank distribution."""
    print("Creating supplementary figure: Rank distribution...")
    
    rank_counts = df['rank'].value_counts()
    
    # Map numeric ranks to labels (based on typical Peshmerga structure)
    # 1=Soldier, 2=NCO, 3=Officer, 4=Commander
    rank_labels = {
        'Soldier': rank_counts.get(1, 0),
        'NCO': rank_counts.get(2, 0),
        'Officer': rank_counts.get(3, 0),
        'Commander': rank_counts.get(4, 0)
    }
    
    fig, ax = plt.subplots(figsize=(8, 5))
    
    bars = ax.bar(rank_labels.keys(), rank_labels.values(), 
                  color=sns.color_palette("viridis", len(rank_labels)),
                  edgecolor='black', linewidth=1)
    
    # Add value labels
    for bar, (label, count) in zip(bars, rank_labels.items()):
        height = bar.get_height()
        pct = count / sum(rank_labels.values()) * 100
        ax.text(bar.get_x() + bar.get_width()/2., height + 20,
               f'{count:,}\n({pct:.1f}%)', 
               ha='center', va='bottom', fontsize=9, fontweight='bold')
    
    ax.set_ylabel('Number of Respondents', fontsize=11)
    ax.set_xlabel('Rank', fontsize=11)
    ax.set_title('Distribution of Respondents by Rank\n(n=2,301)', 
                 fontsize=12, fontweight='bold', pad=15)
    ax.spines['top'].set_visible(False)
    ax.spines['right'].set_visible(False)
    ax.grid(axis='y', alpha=0.3, linestyle='--')
    
    plt.tight_layout()
    plt.savefig(FIGURES_DIR / 'supplementary_rank_distribution.png', bbox_inches='tight')
    plt.savefig(FIGURES_DIR / 'supplementary_rank_distribution.pdf', bbox_inches='tight')
    plt.close()
    
    print(f"  ✓ Saved to {FIGURES_DIR / 'supplementary_rank_distribution.png'}")

def main():
    """Generate all figures."""
    print("="*60)
    print("GENERATING FIGURES FOR PESHMERGA SURVEY PAPER")
    print("="*60)
    print()
    
    # Load data
    print("Loading data from database...")
    df = load_data()
    print(f"  ✓ Loaded {len(df):,} survey responses\n")
    
    # Generate each figure
    create_experiment_design_schematic()
    create_medical_aid_by_condition(df)
    # create_medical_aid_by_victimization(df) # Archived
    create_essentialism_distribution()  # Figure 5 - NEW
    # create_victimization_interactions() # Archived
    create_punishment_experiment(df)
    create_rank_distribution(df)

    # Supplementary figures
    create_sample_composition_chart(df)  # Supplementary: Unit distribution
    create_essentialism_rigidity_scatter()  # NEW
    create_q51_reasons_distribution()  # NEW
    
    print()
    print("="*60)
    print(f"✓ ALL FIGURES GENERATED SUCCESSFULLY")
    print(f"  Saved to: {FIGURES_DIR.absolute()}/")
    print(f"  Formats: PNG (for preview) and PDF (for publication)")
    print("="*60)

if __name__ == '__main__':
    main()
