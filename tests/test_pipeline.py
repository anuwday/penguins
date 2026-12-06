"""Automated tests for the penguins ETL pipeline.

Run with: pytest -q   (or the Docker test command in README.md)
"""

import csv
import sqlite3
from pathlib import Path

import pytest

from penguins_etl.pipeline import (
    extract,
    load,
    load_to_db,
    run_pipeline,
    transform,
)

ROOT = Path(__file__).resolve().parent.parent
SAMPLE = ROOT / "data" / "penguins_sample.csv"
EXPECTED = ROOT / "expected_output" / "summary.csv"

HEADER = "species,island,bill_length_mm,bill_depth_mm,flipper_length_mm,body_mass_g,sex,year\n"


def write_csv(path, body):
    path.write_text(HEADER + body, encoding="utf-8")
    return path


def read_csv(path):
    with open(path, newline="", encoding="utf-8") as f:
        return list(csv.DictReader(f))


# Extract
def test_extract_reads_all_rows_and_fields(tmp_path):
    """Two known rows produce two records with the expected fields and values."""
    path = write_csv(
        tmp_path / "in.csv",
        "Adelie,Torgersen,39.1,18.7,181,3750,male,2007\n"
        "Gentoo,Biscoe,46.1,13.2,211,4500,female,2007\n",
    )
    rows = extract(path)
    assert len(rows) == 2
    assert rows[0]["species"] == "Adelie"
    assert rows[0]["body_mass_g"] == "3750"
    assert rows[1]["island"] == "Biscoe"


def test_extract_missing_column_raises(tmp_path):
    """A file without the required columns fails with a clear error."""
    path = tmp_path / "bad.csv"
    path.write_text("species,island\nAdelie,Torgersen\n", encoding="utf-8")
    with pytest.raises(ValueError, match="missing required columns"):
        extract(path)


# Transform
def test_transform_converts_grams_to_kg_and_averages(tmp_path):
    """3000 g and 4000 g Adelie/Dream penguins -> count 2, average 3.500 kg."""
    path = write_csv(
        tmp_path / "in.csv",
        "Adelie,Dream,1,1,1,3000,male,2007\n"
        "Adelie,Dream,1,1,1,4000,female,2007\n",
    )
    summary, _ = transform(extract(path))
    assert summary == [
        {"species": "Adelie", "island": "Dream", "count": 2, "avg_body_mass_kg": "3.500"}
    ]


def test_transform_removes_exact_duplicates(tmp_path):
    """Two identical rows are counted once."""
    path = write_csv(
        tmp_path / "in.csv",
        "Adelie,Dream,1,1,1,3000,male,2007\n"
        "Adelie,Dream,1,1,1,3000,male,2007\n",
    )
    summary, metrics = transform(extract(path))
    assert summary[0]["count"] == 1
    assert metrics["duplicates_removed"] == 1


# Missing data
def test_transform_rejects_missing_and_invalid_body_mass(tmp_path):
    """NA, blank, text, and non-positive masses are rejected; the good row stays."""
    path = write_csv(
        tmp_path / "in.csv",
        "Adelie,Dream,1,1,1,NA,male,2007\n"
        "Adelie,Dream,1,1,1,,male,2007\n"
        "Adelie,Dream,1,1,1,heavy,male,2007\n"
        "Adelie,Dream,1,1,1,-5,male,2007\n"
        "Adelie,Dream,1,1,1,3000,male,2007\n",
    )
    summary, metrics = transform(extract(path))
    assert metrics["records_read"] == 5
    assert metrics["records_rejected"] == 4
    assert summary[0]["count"] == 1
    assert summary[0]["avg_body_mass_kg"] == "3.000"


# Load
def test_load_writes_expected_columns_and_values(tmp_path):
    """load() creates summary.csv with the right header and values."""
    summary = [
        {"species": "Gentoo", "island": "Biscoe", "count": 2, "avg_body_mass_kg": "5.100"}
    ]
    out_path = load(summary, tmp_path / "nested" / "out")
    assert out_path.name == "summary.csv"
    rows = read_csv(out_path)
    assert list(rows[0].keys()) == ["species", "island", "count", "avg_body_mass_kg"]
    assert rows == [
        {"species": "Gentoo", "island": "Biscoe", "count": "2", "avg_body_mass_kg": "5.100"}
    ]


def test_load_to_db_stores_expected_rows(tmp_path):
    """The summary is saved to SQLite with the expected values."""
    summary = [
        {"species": "Gentoo", "island": "Biscoe", "count": 2, "avg_body_mass_kg": "5.100"}
    ]
    db = load_to_db(summary, tmp_path / "t.db")
    rows = sqlite3.connect(db).execute("SELECT * FROM penguin_summary").fetchall()
    assert rows == [("Gentoo", "Biscoe", 2, 5.1)]


# Finish
def test_full_pipeline_on_sample_matches_expected_output(tmp_path):
    """Sample: 15 rows read, 1 rejected (NA), 1 duplicate; output equals expected_output/summary.csv."""
    out_path, metrics = run_pipeline(SAMPLE, tmp_path, tmp_path / "p.db")
    assert out_path.read_text(encoding="utf-8") == EXPECTED.read_text(encoding="utf-8")
    assert metrics["records_read"] == 15
    assert metrics["records_rejected"] == 1
    assert metrics["duplicates_removed"] == 1
    assert metrics["records_written"] == 3
    assert metrics["records_written_db"] == 3
