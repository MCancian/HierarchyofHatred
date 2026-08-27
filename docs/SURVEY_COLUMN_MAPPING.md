# Survey Question to Database Column Mapping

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

This document provides a complete mapping between:
- Survey questions from `Peshmerga_Final_Survey_English.md`
- Column names in `PeshJan7.xlsx`
- Database tables and columns in `peshmerga_survey.db`

---

## Metadata Columns (Non-Survey Questions)

| Excel Column | Database Table | Database Column | Description |
|-------------|----------------|-----------------|-------------|
| StartDate | survey_metadata | start_date | Survey start timestamp  **[REMOVED FROM PUBLIC RELEASE]** |
| EndDate | survey_metadata | end_date | Survey end timestamp  **[REMOVED FROM PUBLIC RELEASE]** |
| Unnamed: 2 | survey_metadata | - | Unknown metadata (not stored) |
| ResponseId | ALL TABLES | response_id | Primary/Foreign key. **Public release: surrogate codes P0001-P2301** |
| UserLanguage | survey_metadata | user_language | Language of survey |
| E.2 | survey_metadata | location | Location where survey conducted  **[REMOVED FROM PUBLIC RELEASE]** |
| E.3 | survey_metadata | understanding_rating | Respondent's understanding (1-3) |
| E.4 | survey_metadata | honesty_rating | Respondent's honesty (1-3) |
| E.5 | survey_metadata | others_present | Were others present (1=Yes, 2=No) |
| Q118 | survey_metadata | administered_in_arabic | In Arabic? (1=Yes, 4=No) |
| Q121 | - | - | Unknown (not stored) |
| Cluster | survey_metadata | cluster | Cluster identifier |
| Enumerator | survey_metadata | enumerator | Enumerator ID  **[REMOVED FROM PUBLIC RELEASE]** |
| Team | survey_metadata | team | Team ID |
| Unnamed: 130 | - | - | Empty column (not stored) |
| District Code | survey_metadata | district_code | District code |

---

## Section C: Consent and Demographics

| Question ID | Excel Column | Database Table | Database Column | Question Text |
|------------|-------------|----------------|-----------------|---------------|
| C.1 | C.1 | demographics | consented | Do you consent to participate? |
| C.2 | C.2 | demographics | age | How old are you? |
| C.3 | C.3 | demographics | gender | Gender |
| C.4 | C.4 | demographics | can_read | Is the respondent able to read? |

---

## Section 1: Background and Household

| Question ID | Excel Column | Database Table | Database Column | Question Text |
|------------|-------------|----------------|-----------------|---------------|
| 1.1 | 1.1 | background | rank | Are you a soldier, NCO, officer, or commander? |
| 1.2 | 1.2 | background | education_level | Highest level of education? |
| 1.3 | 1.3 | background | religion | What religion do you practice? |
| 1.5 | 1.5 | background | governorate_grew_up | What governorate did you grow up in? |
| 1.6.1 | 1.6.1 | background | identifies_with_tribe | Do you identify with a tribe? |
| 1.6.2 | 1.6.2 | background | tribe_name | Which tribe?  **[REMOVED FROM PUBLIC RELEASE]** |
| 1.7 | 1.7 | background | group_identities | Which group identities describe you? |
| 1.8 | 1.8 | household_assets | assets_owned | Assets owned BEFORE joining Peshmerga |
| 1.9 | 1.9 | background | grew_up_location | Grew up in city, village, or town? |
| 1.1.1 | 1.1.1 | background | living_arrangements | Who do you live with when not with unit? |
| 1.11 | 1.11_1 | background | household_size | Household size (including yourself) |
| 1.12 | 1.12_1 | background | household_rooms | Number of rooms in household |
| 1.13 | 1.13 | background | salary_adequacy | How well does salary provide for needs? |
| 1.14 | 1.14 | background | wants_facebook_friend | Facebook friends with coordinator?  **[REMOVED FROM PUBLIC RELEASE]** |

---

## Section 2: Unit and Recruitment

| Question ID | Excel Column | Database Table | Database Column | Question Text |
|------------|-------------|----------------|-----------------|---------------|
| 2.1 | 2.1 | unit_recruitment | current_unit | What unit are you in? |
| 2.2 | 2.2 | unit_recruitment | year_joined | What year did you first join Peshmerga? |
| 2.2.1 | 2.2.1 | unit_recruitment | provided_own_gun | Did you provide your own gun? |
| 2.3 | 2.3 | unit_recruitment | knew_platoon_commander | Knew platoon commander before joining? |
| 2.3.1 | 2.3.1 | unit_recruitment | platoon_commander_same_tribe | Platoon commander in same tribe? |
| 2.3.2 | 2.3.2 | unit_recruitment | brigade_commander_tribal_family | Brigade commander from tribal family? |
| 2.4.1 | 2.4.1 | unit_recruitment | previous_unit_different | Ever in different unit? |
| 2.4.2 | 2.4.2 | unit_recruitment | previous_unit | What unit were you in before? |
| 2.5.1 | 2.5.1 | unit_recruitment | where_joined | Where did you join your unit? |
| 2.6 | - | - | - | (Open text - not in Excel) |
| 2.7 | 2.7 | unit_recruitment | knew_platoon_members | Knew most platoon members before? |
| 2.8 | 2.8 | unit_recruitment | who_introduced | Who introduced you to unit? |
| 2.9 | 2.9 | family_peshmerga | family_members_peshmerga | Family members who are/were Peshmerga |
| 2.10 | FamUnit | family_peshmerga | family_in_current_unit | Family in your current unit |
| 2.11 | 2.11 | unit_recruitment | had_friends_before | Friends in unit before joining? |
| 2.12 | 2.12 | unit_recruitment | joined_alone_or_group | Joined alone or in group? |
| 2.13.6 | 2.13.6 | unit_recruitment | list_count_6_items | List experiment: 6 items (sensitive) |
| 2.13.4 | 2.13.4 | unit_recruitment | list_count_4_items | List experiment: 4 items (baseline) |
| 2.14 | 2.14 | unit_recruitment | feel_safer | Feel safer in Peshmerga? |
| 2.15 | 2.15 | unit_recruitment | threats_if_not_join | Threats if you didn't join? |
| 2.16 | 2.16 | unit_recruitment | victimized_by_groups | Victimized by which groups? |
| 2.17 | 2.17 | unit_recruitment | others_reasons_to_join | Why did others in your unit join? |
| 2.18 | 2.18 | unit_recruitment | recruitment_comments | Other recruitment information  **[REMOVED FROM PUBLIC RELEASE]** |
| 2.19 | 2.19 | unit_recruitment | brigade_commander_knows | Brigade commander know name/phone? |

---

## Section 3: Training and Combat

| Question ID | Excel Column | Database Table | Database Column | Question Text |
|------------|-------------|----------------|-----------------|---------------|
| 3.1 (part 1) | 3.1_1 | training_combat | weeks_informal_training | Weeks informal training (first 6 months) |
| 3.1 (part 2) | 3.1_2 | training_combat | weeks_formal_training | Weeks formal training (first 6 months) |
| 3.2 | 3.2 | training_combat | additional_training_promotion | Additional training for promotion? |
| 3.3 | 3.3_0_GROUP, 3.3_1_GROUP | promotion_factors | group_assignment | Ranking group assignment |
| 3.3 (rank 1) | 3.3_0_1_RANK, 3.3_1_1_RANK | promotion_factors | political_party_support_rank | Rank: Political party support |
| 3.3 (rank 2) | 3.3_0_2_RANK, 3.3_1_2_RANK | promotion_factors | skill_in_job_rank | Rank: Skill in job |
| 3.3 (rank 3) | 3.3_0_3_RANK, 3.3_1_3_RANK | promotion_factors | personal_connection_rank | Rank: Personal connection |
| 3.3 (rank 4) | 3.3_0_4_RANK, 3.3_1_4_RANK | promotion_factors | civilian_education_rank | Rank: Civilian education |
| 3.3 (rank 5) | 3.3_0_5_RANK, 3.3_1_5_RANK | promotion_factors | time_in_service_rank | Rank: Time in service |
| 3.4 | 3.4 | training_combat | coalition_trained | Trained by Coalition since 2014? |
| 3.7 | 3.7 | training_combat | political_training_frequency | How often political training? |
| 3.8 (part 1) | 3.8_1 | combat_exposure | small_arms | Frequency: small arms attack |
| 3.8 (part 2) | 3.8_2 | combat_exposure | artillery_mortar | Frequency: artillery/mortar attack |
| 3.8 (part 3) | 3.8_3 | combat_exposure | ied | Frequency: IED attack |
| 3.8 (part 4) | 3.8_4 | combat_exposure | suicide_car_bomb | Frequency: suicide car bomb |
| 3.8 (part 5) | 3.8_5 | combat_exposure | suicide_bomber | Frequency: suicide bomber |
| 3.9 | 3.9 | training_combat | combat_role | Crew or rifleman in combat? |
| 3.10.2 | 3.10.2 | training_combat | combat_experience_2items | List: combat experiences (2 items) |
| 3.10.3 | 3.10.3 | training_combat | combat_experience_3items | List: combat experiences (3 items) |
| 3.11 | 3.11 | training_combat | motivation_in_combat | Most important motivation in combat? |
| 3.12 | 3.12 | training_combat | feeling_killing_daesh | Feeling about killing Daesh fighter? |
| 3.14 | 3.14_1 | training_combat | months_without_pay | Longest without pay (months) |
| 3.15 | 3.15 | training_combat | reasons_stayed_unpaid | Why didn't leave when unpaid? |
| 3.16 | 3.16_1 | training_combat | unit_readiness_confidence | Confidence in unit readiness (1-10) |
| 3.17.yes | 3.17.yes | training_combat | abolish_political_offices_yes | Abolish political offices? (yes treatment) |
| 3.17.no | 3.17.no | training_combat | abolish_political_offices_no | Abolish political offices? (no treatment) |
| 3.18.yes | 3.18.yes | training_combat | integrate_peshmerga_yes | Integrate Peshmerga? (yes treatment) |
| 3.18.no | 3.18.no | training_combat | integrate_peshmerga_no | Integrate Peshmerga? (no treatment) |
| 3.19 | 3.19 | training_combat | family_killed_civil_war | Family killed in civil war? |

---

## Section 4: Political Views

| Question ID | Excel Column | Database Table | Database Column | Question Text |
|------------|-------------|----------------|-----------------|---------------|
| 4.1 | 4.1 | political_views | voted_2013_election | Voted for in 2013 election? |
| 4.2 | 4.2 | political_views | would_vote_today | Would vote for today? |
| 4.3.1 | 4.3.1 | political_views | party_member | Card-carrying party member? |
| 4.3.2 | 4.3.2 | political_views | which_party | Which party? |
| 4.4 | 4.4 | political_views | voting_factors | Important voting factors? |
| 4.5 | 4.5 | political_views | martyr_benefits | Receives martyr benefits? |
| 4.6 | 4.6 | political_views | political_prisoner_benefits | Receives political prisoner benefits? |

---

## Section 5: Daesh and Intergroup Relations

| Question ID | Excel Column | Database Table | Database Column | Question Text |
|------------|-------------|----------------|-----------------|---------------|
| 5.1 | 5.1 | intergroup_attitudes | why_arabs_joined_daesh | Why did Arabs join Daesh? |
| 5.2 | 5.2 | intergroup_attitudes | sunni_support_2014 | % Sunni Arabs supported Daesh 2014? |
| 5.3 | 5.3 | intergroup_attitudes | sunni_support_now | % Sunni Arabs support Daesh now? |
| Q122 | Q122 | - | - | Unknown question (not mapped) |
| 5.4.SA | 5.4.SA | intergroup_attitudes | help_sunni_collaborator | Help Sunni Arab collaborator? |
| 5.4.LD | 5.4.LD | intergroup_attitudes | help_local_daesh | Help local Daesh fighter? |
| 5.4.P | 5.4.P | intergroup_attitudes | help_other_peshmerga | Help other Peshmerga? |
| 5.4.FD | 5.4.FD | intergroup_attitudes | help_foreign_daesh | Help foreign Daesh fighter? |
| 5.8.1 | 5.8.1 | post_daesh_territory | in_daesh_territory | Ever in Daesh territory? |
| 5.8.2 | 5.8.2 | post_daesh_territory | district_kaza | Which district (kaza)? |
| 5.8.2 (text) | 5.8.2_23_TEXT | post_daesh_territory | district_other_text | Other district name  **[REMOVED FROM PUBLIC RELEASE]** |
| 5.9 (row 1) | 5.9_1 | services_provider | security_providers | Who provided security? |
| 5.9 (row 2) | 5.9_2 | services_provider | justice_providers | Who provided justice? |
| 5.9 (row 3) | 5.9_3 | services_provider | administration_providers | Who provided administration? |
| 5.9 (row 4) | 5.9_4 | services_provider | education_providers | Who provided education? |
| 5.9 (row 5) | 5.9_5 | services_provider | food_subsidies_providers | Who provided food subsidies? |
| 5.9 (row 6) | 5.9_6 | services_provider | oil_gas_providers | Who provided oil/gas? |
| 5.10.Pro | 5.10.Pro | intergroup_attitudes | punishment_daesh_supporters_pro | Punishment (protection frame)? |
| 5.10.Atr | 5.10.Atr | intergroup_attitudes | punishment_daesh_supporters_atr | Punishment (atrocity frame)? |
| 5.10.Rep | 5.10.Rep | intergroup_attitudes | punishment_daesh_supporters_rep | Punishment (repression frame)? |
| 5.10.no | 5.10.no | intergroup_attitudes | punishment_daesh_supporters_no | Punishment (no frame)? |
| 5.5.70 | 5.5.70 | intergroup_attitudes | feelings_unit70_beating | Feelings: Unit 70 beating civilians |
| 5.6.70 | 5.6.70 | intergroup_attitudes | should_punish_unit70 | Should punish Unit 70? |
| 5.7.70 | 5.7.70 | intergroup_attitudes | punishment_unit70 | Appropriate punishment Unit 70? |
| 5.5.80 | 5.5.80 | intergroup_attitudes | feelings_unit80_beating | Feelings: Unit 80 beating civilians |
| 5.6.80 | 5.6.80 | intergroup_attitudes | should_punish_unit80 | Should punish Unit 80? |
| 5.7.80 | 5.7.80 | intergroup_attitudes | punishment_unit80 | Appropriate punishment Unit 80? |
| 5.5.P | 5.5.P | intergroup_attitudes | feelings_pesh_beating | Feelings: Peshmerga beating civilians |
| 5.6.P | 5.6.P | intergroup_attitudes | should_punish_pesh | Should punish Peshmerga? |
| 5.7.P | 5.7.P | intergroup_attitudes | punishment_pesh | Appropriate punishment Peshmerga? |
| Q146 | Q146 | intergroup_attitudes | feelings_hashd_beating | Feelings: Hashd beating civilians |
| Q147 | Q147 | intergroup_attitudes | should_punish_hashd | Should punish Hashd? |
| Q148 | Q148 | intergroup_attitudes | punishment_hashd | Appropriate punishment Hashd? |

---

## Summary Statistics

- **Total Excel Columns:** 132
- **Metadata Columns:** 16
- **Survey Question Columns:** 116
- **Database Tables:** 13
- **Total Survey Responses:** 2,301

---

## Notes on Data Structure

1. **Multiple Choice Questions:** Stored as comma-separated values in TEXT fields
   - Example: `1.7` (group identities), `2.16` (victimized by groups)

2. **Experimental Design:**
   - Some questions have multiple versions (e.g., 3.17.yes vs 3.17.no, 5.10.Pro/Atr/Rep/no)
   - Respondents were randomly assigned to one version

3. **List Experiments:**
   - Questions like 2.13.4/2.13.6 and 3.10.2/3.10.3 use list experiment methodology
   - Difference in counts indicates endorsement of sensitive items

4. **Skip Logic:**
   - Not all respondents answered all questions
   - NULL values indicate question was not asked due to skip logic or missing data

5. **Ranking Questions:**
   - Question 3.3 has respondents rank 5 factors
   - Split into two groups (0 and 1) for experimental design
   - Lower number = more important (1 = most important, 5 = least important)

---

**Last Updated:** 2025-11-14
