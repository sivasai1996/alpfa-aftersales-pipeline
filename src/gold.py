import argparse
import csv
from pathlib import Path
import sqlite3

from src.config import load_config
from src.logger import get_logger


def export_table(connection, table_name, output_path):
    cursor = connection.execute(f'SELECT * FROM "{table_name}"')
    columns = [description[0] for description in cursor.description]
    rows = cursor.fetchall()

    with open(output_path, "w", newline="", encoding="utf-8") as file:
        writer = csv.writer(file)
        writer.writerow(columns)
        writer.writerows(rows)

    print(table_name, len(rows), output_path)
    return rows


def run_gold(environment="dev"):
    logger = get_logger("gold", environment)
    logger.info("Gold build started")
    config = load_config(environment)
    project_root = Path(config["project_root"])
    database_path = project_root / config["database_path"]
    gold_dir = project_root / config["output_path"] / "gold"
    gold_dir.mkdir(parents=True, exist_ok=True)

    connection = sqlite3.connect(database_path)

    for sql_file in [
        "gold_dealer_retention.sql",
        "gold_vehicle_vector.sql",
    ]:
        sql_path = project_root / "sql" / sql_file
        sql_text = sql_path.read_text(encoding="utf-8")
        connection.executescript(sql_text)
        print("Executed", sql_file)

    connection.commit()

    retention_rows = export_table(
        connection,
        "gold_dealer_retention_summary",
        gold_dir / "dealer_retention_summary.csv",
    )
    export_table(
        connection,
        "gold_vehicle_vector",
        gold_dir / "vehicle_vector.csv",
    )

    print("Dealer retention:")
    for row in retention_rows:
        print(row)

    connection.close()


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("--env", default="dev", choices=["dev", "prod"])
    args = parser.parse_args()
    run_gold(args.env)


if __name__ == "__main__":
    main()