# Palmer Penguins Containerized ETL Pipeline

## Purpose
This pipeline reads penguin measurements from a CSV file, cleans them, and saves the **count and average body mass (kg) for each species and island**. All three ETL stages run in one Docker container, so the only thing needed on the host is Docker.

## Data source and credits
- Dataset: **Palmer Penguins** (Gorman, Williams and Fraser, 2014; R package by Allison Horst, Alison Hill and Kristen Gorman), CC0 license. <https://github.com/allisonhorst/palmerpenguins>
- Source file: <https://raw.githubusercontent.com/allisonhorst/palmerpenguins/main/inst/extdata/penguins.csv>
- `data/penguins_sample.csv` is a fixed 15-row sample taken from that file: the first rows of each species (including one real row with missing values) plus one duplicate row added to test duplicate removal.
- Code: written for this course project, MIT license (see `LICENSE`).

## Architecture
![Architecture diagram](assets/architecture.svg)

| Stage | Functions | Responsibility |
|---|---|---|
| Extract | `extract` | Read the CSV and check the required columns exist |
| Transform | `reject_invalid`, `remove_duplicates`, `add_mass_kg`, `summarize` | Reject missing or invalid body mass, drop duplicate rows, convert grams to kg, count and average by species and island |
| Load | `load`, `load_to_db` | Write `summary.csv` and a SQLite table |

## Build
```bash
docker build -t penguins-etl:0.1.0 .
```

## Run the pipeline (one command)
```bash
mkdir -p output
docker run --rm -v "$(pwd)/output:/app/output" penguins-etl:0.1.0
```
The sample data is included in the image. Results are written to `./output` on the host through the mounted folder, so they remain after the container exits.

Expected console output (the elapsed time varies):
```
Wrote output/summary.csv
  records_read: 15
  records_rejected: 1
  duplicates_removed: 1
  records_cleaned: 13
  records_written_db: 3
  records_written: 3
  elapsed_seconds: 0.0033
```

## Run the tests (inside the container)
```bash
docker run --rm penguins-etl:0.1.0 pytest -q
```
Prints pass or fail for each test and returns a non-zero exit status if any test fails. Expected: `8 passed`.

## Configuration
Optional environment variables (see `.env.example`), set with `-e NAME=value`:

| Variable | Default | Meaning |
|---|---|---|
| `INPUT_PATH` | `data/penguins_sample.csv` | Input CSV inside the container |
| `OUTPUT_DIR` | `output` | Output folder inside the container |
| `DB_PATH` | `output/penguins.db` | SQLite file inside the container |

## Output
Results are saved in `output/` on the host:
- `output/summary.csv`
- `output/penguins.db` (SQLite table `penguin_summary`)

Expected `summary.csv` (also saved as `expected_output/summary.csv`):
```csv
species,island,count,avg_body_mass_kg
Adelie,Torgersen,5,3.580
Chinstrap,Dream,4,3.644
Gentoo,Biscoe,4,5.088
```

## Tests
The tests are in `tests/test_pipeline.py`.

| Required case | Test |
|---|---|
| Extraction | `test_extract_reads_all_rows_and_fields`, `test_extract_missing_column_raises` |
| Transformation | `test_transform_converts_grams_to_kg_and_averages`, `test_transform_removes_exact_duplicates` |
| Invalid or missing data | `test_transform_rejects_missing_and_invalid_body_mass` |
| Loading | `test_load_writes_expected_columns_and_values`, `test_load_to_db_stores_expected_rows` |
| Complete pipeline | `test_full_pipeline_on_sample_matches_expected_output` |

## Extra credit
- **Run metrics:** every run prints records read, rejected, duplicates removed, records written and elapsed seconds (see the console output above).
- **Database load:** the summary is also loaded into SQLite at `output/penguins.db`. The path comes from the `DB_PATH` environment variable.
