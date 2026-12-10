# Palmer Penguins Containerized ETL Pipeline

## Purpose
This pipeline reads penguin measurements from a CSV file, cleans them, & saves the **count and average body mass (kg) for each species and island**. All three ETL stages run in one Docker container, meaning the only thing needed on the host is Docker.

## Data source
- Dataset: **Palmer Penguins** (Gorman, Williams and Fraser, 2014; R package by Allison Horst, Alison Hill and Kristen Gorman), CC0 license. <https://github.com/allisonhorst/palmerpenguins>
- Source: <https://raw.githubusercontent.com/allisonhorst/palmerpenguins/main/inst/extdata/penguins.csv>
- `data/penguins_sample.csv` is a 15-row sample from the file including the first rows of each species, one real row with missing values, and one duplicate row in order to test duplicate removal.
- Code: written for this project + MIT license (see `LICENSE`).

## Architecture
![Architecture diagram](assets/architecture.svg)

| Stage | Functions | Responsibility |
|---|---|---|
| Extract | `extract` | Read the CSV and check required columns exist |
| Transform | `reject_invalid`, `remove_duplicates`, `add_mass_kg`, `summarize` | Reject missing or invalid body mass, drop duplicate rows, convert grams to kg, count & average by species and island |
| Load | `load`, `load_to_db` | Write `summary.csv` and SQLite table |

## Build
```bash
docker build -t penguins-etl:0.1.0 .
```

## Run the pipeline
```bash
mkdir -p output
docker run --rm -v "$(pwd)/output:/app/output" penguins-etl:0.1.0
```
Sample data is included in the image. Results are written to `./output` on the host by the mounted folder it will remain after the container exits.

Expected console output (elapsed time differs):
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

## Run the tests inside container
```bash
docker run --rm penguins-etl:0.1.0 pytest -q
```
Prints PASS or FAIL for each test. It will return a non-zero exit status if any test fails. Expected: `8 passed`.

## Configuration
Optional environment variables (see `.env.example`), set by `-e NAME=value`:

| Variable | Default | Meaning |
|---|---|---|
| `INPUT_PATH` | `data/penguins_sample.csv` | Insert CSV to the container |
| `OUTPUT_DIR` | `output` | Output folder to the container |
| `DB_PATH` | `output/penguins.db` | SQLite file to the container |

## Output
Results are saved in `output/` on the host:
- `output/summary.csv`
- `output/penguins.db` (SQLite table `penguin_summary`)

Expected `summary.csv` (& in `expected_output/summary.csv`):
```csv
species,island,count,avg_body_mass_kg
Adelie,Torgersen,5,3.580
Chinstrap,Dream,4,3.644
Gentoo,Biscoe,4,5.088
```

## Tests
Tests resides in`tests/test_pipeline.py`.

| Required case | Test |
|---|---|
| Extraction | `test_extract_reads_all_rows_and_fields`, `test_extract_missing_column_raises` |
| Transformation | `test_transform_converts_grams_to_kg_and_averages`, `test_transform_removes_exact_duplicates` |
| Invalid or missing data | `test_transform_rejects_missing_and_invalid_body_mass` |
| Loading | `test_load_writes_expected_columns_and_values`, `test_load_to_db_stores_expected_rows` |
| Complete pipeline | `test_full_pipeline_on_sample_matches_expected_output` |

## Extra credit
- **Run metrics:** Shown in console output that every run prints records read, rejected, duplicates removed, records written and elapsed seconds.
- **Database load:** Summary is in SQLite at `output/penguins.db`. Path comes from the `DB_PATH` environment variable.
- **Published image (GHCR, versioned):** run it without building:
  ```bash
  mkdir -p output
  docker run --rm -v "$(pwd)/output:/app/output" ghcr.io/anuwday/penguins:0.1.0
  ```
- **Cloud run (AWS EC2):** the published image was run on an EC2 instance. Run and saved output is shown below.
  ![EC2 run](assets/ec2-run.png)
  ![EC2 tests](assets/ec2-tests.png)
