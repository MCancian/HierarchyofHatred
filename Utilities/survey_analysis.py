import sqlite3
import pandas as pd
import statsmodels.api as sm
import os
import sys
import numpy as np

# Path setup for scripts in Utilities/
SCRIPT_DIR = os.path.dirname(os.path.abspath(__file__))
BASE_DIR = os.path.join(SCRIPT_DIR, '..')

# Add Utilities to path (redundant if running from here, but good practice)
sys.path.append(os.path.join(BASE_DIR, 'Utilities'))
from utils import save_summary_to_file

# Use absolute paths relative to BASE_DIR
DB_PATH = os.path.join(BASE_DIR, 'Survey_Data/peshmerga_survey.db')
MASTER_CONTROLS_CSV = os.path.join(BASE_DIR, 'Analyses_Production/03_Regressions/Controls/master_controls.csv')


def load_outcomes():
    """Load outcome variables from the database.

    - Willingness to provide medical aid: 5.4.SA (help_sunni_collaborator)
    - Feelings about killing a Daesh fighter: 3.12 (feeling_killing_daesh)
    - Clustering variable: team from survey_metadata (5 enumeration teams)
    - Victimization measures: victimized_by_groups (2.16), family_killed_civil_war (3.19)
    """
    conn = sqlite3.connect(DB_PATH)
    query = """
    SELECT
        ia.response_id,
        ia.help_displaced_sunni,
        ia.help_sunni_collaborator,
        ia.help_local_daesh,
        ia.help_other_peshmerga,
        ia.help_foreign_daesh,
        ia.why_arabs_joined_daesh,
        ia.sunni_support_2014,
        ia.sunni_support_now,
        ia.punishment_daesh_supporters_coerced,
        ia.punishment_daesh_supporters_atr,
        ia.punishment_daesh_supporters_rep,
        ia.punishment_daesh_supporters_no,
        tc.feeling_killing_daesh,
        smd.cluster,
        smd.team,
        ur.victimized_by_groups,
        tc.family_killed_civil_war,
        b.group_identities,
        b.grew_up_location,
        b.governorate_grew_up
    FROM intergroup_attitudes ia
    LEFT JOIN training_combat tc ON ia.response_id = tc.response_id
    LEFT JOIN survey_metadata smd ON ia.response_id = smd.response_id
    LEFT JOIN unit_recruitment ur ON ia.response_id = ur.response_id
    LEFT JOIN background b ON ia.response_id = b.response_id
    """
    df = pd.read_sql_query(query, conn)
    conn.close()
    return df


def prepare_data():
    outcomes = load_outcomes()
    controls = pd.read_csv(MASTER_CONTROLS_CSV)

    # Merge on response_id
    df = outcomes.merge(controls, on='response_id', how='inner')

    # Consolidate medical aid experiment conditions into a single outcome and a scenario variable
    # Conditions:
    # 1. help_displaced_sunni
    # 2. help_sunni_collaborator
    # 3. help_local_daesh
    # 4. help_other_peshmerga
    # 5. help_foreign_daesh

    # Create 'medical_aid' from whichever column is non-null
    # Create 'scenario' to indicate which condition

    conditions = [
        ('Displaced Sunni', 'help_displaced_sunni'),
        ('Sunni Collaborator', 'help_sunni_collaborator'),
        ('Local ISIS Fighter', 'help_local_daesh'),
        ('Other Peshmerga', 'help_other_peshmerga'),
        ('Foreign ISIS Fighter', 'help_foreign_daesh')
    ]

    df['medical_aid'] = np.nan
    df['scenario'] = np.nan
    df['scenario'] = df['scenario'].astype(object)

    for label, col in conditions:
        mask = df[col].notna()
        df.loc[mask, 'medical_aid'] = df.loc[mask, col]
        df.loc[mask, 'scenario'] = label

    # Consolidate punishment experiment conditions
    # Conditions:
    # 1. punishment_daesh_supporters_coerced (Coerced/forced to join frame)
    # 2. punishment_daesh_supporters_atr (Atrocity reminder)
    # 3. punishment_daesh_supporters_rep (Repressed by Baghdad)
    # 4. punishment_daesh_supporters_no (No info/Control)

    punishment_conditions = [
        ('Coerced', 'punishment_daesh_supporters_coerced'),
        ('Atrocity', 'punishment_daesh_supporters_atr'),
        ('Repressed', 'punishment_daesh_supporters_rep'),
        ('Control', 'punishment_daesh_supporters_no')
    ]

    # These columns hold multi-select responses such as '2,3' alongside plain
    # integers, so they must be object dtype. pandas <3 silently upcast from
    # float64 on assignment; pandas >=3 raises instead.
    df['punishment_score'] = pd.Series(np.nan, index=df.index, dtype=object)
    df['punishment_scenario'] = pd.Series(np.nan, index=df.index, dtype=object)

    for label, col in punishment_conditions:
        mask = df[col].notna()
        df.loc[mask, 'punishment_score'] = df.loc[mask, col]
        df.loc[mask, 'punishment_scenario'] = label

    # Recode outcomes as needed
    # 5.4.SA: Very Likely (1), Somewhat Likely (2), Not likely (3), Not at all likely (4)
    # Treat as ordered 1-4 directly for ordered logit.
    # Note: medical_aid is already set above.

    # 3.12 feelings about killing: we define binary outcome for "would really like to kill" (1) vs others
    # Keep NaN if original is NaN
    df['like_to_kill'] = np.where(df['feeling_killing_daesh'].notna(),
                                  (df['feeling_killing_daesh'] == 1).astype('int64'),
                                  np.nan)

    # Belief index: ISIS evil/ideology reasons (Q5.1 why_arabs_joined_daesh)
    # Index = (political goals + evil people + defend Sunni identity + agreed with ideology) / total reasons given

    def parse_reasons(value: str):
        if pd.isna(value) or value is None or str(value).strip() == '':
            return []
        return [r.strip() for r in str(value).split(',') if r.strip() and r.strip() != 'nan']

    evil_ideology_codes = {'1', '2', '8', '10'}

    reasons_list = df['why_arabs_joined_daesh'].apply(parse_reasons)
    df['total_reasons'] = reasons_list.apply(len)
    df['isis_evil_ideology_index'] = np.where(
        df['total_reasons'] > 0,
        reasons_list.apply(lambda rs: sum(1 for r in rs if r in evil_ideology_codes)) / df['total_reasons'],
        np.nan,
    )

    # Belief consistency: same response for Q5.2 (sunni_support_2014) and Q5.3 (sunni_support_now)
    # 1 if both non-missing and exactly equal, else 0; NaN if either is missing.
    df['same_sunni_support_q52_q53'] = np.where(
        df['sunni_support_2014'].notna() & df['sunni_support_now'].notna(),
        (df['sunni_support_2014'] == df['sunni_support_now']).astype('int64'),
        np.nan,
    )

    # Outgroup_Fixedness: respondents who believe >75% of Sunni Arabs supported Daesh in 2014 AND now
    # These are those who answered "1" (Over 75%) for both Q5.2 and Q5.3
    # This represents belief that outgroup political support is fixed and unchanging—
    # measuring perceived fixedness of outgroup characteristics
    df['outgroup_fixedness'] = np.where(
        df['sunni_support_2014'].notna() & df['sunni_support_now'].notna(),
        ((df['sunni_support_2014'] == 1) & (df['sunni_support_now'] == 1)).astype('int64'),
        np.nan,
    )

    # Victimization measures
    # 2.16 victimized_by_groups: multi-select codes (Daesh, Baathists, Iraqi Army, Hashd, AQI, other)
    def has_victim_group(code: int, value: str) -> int:
        if value is None or not isinstance(value, str):
            return 0
        parts = [p.strip() for p in value.split(',') if p.strip()]
        return 1 if str(code) in parts else 0

    # 1: Daesh, 2: Baathist regime, 3: Iraqi Army after 2003, 4: Hashd, 5: AQI, 6: other, 7: none
    df['victim_daesh'] = df['victimized_by_groups'].apply(lambda x: has_victim_group(1, x)).astype('int64')
    df['victim_baath'] = df['victimized_by_groups'].apply(lambda x: has_victim_group(2, x)).astype('int64')
    df['victim_iraqi_army'] = df['victimized_by_groups'].apply(lambda x: has_victim_group(3, x)).astype('int64')
    df['victim_hashd'] = df['victimized_by_groups'].apply(lambda x: has_victim_group(4, x)).astype('int64')
    df['victim_aqi'] = df['victimized_by_groups'].apply(lambda x: has_victim_group(5, x)).astype('int64')
    df['victim_other_group'] = df['victimized_by_groups'].apply(lambda x: has_victim_group(6, x)).astype('int64')

    # Any victimization indicator
    df['victim_any'] = (
        df['victim_daesh']
        + df['victim_baath']
        + df['victim_iraqi_army']
        + df['victim_hashd']
        + df['victim_aqi']
        + df['victim_other_group']
    ).gt(0).astype('int64')

    # Family killed in civil war (3.19): 1=Yes, 2=No, 3=No response
    df['family_killed_civil_war_flag'] = (df['family_killed_civil_war'] == 1).astype('int64')

    # Construct 'minority' (group_identities has any value other than 1)
    def is_minority(val):
        if pd.isna(val) or val is None or str(val).strip() == '':
            return 0
        parts = [p.strip() for p in str(val).split(',') if p.strip()]
        # Check if any part is NOT '1'
        for p in parts:
            if p != '1':
                return 1
        return 0

    df['minority'] = df['group_identities'].apply(is_minority)

    # Construct 'early_contact' (governorate_grew_up != 1, 2, or 3)
    # 1=Erbil, 2=Sulaimaniya, 3=Duhok (KRI Core)
    # Other values imply growing up in mixed/disputed areas or outside KRI
    def is_early_contact(val):
        if pd.isna(val):
            return np.nan
        try:
            v = int(float(val))
            if v not in [1, 2, 3]:
                return 1
            else:
                return 0
        except (ValueError, TypeError):
            return np.nan

    df['early_contact'] = df['governorate_grew_up'].apply(is_early_contact)

    return df


def build_design_matrix(df: pd.DataFrame):
    """Select a reasonable set of controls for the regression models.

    Here we include:
    - age, is_female
    - education_level
    - wealth_pca_score
    - subjective_security_composite
    - household_density
    - tribal_identity
    - id_kurdish, id_any_minority
    - party_member_flag
    - rank_code, years_of_service
    - coalition_trained_flag
    """
    X_vars = [
        'age',
        'is_female',
        'education_level',
        'wealth_pca_score',
        'subjective_security_composite',
        'household_density',
        'tribal_identity',
        'id_kurdish',
        'id_any_minority',
        'party_member_flag',
        'rank_code',
        'years_of_service',
        'coalition_trained_flag',
    ]

    X = df[X_vars].copy()
    # Drop rows with missing covariates
    model_df = df.dropna(subset=X_vars)
    X = model_df[X_vars]
    return model_df, X

