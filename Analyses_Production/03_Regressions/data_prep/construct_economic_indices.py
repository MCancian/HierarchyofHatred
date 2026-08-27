import sqlite3
import pandas as pd
import numpy as np
from sklearn.decomposition import PCA
import os

# Path setup for scripts 3 levels deep (data_prep/ is inside 03_Regressions/)
SCRIPT_DIR = os.path.dirname(os.path.abspath(__file__))
BASE_DIR = os.path.join(SCRIPT_DIR, '../../..')

# Define paths
# Database generated from survey data (see Setup/DATABASE_DOCUMENTATION.md)
DB_PATH = os.path.join(BASE_DIR, 'Survey_Data/peshmerga_survey.db')
OUTPUT_CSV = os.path.join(BASE_DIR, 'Analyses_Production/03_Regressions/Controls/economic_indices.csv')

# The output directory is not tracked by git (git cannot store an empty
# directory), so create it on first run.
os.makedirs(os.path.dirname(OUTPUT_CSV), exist_ok=True)

def load_data():
    conn = sqlite3.connect(DB_PATH)

    # Query to join necessary tables
    query = """
    SELECT
        m.response_id,
        b.salary_adequacy,
        b.rank,
        b.household_size,
        b.household_rooms,
        h.assets_owned
    FROM survey_metadata m
    LEFT JOIN background b ON m.response_id = b.response_id
    LEFT JOIN household_assets h ON m.response_id = h.response_id
    """

    df = pd.read_sql_query(query, conn)
    conn.close()
    return df

def parse_assets(df):
    # Asset codes 1-22
    asset_cols = []
    for i in range(1, 23):
        col_name = f'asset_{i}'
        asset_cols.append(col_name)
        # Check if the asset ID is in the comma-separated string
        # We need to be careful with string matching (e.g. "1" vs "11")
        # Best way is to split the string into a list

        def has_asset(x, asset_id):
            if x is None or not isinstance(x, str):
                return 0
            # Split by comma and strip whitespace
            assets = [a.strip() for a in x.split(',')]
            # Check if asset_id is in the list (as string)
            return 1 if str(asset_id) in assets else 0

        df[col_name] = df['assets_owned'].apply(lambda x: has_asset(x, i))

    return df, asset_cols

def calculate_asset_sum_indices(df, asset_cols):
    # Proposal 1: Asset Accumulation Index (Sum)
    df['asset_sum_index'] = df[asset_cols].sum(axis=1)

    # Sub-indices
    # 1. Basic Infrastructure: Running water (15), Indoor toilet (16), Central heating/air (17)
    basic_infra_cols = ['asset_15', 'asset_16', 'asset_17']
    df['asset_basic_infra_index'] = df[basic_infra_cols].sum(axis=1)

    # 2. Modern/Tech Assets: Smartphone (9), Computer (6), Tablet (12), Internet (14), LCD TV (13)
    # Note: Survey text also lists: Phone (landline) (1), Cellphone (not smart) (7), Digital camera (11)
    # I will stick to the "Modern/Tech" definition provided in the proposal
    tech_cols = ['asset_9', 'asset_6', 'asset_12', 'asset_14', 'asset_13']
    df['asset_tech_index'] = df[tech_cols].sum(axis=1)

    # 3. Capital/Property: Land (20), House (22), Apartment (21), Livestock (19), Rifle (18)
    capital_cols = ['asset_20', 'asset_22', 'asset_21', 'asset_19', 'asset_18']
    df['asset_capital_index'] = df[capital_cols].sum(axis=1)

    return df

def calculate_pca_wealth_factor(df, asset_cols):
    # Proposal 2: PCA Wealth Factor
    # We need to handle potential missing data if any rows have no asset info at all?
    # The parse_assets function returns 0 if None, which assumes "no assets" if missing.
    # This is a reasonable assumption for this type of survey data unless the whole section was skipped.

    pca = PCA(n_components=1)
    # Fit PCA on the binary asset columns
    pca_result = pca.fit_transform(df[asset_cols])

    # Store the first principal component
    df['wealth_pca_score'] = pca_result[:, 0]

    # Explained variance
    explained_variance = pca.explained_variance_ratio_[0]
    print(f"PCA Component 1 Explained Variance: {explained_variance:.4f}")

    return df

def calculate_subjective_security(df):
    # Proposal 3: Subjective Economic Security Score
    # Q1.13: 1=Very well, 2=Mostly well, 3=Not very well, 5=Not at all well
    # Reverse code:
    # 1 -> 4 (Very well)
    # 2 -> 3 (Mostly well)
    # 3 -> 2 (Not very well)
    # 5 -> 1 (Not at all well)

    def reverse_code_salary(x):
        if pd.isna(x):
            return np.nan
        if x == 1: return 4
        if x == 2: return 3
        if x == 3: return 2
        if x == 5: return 1
        return np.nan # Handle unexpected values

    df['subjective_salary_adequacy'] = df['salary_adequacy'].apply(reverse_code_salary)

    # Composite with Rank?
    # Rank: 1=Soldier, 2=NCO, 3=Officer, 4=Commander
    # We can normalize both and sum them, or just keep them separate.
    # The proposal suggested "Composite score of Status + Security".
    # Let's create a simple standardized sum.

    # Standardize salary adequacy
    sal_mean = df['subjective_salary_adequacy'].mean()
    sal_std = df['subjective_salary_adequacy'].std()
    df['z_salary'] = (df['subjective_salary_adequacy'] - sal_mean) / sal_std

    # Standardize rank (treating as ordinal/interval for this rough index)
    rank_mean = df['rank'].mean()
    rank_std = df['rank'].std()
    df['z_rank'] = (df['rank'] - rank_mean) / rank_std

    df['subjective_security_composite'] = df['z_salary'] + df['z_rank']

    return df

def calculate_household_density(df):
    # Proposal 4: Household Density
    # Density = Household Size / Number of Rooms

    # Handle division by zero or missing values
    def calc_density(row):
        size = row['household_size']
        rooms = row['household_rooms']

        if pd.isna(size) or pd.isna(rooms):
            return np.nan

        if rooms == 0:
            return np.nan  # Avoid division by zero, though 0 rooms is unlikely/error

        return size / rooms

    df['household_density'] = df.apply(calc_density, axis=1)

    # Construct a simple material disadvantage index combining wealth and crowding.
    # Higher values indicate greater material disadvantage (low wealth, high density).
    if 'wealth_pca_score' in df.columns:
        # Standardize wealth_pca_score and household_density
        w_mean, w_std = df['wealth_pca_score'].mean(), df['wealth_pca_score'].std()
        d_mean, d_std = df['household_density'].mean(), df['household_density'].std()

        # Guard against zero std
        if w_std == 0 or pd.isna(w_std):
            z_wealth = df['wealth_pca_score'] - w_mean
        else:
            z_wealth = (df['wealth_pca_score'] - w_mean) / w_std

        if d_std == 0 or pd.isna(d_std):
            z_density = df['household_density'] - d_mean
        else:
            z_density = (df['household_density'] - d_mean) / d_std

        # Material disadvantage: high when wealth is low and density is high
        df['material_disadvantage_index'] = (-z_wealth) + z_density

    return df

def main():
    print("Loading data...")
    df = load_data()
    print(f"Loaded {len(df)} records.")

    print("Parsing assets...")
    df, asset_cols = parse_assets(df)

    print("Calculating Asset Sum Indices (Proposal 1)...")
    df = calculate_asset_sum_indices(df, asset_cols)

    print("Calculating PCA Wealth Factor (Proposal 2)...")
    df = calculate_pca_wealth_factor(df, asset_cols)

    print("Calculating Subjective Security (Proposal 3)...")
    df = calculate_subjective_security(df)

    print("Calculating Household Density (Proposal 4)...")
    df = calculate_household_density(df)

    # Select columns to export
    export_cols = [
        'response_id',
        'asset_sum_index',
        'asset_basic_infra_index',
        'asset_tech_index',
        'asset_capital_index',
        'wealth_pca_score',
        'subjective_salary_adequacy',
        'subjective_security_composite',
    'household_density',
    'material_disadvantage_index'
    ]

    print(f"Saving to {OUTPUT_CSV}...")
    df[export_cols].to_csv(OUTPUT_CSV, index=False)
    print("Done.")

if __name__ == "__main__":
    main()
