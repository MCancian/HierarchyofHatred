#!/usr/bin/env python3
"""
Visualization: Desire to Kill Comparison (WWII vs Peshmerga)
Compares attitudes toward killing enemy soldiers across WWII and modern conflict.

Generates Figure 2 for the paper.
"""

import matplotlib
matplotlib.use('Agg')  # Non-interactive backend
import matplotlib.pyplot as plt
import pandas as pd
import numpy as np
import os

# Paths relative to this script (2 levels deep: Analyses_Production/01_Outcomes/)
SCRIPT_DIR = os.path.dirname(os.path.abspath(__file__))
BASE_DIR = os.path.join(SCRIPT_DIR, '../..')

# Data
# Stouffer data provided by user
stouffer_japanese = {
    'Really like to kill': 44,
    'Part of job (neutral)': 32,
    'Part of job (feel bad)': 18,
    'Should not kill': 4,
    'No response': 4  # Sums to 102? User provided these numbers.
}

stouffer_german = {
    'Really like to kill': 6,
    'Part of job (neutral)': 52,
    'Part of job (feel bad)': 34,
    'Should not kill': 6,
    'No response': 2
}

# Daesh data from inspect_killing_daesh.py
# 1: Really like
# 2: Part of job (neutral)
# 3: Part of job (feel bad)
# 4: Should not kill
# 5: No response
# NaN: Missing - treating as No response for comparison or excluding?
# Let's calculate percentages based on total N=2301 to be consistent with "No response" category
# Or should we exclude NaN?
# Stouffer's "No response" is likely explicit.
# Let's combine 5 and NaN for "No response" to account for all respondents, 
# or just use the valid responses if we want to match "No response" as an explicit category.
# Given the high number of NaNs (51) vs 5 (34), let's group them or just use 5.
# Let's stick to the counts provided:
daesh_counts = {
    1: 1330,
    2: 490,
    3: 307,
    4: 89,
    5: 34
}
# NaNs = 51. Total = 2301.
# If we include NaNs in "No response": 34 + 51 = 85.
# Let's calculate percentages.
total_daesh = 2301
daesh_pct = {
    'Really like to kill': (1330 / total_daesh) * 100,
    'Part of job (neutral)': (490 / total_daesh) * 100,
    'Part of job (feel bad)': (307 / total_daesh) * 100,
    'Should not kill': (89 / total_daesh) * 100,
    'No response': ((34 + 51) / total_daesh) * 100
}

# Prepare DataFrame for plotting
categories = [
    '"I would really like to kill a BLANK"',
    '"I would feel that it was part of the job, without either liking or disliking it"',
    '"I would feel that it was part of the job, but would still feel bad about killing a man even if he was a BLANK"',
    '"I would feel I should not kill anyone, even a BLANK"',
    'No response'
]
targets = ['Japanese Soldier\n(US WWII)', 'German Soldier\n(US WWII)', 'ISIS Combatant\n(Peshmerga)']

data = {
    '"I would really like to kill a BLANK"': [stouffer_japanese['Really like to kill'], stouffer_german['Really like to kill'], daesh_pct['Really like to kill']],
    '"I would feel that it was part of the job, without either liking or disliking it"': [stouffer_japanese['Part of job (neutral)'], stouffer_german['Part of job (neutral)'], daesh_pct['Part of job (neutral)']],
    '"I would feel that it was part of the job, but would still feel bad about killing a man even if he was a BLANK"': [stouffer_japanese['Part of job (feel bad)'], stouffer_german['Part of job (feel bad)'], daesh_pct['Part of job (feel bad)']],
    '"I would feel I should not kill anyone, even a BLANK"': [stouffer_japanese['Should not kill'], stouffer_german['Should not kill'], daesh_pct['Should not kill']],
    'No response': [stouffer_japanese['No response'], stouffer_german['No response'], daesh_pct['No response']]
}

df = pd.DataFrame(data, index=targets)

# Plotting
fig, ax = plt.subplots(figsize=(10, 8))

# Colors
colors = ['#d73027', '#fc8d59', '#fee090', '#91bfdb', '#e0e0e0'] # Red to Blue diverging-ish, Grey for No response
# Adjust colors to match sentiment:
# Really like to kill: Red
# Part of job (neutral): Orange/Yellow
# Part of job (feel bad): Light Blue/Green?
# Should not kill: Blue
# No response: Grey

colors = ['#d7191c', '#fdae61', '#abd9e9', '#2c7bb6', '#bababa']

bottom = np.zeros(len(targets))

for i, cat in enumerate(categories):
    values = df[cat].values
    ax.bar(targets, values, bottom=bottom, label=cat, color=colors[i], edgecolor='white', width=0.6)
    
    # Add labels
    for j, v in enumerate(values):
        if v >= 3: # Only label if segment is large enough
            ax.text(j, bottom[j] + v/2, f'{v:.1f}%', ha='center', va='center', fontsize=9, color='black' if i in [1, 2] else 'white')
            
    bottom += values

ax.set_ylabel('Percentage')
ax.set_title('Desire to Kill Outgroup Members: WWII vs. ISIS War')
ax.set_ylim(0, 105) # Give some space

# Place legend below the plot
ax.legend(loc='upper center', bbox_to_anchor=(0.5, -0.15), fontsize=9, ncol=1, frameon=True)

plt.tight_layout()
output_path = os.path.join(BASE_DIR, 'figures/Outcomes/desire_to_kill_comparison.png')
plt.savefig(output_path, dpi=300)
print(f"Saved figure to {output_path}")

# Print the calculated Daesh percentages for verification
print("Daesh Percentages:")
for cat, val in daesh_pct.items():
    print(f"{cat}: {val:.1f}%")
