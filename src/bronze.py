import argparse
import csv
import hashlib
import json
from pathlib import Path
import shutil

from src.config import load_config
from src.entities import ENTITIES
from src.logger import get_logger


def count_rows(path, entity_config):
    if entity_config["format"] == "json":
        with open(path, "r", encoding="utf-8") as file:
            return len(json.load(file))

    with open(path, "r", newline="", encoding="utf-8") as file:
        reader = csv.DictReader(file, delimiter=entity_config["delimiter"])
        return sum(1 for row in reader)


def file_hash(path):
    hash_value = hashlib.sha256()
    with open(path, "rb") as file:
        for chunk in iter(lambda: file.read(8192), b""):
            hash_value.update(chunk)
    return hash_value.hexdigest()


def run_bronze(environment="dev"):
    logger = get_logger("bronze", environment)
    logger.info("Bronze ingestion started")
    config = load_config(environment)
    project_root = Path(config["project_root"])
    load_date = config["load_date"]

    incoming_dir = project_root / config["incoming_path"] / load_date
    bronze_dir = project_root / config["output_path"] / "bronze"

    audit_rows = []

    for entity_config in ENTITIES:
        entity = entity_config["entity"]
        source_path = incoming_dir / entity_config["file_name"]

        if not source_path.exists():
            raise FileNotFoundError(f"Missing source file: {source_path}")

        target_dir = bronze_dir / entity / f"load_date={load_date}"
        target_dir.mkdir(parents=True, exist_ok=True)
        target_path = target_dir / entity_config["file_name"]

        #shutil.copy2(source_path, target_path)
        shutil.copyfile(source_path, target_path)
        row_count = count_rows(source_path, entity_config)

        audit_rows.append({
            "entity": entity,
            "load_date": load_date,
            "source_file": entity_config["file_name"],
            "bronze_path": str(target_path),
            "row_count": row_count,
            "sha256": file_hash(source_path),
            "status": "SUCCESS",
        })

        print(entity, row_count, "SUCCESS")

    audit_dir = bronze_dir / "_audit" / f"load_date={load_date}"
    audit_dir.mkdir(parents=True, exist_ok=True)
    audit_path = audit_dir / "bronze_audit.json"

    with open(audit_path, "w", encoding="utf-8") as file:
        json.dump(audit_rows, file, indent=2)

    print("Bronze audit:", audit_path)
    return audit_rows


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("--env", default="dev", choices=["dev", "prod"])
    args = parser.parse_args()
    run_bronze(args.env)


if __name__ == "__main__":
    main()