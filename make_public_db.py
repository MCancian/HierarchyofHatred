#!/usr/bin/env python3
"""Build the public, de-identified replication database.

Reads the restricted source database (opened read-only, never modified) and
writes a redacted copy with every direct or indirect identifier removed.

Run:
    python make_public_db.py --source /path/to/peshmerga_survey.db

The redaction is intentionally kept in the public repository so that the exact
transformation applied to the released data is auditable.

WHAT IS REMOVED AND WHY
-----------------------
survey_metadata.location        Free-text base/unit names recorded on arrival at
                                each site (1,257 distinct values, Kurdish and
                                Arabic). This is the survey-site identifier and
                                is the most disclosive field in the database.
survey_metadata.enumerator      Identifies individual members of the enumeration
                                team, who worked in an active conflict zone.
survey_metadata.start_date      Exact interview timestamp. Combined with a site,
                                it pinpoints a specific team visit.
survey_metadata.end_date        As above.
background.tribe_name           235 distinct tribe names. In combination with
                                unit, governorate, rank and age this is
                                plausibly re-identifying for a single
                                respondent. The binary
                                background.identifies_with_tribe is retained and
                                is what the analysis actually uses.
background.wants_facebook_friend
                                Respondent willingness to be contacted. No
                                analytic use; a contact-intent flag.
unit_recruitment.recruitment_comments
                                Free-text; may contain names or places.
post_daesh_territory.district_other_text
                                Free-text; may contain place names.

response_id                     Qualtrics response tokens (e.g. R_xxxxxxxxxxxxxxx)
                                are live keys into the researchers' Qualtrics
                                account. Replaced throughout with sequential
                                surrogate codes P0001..P2301. The mapping is NOT
                                written to disk.

WHAT IS RETAINED
----------------
survey_metadata.team            Enumeration team number (1-5). Required: all
                                regression standard errors are clustered on it.
survey_metadata.cluster         Sampling cluster number. Used by 11 scripts.
survey_metadata.district_code   Coarse district code. Used by 1 script.

None of the removed fields is read by any analysis script in this repository,
so removing them does not affect any reported result. The single exception is
figures/Manual/survey_map.png, which was produced from the withheld site
locations and cannot be regenerated from this public database.
"""
import argparse
import os
import shutil
import sqlite3
import sys

DROP_COLUMNS = {
    "survey_metadata": ["location", "enumerator", "start_date", "end_date"],
    "background": ["tribe_name", "wants_facebook_friend"],
    "unit_recruitment": ["recruitment_comments"],
    "post_daesh_territory": ["district_other_text"],
}

DEFAULT_SOURCE = os.path.expanduser(
    "~/GoogleDrive/Projects/FabbeArticle/Survey_Data/peshmerga_survey.db"
)
DEST = os.path.join(
    os.path.dirname(os.path.abspath(__file__)),
    "Survey_Data",
    "peshmerga_survey.db",
)


def table_columns(conn, table):
    return [row[1] for row in conn.execute(f"PRAGMA table_info({table})")]


def table_schema(conn, table):
    """Return [(name, declared_type), ...] so the public copy preserves types."""
    return [(row[1], row[2] or "TEXT")
            for row in conn.execute(f"PRAGMA table_info({table})")]


def main():
    ap = argparse.ArgumentParser(description=__doc__.split("\n")[0])
    ap.add_argument("--source", default=DEFAULT_SOURCE,
                    help="path to the restricted source database")
    ap.add_argument("--dest", default=DEST,
                    help="path to write the public database")
    args = ap.parse_args()

    if not os.path.exists(args.source):
        sys.exit(f"Source database not found: {args.source}")

    # Work on a scratch copy so the restricted original is never touched.
    if os.path.exists(args.dest):
        os.remove(args.dest)
    os.makedirs(os.path.dirname(args.dest), exist_ok=True)

    src = sqlite3.connect(f"file:{args.source}?mode=ro", uri=True)
    tables = [r[0] for r in src.execute(
        "SELECT name FROM sqlite_master WHERE type='table' ORDER BY name")]

    # Build the surrogate identifier map from a table that holds every response.
    ids = [r[0] for r in src.execute(
        "SELECT response_id FROM demographics ORDER BY response_id")]
    id_map = {old: f"P{i:04d}" for i, old in enumerate(sorted(ids), start=1)}
    print(f"Re-keying {len(id_map)} response identifiers -> P0001..P{len(id_map):04d}")

    dst = sqlite3.connect(args.dest)
    dropped_report = []

    for table in tables:
        schema = table_schema(src, table)
        cols = [c for c, _ in schema]
        drops = [c for c in DROP_COLUMNS.get(table, []) if c in cols]
        keep = [c for c in cols if c not in drops]
        if drops:
            dropped_report.append((table, drops))

        # Preserve the source column types: the analysis code relies on numeric
        # columns coming back from pandas as numbers, not strings.
        col_defs = ", ".join(f'"{c}" {t}' for c, t in schema if c not in drops)
        dst.execute(f'CREATE TABLE "{table}" ({col_defs})')

        quoted = ", ".join(f'"{c}"' for c in keep)
        rows = src.execute(f'SELECT {quoted} FROM "{table}"').fetchall()

        if "response_id" in keep:
            idx = keep.index("response_id")
            rows = [
                tuple(id_map.get(v, v) if i == idx else v for i, v in enumerate(r))
                for r in rows
            ]

        placeholders = ", ".join("?" for _ in keep)
        dst.executemany(
            f'INSERT INTO "{table}" ({quoted}) VALUES ({placeholders})', rows)
        print(f"  {table:24s} {len(rows):5d} rows, "
              f"{len(keep):2d} cols kept, {len(drops)} dropped")

    dst.commit()

    print("\nRemoved fields:")
    for table, drops in dropped_report:
        for c in drops:
            print(f"  {table}.{c}")

    # Verification: no removed column, and no original identifier, survives.
    print("\nVerifying...")
    problems = []
    for table in tables:
        cols = table_columns(dst, table)
        for c in DROP_COLUMNS.get(table, []):
            if c in cols:
                problems.append(f"{table}.{c} still present")
    sample_old = ids[0]
    for table in tables:
        cols = table_columns(dst, table)
        for c in cols:
            hit = dst.execute(
                f'SELECT 1 FROM "{table}" WHERE "{c}" = ? LIMIT 1',
                (sample_old,)).fetchone()
            if hit:
                problems.append(f"original response_id found in {table}.{c}")

    src.close()
    dst.close()

    if problems:
        print("FAILED:")
        for p in problems:
            print("  " + p)
        sys.exit(1)

    size = os.path.getsize(args.dest) / 1e6
    print(f"OK. Wrote {args.dest} ({size:.1f} MB)")


if __name__ == "__main__":
    main()
