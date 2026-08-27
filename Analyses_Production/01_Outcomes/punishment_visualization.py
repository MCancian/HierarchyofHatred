#!/usr/bin/env python3
"""
Generate alternative horizontal view of punishment experiment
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
BASE_DIR = os.path.join(SCRIPT_DIR, '../..')

# Database connection
DB_PATH = os.path.join(BASE_DIR, 'Survey_Data/peshmerga_survey.db')
FIGURES_DIR = os.path.join(BASE_DIR, 'figures')

def load_data():
    """Load and prepare data from the database."""
    conn = sqlite3.connect(DB_PATH)

    query = """
    SELECT
        sm.response_id,
        ia.punishment_daesh_supporters_coerced as punishment_protection,
        ia.punishment_daesh_supporters_rep as punishment_repression,
        ia.punishment_daesh_supporters_atr as punishment_atrocity,
        ia.punishment_daesh_supporters_no as punishment_control
    FROM survey_metadata sm
    LEFT JOIN intergroup_attitudes ia ON sm.response_id = ia.response_id
    """

    df = pd.read_sql_query(query, conn)
    conn.close()

    return df

def create_punishment_horizontal(df):
    """Create horizontal stacked bar chart for punishment experiment."""
    print("Creating horizontal punishment experiment figure...")

    # Map punishment questions and responses
    # Responses: 1=Killed, 2=Criminal court, 3=Rehabilitate, 4=Punish leaders only

    frames = {
        'No Frame': 'punishment_control',
        'many Sunni Arabs were forced\nto join ISIS in order to\nprotect their own lives': 'punishment_protection',
        'many Sunni Arabs joined ISIS\nbecause they had been repressed\nby the central government in Baghdad': 'punishment_repression',
        'ISIS is responsible for\nmany horrific atrocities\nagainst civilians': 'punishment_atrocity'
    }

    response_labels = {
        1: 'Killed',
        2: 'Criminal Court',
        3: 'Rehabilitated',
        4: 'Punish Leaders Only'
    }

    # Collect data
    plot_data = []
    for frame_label, col in frames.items():
        responses = df[col].dropna()
        total = len(responses)

        # Count responses
        counts = {}
        for response_val in [1, 2, 3, 4]:
            counts[response_val] = (responses == response_val).sum()

        # Calculate percentages (should sum to 100% for valid responses)
        total_counted = sum(counts.values())

        row_data = {'frame': frame_label, 'n': total}
        for response_val in [1, 2, 3, 4]:
            pct = (counts[response_val] / total_counted * 100) if total_counted > 0 else 0
            row_data[response_labels[response_val]] = pct

        plot_data.append(row_data)

        # Debug: print to verify percentages sum to 100
        pct_sum = sum([row_data[response_labels[i]] for i in [1, 2, 3, 4]])
        print(f"{frame_label}: {pct_sum:.1f}%")

    plot_df = pd.DataFrame(plot_data)

    # Create horizontal stacked bar chart
    fig, ax = plt.subplots(figsize=(12, 7))

    frame_order = [
        'No Frame',
        'many Sunni Arabs were forced\nto join ISIS in order to\nprotect their own lives',
        'many Sunni Arabs joined ISIS\nbecause they had been repressed\nby the central government in Baghdad',
        'ISIS is responsible for\nmany horrific atrocities\nagainst civilians'
    ]

    response_order = ['Killed', 'Criminal Court', 'Rehabilitated', 'Punish Leaders Only']
    colors = ['#e74c3c', '#f39c12', '#2ecc71', '#3498db']

    # Create stacked bars
    y_pos = np.arange(len(frame_order))
    left = np.zeros(len(frame_order))

    for i, response in enumerate(response_order):
        values = [plot_df[plot_df['frame'] == frame][response].values[0]
                  for frame in frame_order]

        bars = ax.barh(y_pos, values, left=left,
                       label=response, color=colors[i],
                       edgecolor='white', linewidth=1, height=0.6)

        # Add percentage labels
        for j, (bar, val) in enumerate(zip(bars, values)):
            if val > 4:  # Only label if > 4%
                ax.text(left[j] + val/2, bar.get_y() + bar.get_height()/2,
                       f'{val:.0f}%', ha='center', va='center',
                       fontsize=9, fontweight='bold',
                       color='white' if i in [0, 3] else 'black')

        left += values

    # Set labels
    ax.set_yticks(y_pos)
    ax.set_yticklabels(frame_order, fontsize=12)
    ax.set_xlabel('Percentage of Respondents', fontsize=12, fontweight='bold')
    ax.set_title('After the war, what would you like to see happen to the Sunni Arabs that supported ISIS?',
                 fontsize=13, fontweight='bold', pad=35)

    # Add legend below title
    ax.legend(loc='upper center', bbox_to_anchor=(0.5, 1.05),
              ncol=4, frameon=True, fontsize=12)

    # Add "You may have heard that..." text
    # Position above "ISIS is responsible" label (y=3)
    # Place it at y=3.3 to be visually above that label
    ax.text(-0.01, 3.3, 'You may have heard that...',
           transform=ax.get_yaxis_transform(),
           ha='right', va='center', fontsize=13, style='italic',
           fontweight='bold', color='#2c5aa0')

    # Add dashed line to separate "No Frame" from treatment conditions (5x longer)
    # Positioned halfway between "No Frame" (y=0) and "Forced to join" (y=1)
    separator_y = 0.5
    ax.plot([-10, 0], [separator_y, separator_y],
            color='#666666', linestyle='--', linewidth=1.5,
            clip_on=False, zorder=10)

    # Add sample sizes
    for i, frame in enumerate(frame_order):
        n = plot_df[plot_df['frame'] == frame]['n'].values[0]
        ax.text(101, y_pos[i], f'n={n}', ha='left', va='center',
                fontsize=8, style='italic', color='#666666')

    # Formatting
    ax.spines['top'].set_visible(False)
    ax.spines['right'].set_visible(False)
    ax.set_xlim(0, 105)
    ax.grid(axis='x', alpha=0.3, linestyle='--')

    # Create output directory
    output_dir = os.path.join(BASE_DIR, 'figures/Outcomes')
    os.makedirs(output_dir, exist_ok=True)
    
    plt.tight_layout()
    output_path = os.path.join(output_dir, 'figure8_punishment_experiment_horizontal.png')
    plt.savefig(output_path, dpi=300, bbox_inches='tight')
    plt.savefig(output_path.replace('.png', '.pdf'), bbox_inches='tight')
    print(f"Saved: {output_path}")
    return plot_df

if __name__ == '__main__':
    df = load_data()
    result = create_punishment_horizontal(df)
    print("\nPercentage distributions:")
    print(result.to_string(index=False))
