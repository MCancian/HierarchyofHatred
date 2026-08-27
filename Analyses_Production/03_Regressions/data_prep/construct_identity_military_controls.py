import sqlite3
import pandas as pd
import os

# Path setup for scripts 3 levels deep (data_prep/ is inside 03_Regressions/)
SCRIPT_DIR = os.path.dirname(os.path.abspath(__file__))
BASE_DIR = os.path.join(SCRIPT_DIR, '../../..')

# Path to the main survey database (see Setup/DATABASE_DOCUMENTATION.md)
DB_PATH = os.path.join(BASE_DIR, 'Survey_Data/peshmerga_survey.db')
OUTPUT_CSV = os.path.join(BASE_DIR, 'Analyses_Production/03_Regressions/Controls/controls_identity_military.csv')

# The output directory is not tracked by git (git cannot store an empty
# directory), so create it on first run.
os.makedirs(os.path.dirname(OUTPUT_CSV), exist_ok=True)


def load_identity_military() -> pd.DataFrame:
    """Load identity and military-relevant fields from the database.

    Tables used:
    - demographics (for response_id anchor if needed)
    - background (rank, religion, governorate_grew_up, identifies_with_tribe, group_identities)
    - unit_recruitment (current_unit, year_joined, victimized_by_groups)
    - family_peshmerga (family_members_peshmerga, family_in_current_unit)
    - training_combat (coalition_trained)
    - political_views (voted_2013_election, would_vote_today, party_member, which_party,
                       martyr_benefits, political_prisoner_benefits)
    """

    conn = sqlite3.connect(DB_PATH)

    query = """
    SELECT
        d.response_id,
        b.rank,
        b.religion,
        b.governorate_grew_up,
        b.identifies_with_tribe,
        b.group_identities,
        u.current_unit,
        u.year_joined,
        u.victimized_by_groups,
        f.family_members_peshmerga,
        f.family_in_current_unit,
        t.coalition_trained,
        p.voted_2013_election,
        p.would_vote_today,
        p.party_member,
        p.which_party,
        p.martyr_benefits,
        p.political_prisoner_benefits
    FROM demographics d
    LEFT JOIN background b ON d.response_id = b.response_id
    LEFT JOIN unit_recruitment u ON d.response_id = u.response_id
    LEFT JOIN family_peshmerga f ON d.response_id = f.response_id
    LEFT JOIN training_combat t ON d.response_id = t.response_id
    LEFT JOIN political_views p ON d.response_id = p.response_id
    """

    df = pd.read_sql_query(query, conn)
    conn.close()
    return df


def construct_identity_controls(df: pd.DataFrame) -> pd.DataFrame:
    """Construct identity and group embedding controls.

    Includes:
    - tribal_identity: identifies_with_tribe == 1
    - religion dummies (basic numeric code preserved; detailed dummies can be added later)
    - ethno-identity flags from group_identities (e.g., Kurdish, Arab, Christian, Yezidi)
    - party alignment indicators from political_views
    - benefit indicators for martyr and political prisoner funds
    """

    # Tribal identity (1=Yes, 2=No)
    df['tribal_identity'] = (df['identifies_with_tribe'] == 1).astype('int64')

    # Religion: keep numeric code; detailed dummies can be created downstream as needed
    df['religion_code'] = df['religion']

    # Ethno/group identities from background.group_identities (comma-separated codes)
    # Codes include: Kurdish (1), Arab (2), Christian (3), Turkman (4), etc.

    def has_group(code: int, value: str) -> int:
        if value is None or not isinstance(value, str):
            return 0
        parts = [p.strip() for p in value.split(',') if p.strip()]
        return 1 if str(code) in parts else 0

    df['id_kurdish'] = df['group_identities'].apply(lambda x: has_group(1, x)).astype('int64')
    df['id_arab'] = df['group_identities'].apply(lambda x: has_group(2, x)).astype('int64')
    df['id_christian_group'] = df['group_identities'].apply(lambda x: has_group(3, x)).astype('int64')
    df['id_turkman'] = df['group_identities'].apply(lambda x: has_group(4, x)).astype('int64')
    # A simple "any minority" flag (non-Kurdish identities among listed codes)
    df['id_any_minority'] = ((df['id_arab'] + df['id_christian_group'] + df['id_turkman']) > 0).astype('int64')

    # Party membership & alignment from political_views
    df['party_member_flag'] = (df['party_member'] == 1).astype('int64')

    # For now, keep which_party numeric code; specific party dummies can be derived later
    df['which_party_code'] = df['which_party']

    # Martyr and political prisoner benefits
    df['has_martyr_benefits'] = (df['martyr_benefits'] == 1).astype('int64')
    df['has_polprisoner_benefits'] = (df['political_prisoner_benefits'] == 1).astype('int64')

    return df


def construct_military_controls(df: pd.DataFrame, survey_year: int = 2017) -> pd.DataFrame:
    """Construct military status and career controls.

    Includes:
    - rank (numeric code)
    - unit dummies (basic: 70, 80, Zeravani, Integrated, other)
    - years_of_service based on year_joined and assumed survey_year
    - family Peshmerga indicators
    - coalition training indicator
    """

    # Rank is kept as-is; downstream models can treat as ordered categorical or continuous
    df['rank_code'] = df['rank']

    # Current unit: create a few key dummies based on documented unit codes
    # 2.1 codes: Unit 70 (1), Unit 80 (2), Integrated Brigades (3), Zeravani (4), etc.
    df['unit_70'] = (df['current_unit'] == 1).astype('int64')
    df['unit_80'] = (df['current_unit'] == 2).astype('int64')
    df['unit_integrated'] = (df['current_unit'] == 3).astype('int64')
    df['unit_zeravani'] = (df['current_unit'] == 4).astype('int64')

    # Generic indicator for being in any of the four main formal units
    df['unit_main_formal'] = ((df['unit_70'] + df['unit_80'] + df['unit_integrated'] + df['unit_zeravani']) > 0).astype('int64')

    # Years of service: survey_year - year_joined (handle missing values)
    def compute_years_of_service(y_joined):
        if pd.isna(y_joined):
            return None
        try:
            return survey_year - int(y_joined)
        except Exception:
            return None

    df['years_of_service'] = df['year_joined'].apply(compute_years_of_service)

    # Residualized service: years_of_service purged of linear association with age
    # (age is constructed in demographic controls and will be merged downstream)
    # Here we just keep the raw years_of_service; the residualization will be done
    # after merging with age in the master controls.

    # Family Peshmerga: any family members Peshmerga or in current unit
    # family_members_peshmerga and family_in_current_unit are multi-select codes
    def has_any_family(val: str) -> int:
        if val is None or not isinstance(val, str):
            return 0
        parts = [p.strip() for p in val.split(',') if p.strip()]
        # "None" is coded as 7; if only 7 present, treat as 0
        return 1 if any(p != '7' for p in parts) else 0

    df['family_any_peshmerga'] = df['family_members_peshmerga'].apply(has_any_family).astype('int64')
    df['family_any_in_unit'] = df['family_in_current_unit'].apply(has_any_family).astype('int64')

    # Coalition training
    df['coalition_trained_flag'] = (df['coalition_trained'] == 1).astype('int64')

    return df


def main():
    print("Loading identity and military fields...")
    df = load_identity_military()
    print(f"Loaded {len(df)} records.")

    print("Constructing identity/group embedding controls...")
    df = construct_identity_controls(df)

    print("Constructing military status/career controls...")
    df = construct_military_controls(df)

    export_cols = [
        'response_id',
        # Identity controls
        'tribal_identity',
        'religion_code',
        'id_kurdish',
        'id_arab',
        'id_christian_group',
        'id_turkman',
        'id_any_minority',
        'party_member_flag',
        'which_party_code',
        'has_martyr_benefits',
        'has_polprisoner_benefits',
        # Military controls
        'rank_code',
        'current_unit',
        'unit_70',
        'unit_80',
        'unit_integrated',
        'unit_zeravani',
        'unit_main_formal',
        'year_joined',
        'years_of_service',
        'family_any_peshmerga',
        'family_any_in_unit',
        'coalition_trained_flag',
    ]

    print(f"Saving identity and military controls to {OUTPUT_CSV}...")
    df[export_cols].to_csv(OUTPUT_CSV, index=False)
    print("Done.")


if __name__ == '__main__':
    main()
