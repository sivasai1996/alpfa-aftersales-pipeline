import argparse
import csv
from datetime import date
import json
from pathlib import Path
import sqlite3

from src.config import load_config
from src.entities import ENTITIES
from src.logger import get_logger


def read_rows(path, entity_config):
    if entity_config["format"] == "json":
        with open(path, "r", encoding="utf-8") as file:
            return json.load(file)

    with open(path, "r", newline="", encoding="utf-8") as file:
        reader = csv.DictReader(file, delimiter=entity_config["delimiter"])
        return list(reader)


def validate_rows(rows, entity_config):
    clean_rows = []
    error_rows = []
    seen_keys = set()
    business_key = entity_config["business_key"]

    for row in rows:
        error_reason = None

        for field in entity_config["required_fields"]:
            if row.get(field) is None or str(row.get(field)).strip() == "":
                error_reason = f"Missing required field: {field}"
                break

        if error_reason is None:
            key_value = str(row.get(business_key))
            if key_value in seen_keys:
                error_reason = f"Duplicate business key: {business_key}={key_value}"
            else:
                seen_keys.add(key_value)

        if error_reason is None:
            for field, value in row.items():
                if field.endswith("_date") and value:
                    try:
                        date.fromisoformat(str(value))
                    except ValueError:
                        error_reason = f"Invalid date: {field}={value}"
                        break

        if error_reason:
            error_rows.append({
                "entity": entity_config["entity"],
                "business_key": str(row.get(business_key, "")),
                "error_reason": error_reason,
                "record_json": json.dumps(row, default=str),
            })
        else:
            clean_rows.append(dict(row))

    return clean_rows, error_rows


def load_table(connection, table_name, rows, load_date):
    if not rows:
        return

    columns = list(rows[0].keys()) + ["load_date"]
    column_sql = ", ".join(f'"{column}" TEXT' for column in columns)

    connection.execute(
        f'CREATE TABLE IF NOT EXISTS "{table_name}" ({column_sql})'
    )
    connection.execute(
        f'DELETE FROM "{table_name}" WHERE load_date = ?',
        (load_date,),
    )

    placeholders = ", ".join("?" for column in columns)
    column_names = ", ".join(f'"{column}"' for column in columns)
    values = []

    for row in rows:
        values.append([row.get(column, "") for column in columns[:-1]] + [load_date])

    connection.executemany(
        f'INSERT INTO "{table_name}" ({column_names}) VALUES ({placeholders})',
        values,
    )


def run_silver(environment="dev"):
    logger = get_logger("silver", environment)
    logger.info("Silver validation started")
    config = load_config(environment)
    project_root = Path(config["project_root"])
    load_date = config["load_date"]

    bronze_dir = project_root / config["output_path"] / "bronze"
    database_path = project_root / config["database_path"]
    database_path.parent.mkdir(parents=True, exist_ok=True)

    connection = sqlite3.connect(database_path)

    connection.execute("""
        CREATE TABLE IF NOT EXISTS error_records (
            entity TEXT,
            business_key TEXT,
            error_reason TEXT,
            record_json TEXT,
            load_date TEXT
        )
    """)
    connection.execute(
        "DELETE FROM error_records WHERE load_date = ?",
        (load_date,),
    )

    connection.execute("""
        CREATE TABLE IF NOT EXISTS pipeline_audit (
            layer TEXT,
            entity TEXT,
            source_count INTEGER,
            silver_count INTEGER,
            error_count INTEGER,
            load_date TEXT,
            status TEXT
        )
    """)
    connection.execute(
        "DELETE FROM pipeline_audit WHERE layer = 'silver' AND load_date = ?",
        (load_date,),
    )

    all_errors = []

    for entity_config in ENTITIES:
        entity = entity_config["entity"]
        bronze_path = (
            bronze_dir
            / entity
            / f"load_date={load_date}"
            / entity_config["file_name"]
        )

        rows = read_rows(bronze_path, entity_config)
        clean_rows, error_rows = validate_rows(rows, entity_config)
        all_errors.extend(error_rows)

        if entity == "vehicle_inspection":
            checklist_rows = []
            for row in clean_rows:
                for item in row["checklist"]:
                    checklist_rows.append({
                        "inspection_id": row["inspection_id"],
                        "vin": row["vin"],
                        "dealer_id": row["dealer_id"],
                        "inspection_date": row["inspection_date"],
                        "checklist_item": item["item"],
                        "checklist_status": item["status"],
                    })
                row["checklist"] = json.dumps(row["checklist"])

            load_table(
                connection,
                "silver_vehicle_inspection_checklist",
                checklist_rows,
                load_date,
            )
            print("silver_vehicle_inspection_checklist", len(checklist_rows))

        load_table(connection, f"silver_{entity}", clean_rows, load_date)

        if len(rows) != len(clean_rows) + len(error_rows):
            raise ValueError(f"Reconciliation failed for {entity}")

        connection.execute(
            """
            INSERT INTO pipeline_audit
            VALUES (?, ?, ?, ?, ?, ?, ?)
            """,
            (
                "silver",
                entity,
                len(rows),
                len(clean_rows),
                len(error_rows),
                load_date,
                "SUCCESS",
            ),
        )

        print(entity, "source", len(rows),
              "silver", len(clean_rows),
              "error", len(error_rows))

    load_table(connection, "error_records", all_errors, load_date)
    connection.commit()
    connection.close()

    print("Silver database:", database_path)


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("--env", default="dev", choices=["dev", "prod"])
    args = parser.parse_args()
    run_silver(args.env)


if __name__ == "__main__":
    main()