import sqlite3
import pandas as pd
import os

# Path setup for scripts 3 levels deep (data_prep/ is inside 03_Regressions/)
SCRIPT_DIR = os.path.dirname(os.path.abspath(__file__))
BASE_DIR = os.path.join(SCRIPT_DIR, '../../..')

# Path to the main survey database (see Setup/DATABASE_DOCUMENTATION.md)
DB_PATH = os.path.join(BASE_DIR, 'Survey_Data/peshmerga_survey.db')
OUTPUT_CSV = os.path.join(BASE_DIR, 'Analyses_Production/03_Regressions/Controls/controls_1_3_demographics.csv')

# The output directory is not tracked by git (git cannot store an empty
# directory), so create it on first run.
os.makedirs(os.path.dirname(OUTPUT_CSV), exist_ok=True)


def load_demographics():
    conn = sqlite3.connect(DB_PATH)
    query = """
    SELECT
        d.response_id,
        d.age,
        d.gender,
        b.education_level
    FROM demographics d
    LEFT JOIN background b ON d.response_id = b.response_id
    """
    df = pd.read_sql_query(query, conn)
    conn.close()
    return df


def construct_controls(df: pd.DataFrame) -> pd.DataFrame:
    """Construct core demographic controls: age, gender, education.

    - age: continuous in years (C.2)
    - gender: binary indicators for male/female (C.3)
    - education_level: original 1-6 scale (1.2)
    - high_education: indicator for secondary or higher education
    """

    # Age: keep as-is (may add transformations in downstream analysis)
    # Gender: C.3 (1=Male, 2=Female).
    df['is_male'] = (df['gender'] == 1).astype('int64')
    df['is_female'] = (df['gender'] == 2).astype('int64')

    # Education: 1-6 scale from background.education_level
    # 1: No formal schooling
    # 2: Primary completed
    # 3: Secondary completed
    # 4: Technical/Non-university post-secondary
    # 5: University completed
    # 6: Some schooling

    df['education_level'] = df['education_level'].astype('Int64')  # allow NA

    # High education indicator: secondary or higher (3,4,5) vs. 1,2,6
    df['high_education'] = df['education_level'].isin([3, 4, 5]).astype('int64')

    return df


def main():
    print("Loading demographics and background...")
    df = load_demographics()
    print(f"Loaded {len(df)} records.")

    print("Constructing demographic controls (1-3)...")
    df = construct_controls(df)

    export_cols = [
        'response_id',
        'age',
        'gender',
        'is_male',
        'is_female',
        'education_level',
        'high_education',
    ]

    print(f"Saving controls to {OUTPUT_CSV}...")
    df[export_cols].to_csv(OUTPUT_CSV, index=False)
    print("Done.")


if __name__ == '__main__':
    main()
