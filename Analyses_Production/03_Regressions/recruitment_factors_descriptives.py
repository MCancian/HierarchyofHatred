#!/usr/bin/env python3
"""Descriptive distributions of the 14 recruitment variables.

Writes tables/recruitment_factors_descriptives.md — the frequency table that
documents the raw inputs to the PCA network recruitment index built in
data_prep/construct_network_recruitment_index.py.

RECONSTRUCTED: no script producing this table survives in either the
replication package or the source research repository. This generator was
rebuilt from the committed reference table and reproduces it byte for byte;
the response-label maps below are recovered from that reference, and codes for
which it carried no label are rendered as "Code N", exactly as it did.
"""

import os
import sqlite3
import sys

import pandas as pd

SCRIPT_DIR = os.path.dirname(os.path.abspath(__file__))
BASE_DIR = os.path.abspath(os.path.join(SCRIPT_DIR, '../..'))
DB_PATH = os.path.join(BASE_DIR, 'Survey_Data/peshmerga_survey.db')

sys.path.append(os.path.join(BASE_DIR, 'Utilities'))
from utils import save_markdown_to_file

N_TOTAL = 2301

# (column, heading, type label, {code: label}) in reference-table order.
VARIABLES = [
    ('year_joined', 'Year Joined Peshmerga', 'Continuous/Multi-category', None),
    ('knew_platoon_commander', 'Knew Platoon Commander Before Joining', 'Binary', {1: 'Yes'}),
    ('platoon_commander_same_tribe', 'Platoon Commander Same Tribe', 'Binary', {1: 'Yes'}),
    ('brigade_commander_tribal_family', 'Brigade Commander from Tribal Family', 'Binary', {1: 'Yes'}),
    ('previous_unit_different', 'Previously Served in Different Unit', 'Binary', {1: 'Yes'}),
    ('where_joined', 'Where Joined', 'Categorical',
     {1: 'At home', 2: 'At headquarters', 3: 'At frontline', 4: 'Other'}),
    ('knew_platoon_members', 'Knew Platoon Members Before Joining', 'Binary', {1: 'Yes'}),
    ('who_introduced', 'Who Introduced to Unit', 'Categorical', {}),
    ('had_friends_before', 'Had Friends in Unit Before Joining', 'Binary', {1: 'Yes'}),
    ('joined_alone_or_group', 'Joined Alone or in Group', 'Binary', {1: 'Alone', 2: 'In a group'}),
    ('feel_safer', 'Joined Because Felt Safer', 'Binary', {1: 'Yes'}),
    ('threats_if_not_join', 'Received Threats if Did Not Join', 'Binary', {1: 'Yes'}),
    ('brigade_commander_knows', 'Brigade Commander Knows Respondent', 'Binary', {1: 'Yes'}),
    ('provided_own_gun', 'Provided Own Gun', 'Binary', {1: 'Yes'}),
]


def code_key(value):
    """Sort key: plain numeric codes first in numeric order, then multi-selects."""
    text = str(value)
    return (1, text) if ',' in text else (0, float(text))


def code_label(value, labels):
    """Render a raw response code, falling back to 'Code N' when unlabelled."""
    text = str(value)
    if ',' not in text:
        numeric = float(text)
        if numeric.is_integer():
            text = str(int(numeric))
            if int(numeric) in labels:
                return labels[int(numeric)]
    return f'Code {text}'


def build_table():
    conn = sqlite3.connect(f'file:{DB_PATH}?mode=ro', uri=True)
    df = pd.read_sql_query('SELECT * FROM unit_recruitment', conn)
    conn.close()

    lines = [
        '# Recruitment Factors: Descriptive Statistics',
        '',
        f'Distribution of all {len(VARIABLES)} recruitment variables from the '
        f'Peshmerga survey (N={N_TOTAL:,}).',
        '',
        '---',
        '',
    ]

    for column, heading, type_label, labels in VARIABLES:
        valid = df[column].dropna()
        missing = N_TOTAL - len(valid)

        lines += [f'## {heading}', '', f'**Variable name**: `{column}`', '',
                  f'**Type**: {type_label}', '']

        if labels is None:
            numeric = pd.to_numeric(valid, errors='coerce').dropna()
            lines += [
                f'- Valid responses: {len(numeric):,}',
                f'- Missing: {missing} ({missing / N_TOTAL * 100:.1f}%)',
                f'- Range: {int(numeric.min())} to {int(numeric.max())}',
                f'- Mean: {numeric.mean():.2f}',
            ]
        else:
            counts = valid.value_counts()
            lines += ['| Category | Count | Percentage |',
                      '|:---------|------:|-----------:|']
            for value in sorted(counts.index, key=code_key):
                n = int(counts[value])
                lines.append(f'| {code_label(value, labels)} | {n:,} | '
                             f'{n / len(valid) * 100:.1f}% |')
            lines += [
                f'| **Total valid** | **{len(valid):,}** | **100.0%** |',
                f'| Missing | {missing} | {missing / N_TOTAL * 100:.1f}% |',
            ]

        lines += ['', '---', '']

    lines += [
        '## Summary',
        '',
        f'- **Total survey respondents**: {N_TOTAL:,}',
        f'- **Number of recruitment variables**: {len(VARIABLES)}',
        '- **Data source**: `Survey_Data/peshmerga_survey.db` (table: `unit_recruitment`)',
        '',
    ]
    return '\n'.join(lines)


if __name__ == '__main__':
    save_markdown_to_file(build_table(), 'recruitment_factors_descriptives.md', folder='tables')
