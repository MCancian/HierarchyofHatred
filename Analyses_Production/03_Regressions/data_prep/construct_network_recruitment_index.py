#!/usr/bin/env python3
import os
import sqlite3
import pandas as pd
import numpy as np
from sklearn.decomposition import PCA
from sklearn.preprocessing import StandardScaler
import matplotlib.pyplot as plt

# Setup paths
SCRIPT_DIR = os.path.dirname(os.path.abspath(__file__))
BASE_DIR = os.path.join(SCRIPT_DIR, '../../..')
DB_PATH = os.path.join(BASE_DIR, 'Survey_Data/peshmerga_survey.db')
# Read the identity/military controls directly rather than master_controls.csv:
# master_controls.csv is built by construct_master_controls.py, which in turn
# consumes this script's output, so reading it here would be circular. The only
# columns needed below are tribal_identity and family_any_in_unit, both of which
# originate in controls_identity_military.csv.
MASTER_CONTROLS = os.path.join(BASE_DIR, 'Analyses_Production/03_Regressions/Controls/controls_identity_military.csv')
OUTPUT_PATH = os.path.join(BASE_DIR, 'Analyses_Production/03_Regressions/Controls/network_recruitment_index.csv')

# The output directory is not tracked by git (git cannot store an empty
# directory), so create it on first run.
os.makedirs(os.path.dirname(OUTPUT_PATH), exist_ok=True)
# Diagnostics figures live in figures/Diagnostics/ (where the tracked references are)
FIGURES_DIR = os.path.join(BASE_DIR, 'figures/Diagnostics')
os.makedirs(FIGURES_DIR, exist_ok=True)

# Variables for PCA
NETWORK_VARS = [
    'tribal_identity',
    'platoon_commander_same_tribe',
    'knew_platoon_commander',
    'knew_platoon_members',
    'had_friends_before',
    'brigade_commander_knows',
    'family_any_in_unit'
]

def load_data():
    """Load master controls and recruitment data."""
    df_controls = pd.read_csv(MASTER_CONTROLS)

    with sqlite3.connect(DB_PATH) as con:
        # Get recruitment variables
        recruitment_df = pd.read_sql_query(
            f"""SELECT response_id,
                   platoon_commander_same_tribe,
                   knew_platoon_commander,
                   knew_platoon_members,
                   had_friends_before,
                   brigade_commander_knows
               FROM unit_recruitment""", con)

    # Merge
    df = pd.merge(df_controls, recruitment_df, on='response_id', how='left')

    # Convert to numeric and binary
    for var in NETWORK_VARS:
        if var in df.columns:
            df[var] = pd.to_numeric(df[var], errors='coerce')
            # Binarize (assuming 1 = yes, anything else = no)
            df[var] = (df[var] == 1).astype(float)

    return df

def run_pca(df):
    """Run PCA on network recruitment variables."""

    # Subset to complete cases
    df_pca = df[['response_id'] + NETWORK_VARS].dropna()
    print(f"Complete cases for PCA: {len(df_pca)}/{len(df)}")

    X = df_pca[NETWORK_VARS].values

    # Standardize (even though all binary, ensures equal weighting)
    scaler = StandardScaler()
    X_scaled = scaler.fit_transform(X)

    # Run PCA
    pca = PCA()
    pca.fit(X_scaled)

    # Extract first component
    pc1 = pca.transform(X_scaled)[:, 0]

    # Create output dataframe
    df_out = pd.DataFrame({
        'response_id': df_pca['response_id'],
        'network_recruitment_index': pc1
    })

    # Diagnostics
    print("\n" + "="*60)
    print("PCA DIAGNOSTICS: Network Recruitment Index")
    print("="*60)
    print(f"\nVariance explained by PC1: {pca.explained_variance_ratio_[0]:.3f}")
    print(f"Cumulative variance (PC1-PC3): {pca.explained_variance_ratio_[:3].sum():.3f}")

    print("\nComponent Loadings (PC1):")
    for var, loading in zip(NETWORK_VARS, pca.components_[0]):
        print(f"  {var:35s}: {loading:+.3f}")

    # Scree plot
    plt.figure(figsize=(10, 6))
    plt.plot(range(1, len(pca.explained_variance_ratio_) + 1),
             pca.explained_variance_ratio_, 'bo-')
    plt.xlabel('Principal Component')
    plt.ylabel('Variance Explained')
    plt.title('Scree Plot: Network Recruitment Variables')
    plt.grid(True, alpha=0.3)
    plt.savefig(os.path.join(FIGURES_DIR, 'network_recruitment_pca_scree.png'),
                dpi=300, bbox_inches='tight')
    plt.close()

    # Loadings plot
    fig, ax = plt.subplots(figsize=(10, 6))
    y_pos = np.arange(len(NETWORK_VARS))
    loadings = pca.components_[0]
    colors = ['blue' if l > 0 else 'red' for l in loadings]
    ax.barh(y_pos, loadings, color=colors, alpha=0.7)
    ax.set_yticks(y_pos)
    ax.set_yticklabels(NETWORK_VARS)
    ax.set_xlabel('Loading on PC1')
    ax.set_title(f'Network Recruitment Index Loadings\n(Variance Explained: {pca.explained_variance_ratio_[0]:.1%})')
    ax.axvline(0, color='black', linewidth=0.5)
    plt.tight_layout()
    plt.savefig(os.path.join(FIGURES_DIR, 'network_recruitment_pca_loadings.png'),
                dpi=300, bbox_inches='tight')
    plt.close()

    return df_out, pca

def main():
    print("Constructing Network Recruitment Index via PCA...")

    # Load data
    df = load_data()

    # Run PCA
    df_index, pca = run_pca(df)

    # Save
    df_index.to_csv(OUTPUT_PATH, index=False)
    print(f"\n✓ Saved: {OUTPUT_PATH}")
    print(f"✓ Figures: network_recruitment_pca_scree.png, network_recruitment_pca_loadings.png")

if __name__ == '__main__':
    main()
