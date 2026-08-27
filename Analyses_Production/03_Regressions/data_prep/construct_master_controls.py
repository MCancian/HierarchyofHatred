import pandas as pd
import os
import sqlite3
import statsmodels.api as sm

# Path setup for scripts 3 levels deep (data_prep/ is inside 03_Regressions/)
SCRIPT_DIR = os.path.dirname(os.path.abspath(__file__))
BASE_DIR = os.path.join(SCRIPT_DIR, '../../..')

# Local CSVs produced by other control scripts (kept in Analyses_Production/03_Regressions/Controls/)

DEMO_CSV = os.path.join(BASE_DIR, 'Analyses_Production/03_Regressions/Controls/controls_1_3_demographics.csv')

ECON_CSV = os.path.join(BASE_DIR, 'Analyses_Production/03_Regressions/Controls/economic_indices.csv')

IDMIL_CSV = os.path.join(BASE_DIR, 'Analyses_Production/03_Regressions/Controls/controls_identity_military.csv')

NETWORK_INDEX_CSV = os.path.join(BASE_DIR, 'Analyses_Production/03_Regressions/Controls/network_recruitment_index.csv')



OUTPUT_CSV = os.path.join(BASE_DIR, 'Analyses_Production/03_Regressions/Controls/master_controls.csv')

# The output directory is not tracked by git (git cannot store an empty
# directory), so create it on first run.
os.makedirs(os.path.dirname(OUTPUT_CSV), exist_ok=True)
DB_PATH = os.path.join(BASE_DIR, 'Survey_Data/peshmerga_survey.db')


def load_csv(path: str) -> pd.DataFrame:
    if not os.path.exists(path):
        raise FileNotFoundError(f"Required file not found: {path}. Run the corresponding construct_*.py script first.")
    return pd.read_csv(path)


def main():
    print("Loading component control files...")
    demo = load_csv(DEMO_CSV)
    econ = load_csv(ECON_CSV)
    idmil = load_csv(IDMIL_CSV)

    # Load network recruitment index
    print("Loading network recruitment index...")
    network_index = load_csv(NETWORK_INDEX_CSV)

    # Load joined_alone_or_group from database
    print("Loading joined_alone_or_group from database...")
    with sqlite3.connect(DB_PATH) as con:
        recruitment_df = pd.read_sql_query(
            "SELECT response_id, joined_alone_or_group FROM unit_recruitment",
            con
        )

    # Convert to numeric and clean
    recruitment_df['joined_alone_or_group'] = pd.to_numeric(
        recruitment_df['joined_alone_or_group'], errors='coerce'
    )

    print(f"Demographic controls: {len(demo)} rows")
    print(f"Economic indices: {len(econ)} rows")
    print(f"Identity/military controls: {len(idmil)} rows")
    print(f"Network recruitment index: {len(network_index)} rows")
    print(f"Recruitment data: {len(recruitment_df)} rows")

    # Merge everything on response_id using inner joins to keep respondents present in all
    print("Merging controls on response_id...")
    merged = demo.merge(econ, on='response_id', how='inner')
    merged = merged.merge(idmil, on='response_id', how='inner')

    # Merge network index (left join to preserve all rows)
    merged = merged.merge(network_index, on='response_id', how='left')

    # Merge joined_alone_or_group (left join to preserve all rows)
    merged = merged.merge(recruitment_df, on='response_id', how='left')

    # Residualize years_of_service on age to obtain service_resid
    if 'years_of_service' in merged.columns and 'age' in merged.columns:
        valid = merged[['years_of_service', 'age']].dropna()
        if not valid.empty:
            X = sm.add_constant(valid['age'], has_constant='add')
            y = valid['years_of_service']
            model = sm.OLS(y, X).fit()
            # Predicted years_of_service for all rows with non-missing age
            X_all = sm.add_constant(merged['age'], has_constant='add')
            pred = model.predict(X_all)
            merged['service_resid'] = merged['years_of_service'] - pred
            print("Constructed service_resid (years_of_service residualized on age).")
        else:
            merged['service_resid'] = pd.NA
            print("Insufficient data to construct service_resid; column filled with NA.")
    else:
        merged['service_resid'] = pd.NA
        print("Missing age or years_of_service; service_resid set to NA.")

    print(f"Final master_controls rows: {len(merged)}")

    print(f"Saving master controls to {OUTPUT_CSV}...")
    merged.to_csv(OUTPUT_CSV, index=False)
    print("Done.")


if __name__ == '__main__':
    main()
