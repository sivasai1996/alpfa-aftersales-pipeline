Copy this into README.md

# ALPFA Aftersales Data Pipeline

End-to-end medallion data pipeline for automotive aftersales retention analytics, built with Python, SQL, Apache Airflow, Docker, Databricks, Delta Lake, Unity Catalog and GitHub Actions.

## Business problem

Customers buy vehicles from dealers but many stop returning for service. Dealer, sales, service, warranty, appointment and inspection data arrives as daily files from multiple dealers. This project creates a central, validated view of assigned vehicles, service history, dealer retention and service-due vehicles for BI, CRM and analytics teams.

## Architecture

Source files (CSV, TSV, JSON)
  -> Bronze: raw landing with load_date, source_file and ingestion timestamp
  -> Silver: required-field validation, duplicate business-key handling, error records, audit counts, flattened inspection checklist
  -> Gold: dealer retention summary and one-row-per-VIN vehicle vector

Local implementation: Python + SQLite + SQL, orchestrated by Airflow in Docker.
Databricks implementation: PySpark + Delta Lake + Unity Catalog, orchestrated by Databricks Jobs.

## Environments

- DEV: local Airflow port 8080, Databricks catalog alpfa_dev
- PROD: local Airflow port 8081, Databricks catalog alpfa_prod
- Same code promoted from dev branch to main branch through Pull Request
- GitHub Actions runs unit tests and publishes Docker image to GHCR

## Source entities

dealer_profile, sales, service, customer_vehicle_dealer, warranty_contract, appointment, vehicle_inspection, communication_preference

## Validation and reconciliation

- Missing required fields go to error_records with reason
- Duplicate business keys go to error_records
- Source count = Silver count + error count
- Example: sales 1004 = 1000 Silver + 4 errors; service 1762 = 1754 Silver + 8 errors
- Vehicle inspection checklist flattened from 300 inspections to 1800 rows

## Gold outputs

- dealer_retention_summary: 10 dealers, overall retention 65%
- vehicle_vector: 1000 rows, one row per VIN, with vehicle age, last service, service count/amount, warranty status, inspection failures, next appointment, service-due flag and retention status

## Local run

python -m src.generate_sample_data --env dev
python -m src.pipeline --env dev
python -m unittest discover -s tests -v

Airflow DEV:
docker compose --env-file .env.dev up -d
Open http://localhost:8080

Airflow PROD:
docker compose --env-file .env.prod up -d
Open http://localhost:8081

## Databricks run

1. Run databricks/00_setup.sql to create catalogs, schemas and landing volumes.
2. Upload source files to the bronze landing volume.
3. Run notebooks 01_bronze, 02_silver and 03_gold, or run Databricks Job with env parameter dev/prod.

## CI/CD

GitHub Actions on push to dev/main and Pull Request to main:
- Install dependencies
- Run unit tests
- Build Docker image
- Publish image to GitHub Container Registry (GHCR)

## Project note

Synthetic data is used for this hands-on rebuild. No real customer or company data is included.
