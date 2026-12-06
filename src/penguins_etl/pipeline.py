"""Palmer Penguins ETL pipeline.

Extract  : read a CSV of penguin measurements.
Transform: reject invalid rows, drop duplicates, convert grams to kilograms,
           and summarize count and average body mass by species and island.
Load     : write the summary to summary.csv and to a SQLite table.
"""

import csv
import os
import sqlite3
import time
from pathlib import Path

REQUIRED_COLUMNS = [
    "species",
    "island",
    "bill_length_mm",
    "bill_depth_mm",
    "flipper_length_mm",
    "body_mass_g",
    "sex",
    "year",
]
SUMMARY_COLUMNS = ["species", "island", "count", "avg_body_mass_kg"]

# Extract
def extract(path):
    """Read the input CSV and return a list of row dicts (all values are str)."""
    with open(path, newline="", encoding="utf-8") as f:
        reader = csv.DictReader(f)
        missing = [c for c in REQUIRED_COLUMNS if c not in (reader.fieldnames or [])]
        if missing:
            raise ValueError(f"Input is missing required columns: {missing}")
        return list(reader)


# Transform
def parse_body_mass(value):
    """Return body mass in grams as a float, or None if missing/invalid."""
    if value is None:
        return None
    text = value.strip()
    if text == "" or text.upper() == "NA":
        return None
    try:
        grams = float(text)
    except ValueError:
        return None
    return grams if grams > 0 else None


def reject_invalid(rows):
    """Split rows into (valid, rejected). Valid rows get a numeric body_mass_g."""
    valid, rejected = [], []
    for row in rows:
        grams = parse_body_mass(row.get("body_mass_g"))
        if grams is None:
            rejected.append(row)
        else:
            valid.append({**row, "body_mass_g": grams})
    return valid, rejected


def remove_duplicates(rows):
    """Keep the first copy of each exactly-identical row."""
    seen, unique = set(), []
    for row in rows:
        key = tuple(sorted(row.items()))
        if key not in seen:
            seen.add(key)
            unique.append(row)
    return unique


def add_mass_kg(rows):
    """Add a body_mass_kg field (grams / 1000)."""
    return [{**row, "body_mass_kg": row["body_mass_g"] / 1000} for row in rows]


def summarize(rows):
    """Count penguins and average body_mass_kg per (species, island)."""
    groups = {}
    for row in rows:
        groups.setdefault((row["species"], row["island"]), []).append(row["body_mass_kg"])
    return [
        {
            "species": species,
            "island": island,
            "count": len(masses),
            "avg_body_mass_kg": f"{sum(masses) / len(masses):.3f}",
        }
        for (species, island), masses in sorted(groups.items())
    ]


def transform(rows):
    """Run all transformations. Returns (summary_rows, metrics)."""
    valid, rejected = reject_invalid(rows)
    unique = remove_duplicates(valid)
    enriched = add_mass_kg(unique)
    summary = summarize(enriched)
    metrics = {
        "records_read": len(rows),
        "records_rejected": len(rejected),
        "duplicates_removed": len(valid) - len(unique),
        "records_cleaned": len(unique),
    }
    return summary, metrics


#Load
def load(summary_rows, output_dir):
    """Write the summary to <output_dir>/summary.csv and return its path."""
    out_dir = Path(output_dir)
    out_dir.mkdir(parents=True, exist_ok=True)
    out_path = out_dir / "summary.csv"
    with open(out_path, "w", newline="", encoding="utf-8") as f:
        writer = csv.DictWriter(f, fieldnames=SUMMARY_COLUMNS, lineterminator="\n")
        writer.writeheader()
        writer.writerows(summary_rows)
    return out_path


def load_to_db(summary_rows, db_path):
    """Also store the summary in a SQLite table (replaced on every run)."""
    db_file = Path(db_path)
    db_file.parent.mkdir(parents=True, exist_ok=True)
    conn = sqlite3.connect(db_file)
    try:
        with conn:
            conn.execute("DROP TABLE IF EXISTS penguin_summary")
            conn.execute(
                "CREATE TABLE penguin_summary ("
                "species TEXT, island TEXT, count INTEGER, avg_body_mass_kg REAL)"
            )
            conn.executemany(
                "INSERT INTO penguin_summary VALUES (?, ?, ?, ?)",
                [
                    (r["species"], r["island"], int(r["count"]), float(r["avg_body_mass_kg"]))
                    for r in summary_rows
                ],
            )
    finally:
        conn.close()
    return db_file


#Orchestration
def run_pipeline(input_path, output_dir, db_path=None):
    """Run extract -> transform -> load and return (output_path, metrics).

    If db_path is given, the summary is also loaded into a SQLite database.
    """
    start = time.perf_counter()
    rows = extract(input_path)
    summary, metrics = transform(rows)
    out_path = load(summary, output_dir)
    if db_path:
        load_to_db(summary, db_path)
        metrics["records_written_db"] = len(summary)
    metrics["records_written"] = len(summary)
    metrics["elapsed_seconds"] = round(time.perf_counter() - start, 4)
    return out_path, metrics


def main():
    input_path = os.environ.get("INPUT_PATH", "data/penguins_sample.csv")
    output_dir = os.environ.get("OUTPUT_DIR", "output")
    db_path = os.environ.get("DB_PATH", os.path.join(output_dir, "penguins.db"))
    out_path, metrics = run_pipeline(input_path, output_dir, db_path or None)
    print(f"Wrote {out_path}")
    for key, value in metrics.items():
        print(f"  {key}: {value}")
