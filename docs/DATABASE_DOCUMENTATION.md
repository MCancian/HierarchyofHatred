# Peshmerga Survey Database Documentation

> **Note on the public release.** This documentation describes the full survey
> database as collected. Eight fields were removed before public release because
> they could identify a survey site, an enumerator or an individual respondent.
> Rows describing them are marked **[REMOVED FROM PUBLIC RELEASE]** below and the
> corresponding columns are absent from `Survey_Data/peshmerga_survey.db`.
> `response_id` values are surrogate codes (`P0001`–`P2301`), not the original
> Qualtrics response tokens. See `make_public_db.py` for the exact
> transformation and the reason for each removal. None of the removed fields is
> used by any analysis in this repository.


## Overview

This document describes the SQL database structure created from the Peshmerga survey data. The database contains responses from 2,301 Peshmerga fighters interviewed about their experiences, backgrounds, recruitment, combat experiences, and attitudes.

**Source Files:**
- Survey Questions: `Peshmerga_Final_Survey_English.md`
- Survey Responses: `PeshJan7.xlsx`
- Database: `peshmerga_survey.db` (SQLite)

**Total Responses:** 2,301
**Survey Period:** Based on metadata in responses
**Survey Language:** Primarily Kurdish and Arabic

---

## Database Schema

The database is organized into 13 normalized tables to reduce redundancy and improve query performance:

### 1. survey_metadata
**Purpose:** Contains survey administration metadata and quality control information

| Column | Type | Description | Survey Question |
|--------|------|-------------|-----------------|
| response_id | TEXT (PK) | Surrogate respondent code P0001-P2301 (original Qualtrics token removed) | - |
| start_date | DATETIME | When survey started | -  **[REMOVED FROM PUBLIC RELEASE]** |
| end_date | DATETIME | When survey ended | -  **[REMOVED FROM PUBLIC RELEASE]** |
| user_language | TEXT | Language used for survey | - |
| location | TEXT | Location where survey conducted | E.2  **[REMOVED FROM PUBLIC RELEASE]** |
| understanding_rating | INTEGER | Respondent's ability to understand questions (1-3) | E.3 |
| honesty_rating | INTEGER | Respondent's perceived honesty (1-3) | E.4 |
| others_present | INTEGER | Were other people around? (1=Yes, 2=No) | E.5 |
| administered_in_arabic | INTEGER | Survey administered in Arabic? (1=Yes, 4=No) | Q118 |
| cluster | TEXT | Cluster identifier | - |
| enumerator | TEXT | Enumerator identifier | -  **[REMOVED FROM PUBLIC RELEASE]** |
| team | TEXT | Team identifier | - |
| district_code | TEXT | District code | - |

---

### 2. demographics
**Purpose:** Basic demographic information

| Column | Type | Description | Survey Question |
|--------|------|-------------|-----------------|
| response_id | TEXT (PK, FK) | Links to survey_metadata | - |
| consented | INTEGER | Consent to participate (1=Yes, 2=No) | C.1 |
| age | INTEGER | Age in years | C.2 |
| gender | INTEGER | Gender (1=Male, 2=Female) | C.3 |
| can_read | INTEGER | Ability to read (1=Yes, 2=No) | C.4 |

---

### 3. background
**Purpose:** Personal background, education, and living situation

| Column | Type | Description | Survey Question |
|--------|------|-------------|-----------------|
| response_id | TEXT (PK, FK) | Links to survey_metadata | - |
| rank | INTEGER | Military rank (1=Soldier, 2=NCO, 3=Officer, 4=Commander) | 1.1 |
| education_level | INTEGER | Highest education level (1-6 scale) | 1.2 |
| religion | INTEGER | Religious affiliation | 1.3 |
| governorate_grew_up | INTEGER | Governorate where grew up (1-14) | 1.5 |
| identifies_with_tribe | INTEGER | Identifies with a tribe? (1=Yes, 2=No) | 1.6.1 |
| tribe_name | TEXT | Name of tribe | 1.6.2  **[REMOVED FROM PUBLIC RELEASE]** |
| group_identities | TEXT | Group identities (comma-separated) | 1.7 |
| grew_up_location | INTEGER | Grew up in (1=City, 2=Village, 3=Town) | 1.9 |
| living_arrangements | TEXT | Who lives with when not with unit | 1.1.1 |
| household_size | INTEGER | Number of people in household | 1.11 |
| household_rooms | INTEGER | Number of rooms in household | 1.12 |
| salary_adequacy | INTEGER | How well salary provides (1=Very well to 5=Not at all) | 1.13 |
| wants_facebook_friend | INTEGER | Wants to be Facebook friends (1=Yes, 2=No) | 1.14  **[REMOVED FROM PUBLIC RELEASE]** |

**Education Level Values:**
- 1: No formal schooling
- 2: Primary schooling completed
- 3: Secondary schooling completed
- 4: Technical certificate or non-university post-secondary degree
- 5: University completed
- 6: Some schooling

---

### 4. household_assets
**Purpose:** Assets owned before joining Peshmerga (wealth indicator)

| Column | Type | Description | Survey Question |
|--------|------|-------------|-----------------|
| response_id | TEXT (PK, FK) | Links to survey_metadata | - |
| assets_owned | TEXT | Comma-separated list of asset codes | 1.8 |

**Asset Codes:**
- 1: Phone (landline)
- 2: Dishwasher
- 3: Washing machine
- 4: Refrigerator
- 5: Oven
- 6: Desktop/Laptop computer
- 7: Cellphone (not smartphone)
- 8: Credit card
- 9: Smartphone
- 10: Microwave oven
- 11: Digital camera
- 12: Tablet computer
- 13: Plasma or LCD TV
- 14: Internet connection at home
- 15: Running water
- 16: Indoor toilet
- 17: Central heating/air
- 18: Rifle
- 19: Livestock
- 20: Land
- 21: Apartment
- 22: House

---

### 5. unit_recruitment
**Purpose:** Information about military unit and how they were recruited

| Column | Type | Description | Survey Question |
|--------|------|-------------|-----------------|
| response_id | TEXT (PK, FK) | Links to survey_metadata | - |
| current_unit | INTEGER | Current unit (1=Unit 70, 2=Unit 80, etc.) | 2.1 |
| year_joined | INTEGER | Year first joined Peshmerga | 2.2 |
| knew_platoon_commander | INTEGER | Knew commander before joining (1=Personally, 2=Reputation, 3=No) | 2.3 |
| platoon_commander_same_tribe | INTEGER | Same tribe as platoon commander? (1=Yes, 2=No) | 2.3.1 |
| brigade_commander_tribal_family | INTEGER | Brigade commander from tribal leader's family? (1=Yes, 2=No) | 2.3.2 |
| previous_unit_different | INTEGER | Been in different unit? (1=Yes, 2=No) | 2.4.1 |
| previous_unit | INTEGER | Which previous unit (1-13) | 2.4.2 |
| where_joined | INTEGER | Where joined unit (1-7) | 2.5.1 |
| knew_platoon_members | INTEGER | Knew most platoon members before? (1=Yes, 2=No) | 2.7 |
| who_introduced | INTEGER | Who introduced you (1-7) | 2.8 |
| had_friends_before | INTEGER | Friends in unit before joining? (1=Yes, 2=No) | 2.11 |
| joined_alone_or_group | INTEGER | Joined alone or in group? (1=Alone, 2=Group) | 2.12 |
| list_count_6_items | INTEGER | List experiment: 6 items (includes sensitive) | 2.13.6 |
| list_count_4_items | INTEGER | List experiment: 4 items (baseline) | 2.13.4 |
| feel_safer | INTEGER | Feel safer than as civilian? (1=Yes safer, 2=No less safe, 3=No difference) | 2.14 |
| threats_if_not_join | INTEGER | Threats if didn't join? (1=Yes, 2=No) | 2.15 |
| victimized_by_groups | TEXT | Victimized by which groups (comma-separated) | 2.16 |
| others_reasons_to_join | TEXT | Why others in unit joined (comma-separated) | 2.17 |
| brigade_commander_knows | INTEGER | Does brigade commander know your name/phone? (1-3) | 2.19 |
| provided_own_gun | INTEGER | Provided own gun when joined? (1=Yes, 2=No) | 2.2.1 |
| recruitment_comments | TEXT | Additional recruitment comments | 2.18  **[REMOVED FROM PUBLIC RELEASE]** |

**Current Unit Values:**
- 1: Unit 70
- 2: Unit 80
- 3: Integrated Brigades
- 4: Zeravani
- 5: Unaffiliated
- 6: Counter-terrorism force
- 8: Bargry Firyakawtin
- 11: Volunteer

**List Experiment:** Questions 2.13.6 and 2.13.4 use list experiment methodology to measure sensitive attitudes. The difference between counts can indicate support for sensitive items (e.g., joining for salary, being offered money).

---

### 6. family_peshmerga
**Purpose:** Family members who are/were Peshmerga

| Column | Type | Description | Survey Question |
|--------|------|-------------|-----------------|
| response_id | TEXT (PK, FK) | Links to survey_metadata | - |
| family_members_peshmerga | TEXT | Family members who are/were Peshmerga (comma-separated) | 2.9 |
| family_in_current_unit | TEXT | Family members in current unit (comma-separated) | FamUnit (derived from 2.10) |

**Family Member Codes:**
- 1: Father
- 3: Brother
- 5: Cousins
- 6: Uncle
- 7: None

---

### 7. training_combat
**Purpose:** Training received and combat experiences

| Column | Type | Description | Survey Question |
|--------|------|-------------|-----------------|
| response_id | TEXT (PK, FK) | Links to survey_metadata | - |
| weeks_informal_training | REAL | Weeks of informal training (first 6 months) | 3.1 (part 1) |
| weeks_formal_training | REAL | Weeks of formal training (first 6 months) | 3.1 (part 2) |
| additional_training_promotion | INTEGER | Additional training for promotion? (1=Yes, 2=No) | 3.2 |
| coalition_trained | INTEGER | Trained by Coalition since 2014? (1=Yes, 2=No) | 3.4 |
| political_training_frequency | INTEGER | Frequency of political training (1-5) | 3.7 |
| combat_role | INTEGER | Combat role (1=Crew, 2=Rifleman, 3=Neither, 4=Both) | 3.9 |
| combat_experience_2items | INTEGER | List count: combat experiences (2 items) | 3.10.2 |
| combat_experience_3items | INTEGER | List count: combat experiences (3 items) | 3.10.3 |
| motivation_in_combat | INTEGER | Most important motivation in combat (1-13) | 3.11 |
| feeling_killing_daesh | INTEGER | Feeling about killing Daesh (1-5) | 3.12 |
| months_without_pay | REAL | Longest period without pay (months) | 3.14 |
| reasons_stayed_unpaid | TEXT | Reasons didn't leave when unpaid (comma-separated) | 3.15 |
| unit_readiness_confidence | INTEGER | Confidence in unit readiness (1-10 scale) | 3.16 |
| abolish_political_offices_yes | INTEGER | Abolish political offices? (yes treatment) | 3.17.yes |
| abolish_political_offices_no | INTEGER | Abolish political offices? (no treatment) | 3.17.no |
| integrate_peshmerga_yes | INTEGER | Integrate all Peshmerga? (yes treatment) | 3.18.yes |
| integrate_peshmerga_no | INTEGER | Integrate all Peshmerga? (no treatment) | 3.18.no |
| family_killed_civil_war | INTEGER | Family killed in civil war? (1=Yes, 2=No, 3=No response) | 3.19 |

**Political Training Frequency:**
- 1: Never
- 2: Less than once a month
- 3: Once a month
- 4: Once a week
- 5: Every day

**Motivation in Combat (3.11):**
- 1: Thoughts of ending the task
- 2: Solidarity with group ("didn't want to let friends down")
- 3: Sense of duty and self-respect
- 4: Thoughts of home and loved ones
- 5: Self-preservation ("kill or be killed")
- 6: A job to be done
- 7: Idealistic reasons ("fighting for Kurdistan")
- 8: Anger or desire for revenge
- 9: Lack of alternative ("easier to keep going")
- 10: Leadership and discipline
- 11: Desire to become a martyr
- 12: Prayer
- 13: Social pressure ("ashamed to quit")

---

### 8. combat_exposure
**Purpose:** Frequency of exposure to different types of attacks

| Column | Type | Description | Survey Question |
|--------|------|-------------|-----------------|
| response_id | TEXT (PK, FK) | Links to survey_metadata | - |
| small_arms | INTEGER | Frequency of small arms attacks (1-4) | 3.8 (part 1) |
| artillery_mortar | INTEGER | Frequency of artillery/mortar attacks (1-4) | 3.8 (part 2) |
| ied | INTEGER | Frequency of IED attacks (1-4) | 3.8 (part 3) |
| suicide_car_bomb | INTEGER | Frequency of suicide car bomb attacks (1-4) | 3.8 (part 4) |
| suicide_bomber | INTEGER | Frequency of suicide bomber attacks (1-4) | 3.8 (part 5) |

**Frequency Scale:**
- 1: Never
- 2: Once or twice
- 3: Some times
- 4: Many times

---

### 9. promotion_factors
**Purpose:** Ranking of factors important for promotion

| Column | Type | Description | Survey Question |
|--------|------|-------------|-----------------|
| response_id | TEXT (PK, FK) | Links to survey_metadata | - |
| group_assignment | INTEGER | Which ranking group (0 or 1) - experimental design | 3.3 |
| political_party_support_rank | INTEGER | Rank of political party support (1-5) | 3.3 (rank 1) |
| skill_in_job_rank | INTEGER | Rank of skill in job (1-5) | 3.3 (rank 2) |
| personal_connection_rank | INTEGER | Rank of personal connection to commander (1-5) | 3.3 (rank 3) |
| civilian_education_rank | INTEGER | Rank of civilian education (1-5) | 3.3 (rank 4) |
| time_in_service_rank | INTEGER | Rank of time in service (1-5) | 3.3 (rank 5) |

**Note:** Respondents were randomly assigned to rank these factors from most important (1) to least important (5).

---

### 10. political_views
**Purpose:** Political party affiliation and voting behavior

| Column | Type | Description | Survey Question |
|--------|------|-------------|-----------------|
| response_id | TEXT (PK, FK) | Links to survey_metadata | - |
| voted_2013_election | INTEGER | Which party voted for in 2013 (1-23) | 4.1 |
| would_vote_today | INTEGER | Would vote for today (1-21) | 4.2 |
| party_member | INTEGER | Card-carrying party member? (1=Yes, 2=No) | 4.3.1 |
| which_party | INTEGER | Which party member of (1-21) | 4.3.2 |
| voting_factors | TEXT | Important factors when voting (comma-separated) | 4.4 |
| martyr_benefits | INTEGER | Receives martyr benefits? (1=Yes, 2=No) | 4.5 |
| political_prisoner_benefits | INTEGER | Receives political prisoner benefits? (1=Yes, 2=No) | 4.6 |

**Major Parties (simplified):**
- 4 (2013) / 2 (current): Patriotic Union of Kurdistan (PUK)
- 5 (2013) / 3 (current): Movement for Change (Gorran)
- 6 (2013) / 4 (current): Kurdistan Democratic Party (KDP)

---

### 11. intergroup_attitudes
**Purpose:** Attitudes toward Daesh, Sunni Arabs, and punishment for violations

| Column | Type | Description | Survey Question |
|--------|------|-------------|-----------------|
| response_id | TEXT (PK, FK) | Links to survey_metadata | - |
| why_arabs_joined_daesh | TEXT | Reasons Arabs joined Daesh (comma-separated) | 5.1 |
| sunni_support_2014 | INTEGER | % Sunni Arabs supported Daesh in 2014 (1-4) | 5.2 |
| sunni_support_now | INTEGER | % Sunni Arabs support Daesh now (1-4) | 5.3 |
| help_sunni_collaborator | INTEGER | Likelihood to help Sunni collaborator (1-4) | 5.4.SA |
| help_local_daesh | INTEGER | Likelihood to help local Daesh fighter (1-4) | 5.4.LD |
| help_other_peshmerga | INTEGER | Likelihood to help other Peshmerga (1-4) | 5.4.P |
| help_foreign_daesh | INTEGER | Likelihood to help foreign Daesh fighter (1-4) | 5.4.FD |
| punishment_daesh_supporters_pro | INTEGER | Punishment for supporters (protection frame) (1-4) | 5.10.Pro |
| punishment_daesh_supporters_atr | INTEGER | Punishment for supporters (atrocity frame) (1-4) | 5.10.Atr |
| punishment_daesh_supporters_rep | INTEGER | Punishment for supporters (repression frame) (1-4) | 5.10.Rep |
| punishment_daesh_supporters_no | INTEGER | Punishment for supporters (no frame) (1-4) | 5.10.no |
| feelings_unit70_beating | INTEGER | Feelings about Unit 70 beating civilians (1-6) | 5.5.70 |
| should_punish_unit70 | INTEGER | Should Unit 70 be punished? (1=Yes, 2=No) | 5.6.70 |
| punishment_unit70 | INTEGER | Appropriate punishment for Unit 70 (1-4) | 5.7.70 |
| feelings_unit80_beating | INTEGER | Feelings about Unit 80 beating civilians (1-6) | 5.5.80 |
| should_punish_unit80 | INTEGER | Should Unit 80 be punished? (1=Yes, 2=No) | 5.6.80 |
| punishment_unit80 | INTEGER | Appropriate punishment for Unit 80 (1-4) | 5.7.80 |
| feelings_pesh_beating | INTEGER | Feelings about Peshmerga beating civilians (1-6) | 5.5.P |
| should_punish_pesh | INTEGER | Should Peshmerga be punished? (1=Yes, 2=No) | 5.6.P |
| punishment_pesh | INTEGER | Appropriate punishment for Peshmerga (1-4) | 5.7.P |
| feelings_hashd_beating | INTEGER | Feelings about Hashd beating civilians (1-6) | Q146 |
| should_punish_hashd | INTEGER | Should Hashd be punished? (1=Yes, 2=No) | Q147 |
| punishment_hashd | INTEGER | Appropriate punishment for Hashd (1-4) | Q148 |

**Support % Scale (5.2, 5.3):**
- 1: Over 75%
- 2: Between 50 and 75%
- 3: Between 25 and 50%
- 4: Less than 25%

**Likelihood to Help Scale (5.4.*):**
- 1: Very Likely
- 2: Somewhat Likely
- 3: Not likely / Somewhat unlikely
- 4: Not at all likely

**Punishment Preferences (5.10.*):**
- 1: They should be killed
- 2: Tried in criminal court
- 3: Educated and rehabilitated
- 4: Punish leaders but not supporters

**Experimental Frames:** Different respondents received different framings before the punishment question:
- **Pro (Protection):** Emphasized that many were forced to join to protect their lives
- **Atr (Atrocity):** Emphasized horrific atrocities (mass killings, suicide bombings, rape)
- **Rep (Repression):** Emphasized joining due to repression by central government
- **No:** No frame provided

---

### 12. post_daesh_territory
**Purpose:** Experience in former Daesh-controlled territory

| Column | Type | Description | Survey Question |
|--------|------|-------------|-----------------|
| response_id | TEXT (PK, FK) | Links to survey_metadata | - |
| in_daesh_territory | INTEGER | Ever in Daesh-controlled territory? (1=Yes, 2=No) | 5.8.1 |
| district_kaza | INTEGER | Which administrative district (1-23) | 5.8.2 |
| district_other_text | TEXT | Other district (text entry) | 5.8.2 (option 23)  **[REMOVED FROM PUBLIC RELEASE]** |

---

### 13. services_provider
**Purpose:** Who provided services in post-Daesh territory

| Column | Type | Description | Survey Question |
|--------|------|-------------|-----------------|
| response_id | TEXT (PK, FK) | Links to survey_metadata | - |
| security_providers | TEXT | Who provided security (comma-separated) | 5.9 (row 1) |
| justice_providers | TEXT | Who provided justice (comma-separated) | 5.9 (row 2) |
| administration_providers | TEXT | Who provided administration (comma-separated) | 5.9 (row 3) |
| education_providers | TEXT | Who provided education (comma-separated) | 5.9 (row 4) |
| food_subsidies_providers | TEXT | Who provided food subsidies (comma-separated) | 5.9 (row 5) |
| oil_gas_providers | TEXT | Who provided oil/gas (comma-separated) | 5.9 (row 6) |

**Service Provider Codes:**
- 1: Peshmerga
- 2: Iraqi Government
- 3: Arab Sheikhs
- 4: Local Elites
- 5: Kurdish Party Officials
- 7: International NGOs
- 8: Local NGOs
- 9: No Services
- 10: No People

---

## Data Analysis Guidance

### Experimental Design Elements

This survey includes several experimental components:

1. **List Experiments (2.13.4 vs 2.13.6, 3.10.2 vs 3.10.3):**
   - Used to measure sensitive attitudes
   - Difference between list counts indicates endorsement of sensitive items

2. **Narrative Framing (5.10.Pro, 5.10.Atr, 5.10.Rep, 5.10.no):**
   - Respondents randomized to different frames before punishment question
   - Allows measurement of how narrative affects attitudes toward reconciliation

3. **Question Ordering (3.17/3.18 yes/no versions):**
   - Different versions testing effect of question priming

4. **Vignette Randomization (5.5/5.6/5.7 across Unit 70, Unit 80, Peshmerga general, Hashd):**
   - Tests in-group vs out-group attitudes toward violations

### Key Research Questions

Based on the database structure, key research areas include:

1. **Recruitment and Social Networks:**
   - Role of family/tribal connections (unit_recruitment, family_peshmerga, background)
   - Pre-existing social ties vs institutional recruitment

2. **Combat Motivation:**
   - Ideological vs material motivations (training_combat.motivation_in_combat)
   - Role of group cohesion (unit_recruitment social ties + combat motivation)

3. **Intergroup Relations:**
   - Attitudes toward Sunni Arabs and Daesh (intergroup_attitudes)
   - Support for reconciliation vs punishment
   - Effect of narrative framing on attitudes

4. **Political Patronage:**
   - Connection between party affiliation and military service
   - Promotion factors and political connections

5. **Post-Conflict Governance:**
   - Service provision in liberated areas
   - Views on integration and depoliticization

### Example Queries

```sql
-- Distribution of ranks
SELECT rank, COUNT(*) as count
FROM background
WHERE rank IS NOT NULL
GROUP BY rank;

-- Combat exposure by unit
SELECT u.current_unit,
       AVG(CASE WHEN c.small_arms = 4 THEN 1 ELSE 0 END) as pct_many_small_arms,
       AVG(CASE WHEN c.ied = 4 THEN 1 ELSE 0 END) as pct_many_ied
FROM unit_recruitment u
JOIN combat_exposure c ON u.response_id = c.response_id
GROUP BY u.current_unit;

-- Effect of framing on punishment attitudes
SELECT
    'Protection' as frame,
    AVG(CASE WHEN punishment_daesh_supporters_pro = 3 THEN 1 ELSE 0 END) as pct_rehabilitate
FROM intergroup_attitudes
WHERE punishment_daesh_supporters_pro IS NOT NULL

UNION ALL

SELECT
    'Atrocity' as frame,
    AVG(CASE WHEN punishment_daesh_supporters_atr = 3 THEN 1 ELSE 0 END) as pct_rehabilitate
FROM intergroup_attitudes
WHERE punishment_daesh_supporters_atr IS NOT NULL;

-- Family networks in Peshmerga
SELECT
    CASE WHEN family_members_peshmerga LIKE '%7%' THEN 'None'
         WHEN family_members_peshmerga LIKE '%1%' THEN 'Father'
         WHEN family_members_peshmerga LIKE '%3%' THEN 'Brother'
         ELSE 'Other family' END as family_type,
    COUNT(*) as count
FROM family_peshmerga
GROUP BY family_type;
```

---

## Data Quality Notes

1. **Missing Data:** Use `IS NULL` or `IS NOT NULL` in queries to handle missing values
2. **Multiple Choice Fields:** Stored as comma-separated text; requires string parsing for analysis
3. **Experimental Assignment:** Not all respondents answered all questions due to skip logic and experimental design
4. **List Experiments:** Difference scores may be negative due to randomized assignment

---

## References

Survey design follows methodologies from:
- List experiments: Imai (2011) on sensitive survey questions
- Narrative framing: Experimental approaches to reconciliation attitudes
- Vignette randomization: In-group/out-group bias measurement

For questions about this database or the survey methodology, refer to the original research documentation.

---

**Last Updated:** 2025-11-14
**Database Version:** 1.0
**Created by:** Claude Code Analysis
