from pathlib import Path

import yaml


PROJECT_ROOT = Path(__file__).resolve().parents[1]


def load_config(environment="dev"):
    if environment not in ("dev", "prod"):
        raise ValueError("environment must be dev or prod")

    config_path = PROJECT_ROOT / "config" / f"{environment}.yaml"

    with open(config_path, "r", encoding="utf-8") as file:
        config = yaml.safe_load(file)

    config["project_root"] = str(PROJECT_ROOT)
    return config


if __name__ == "__main__":
    print(load_config("dev"))
    print(load_config("prod"))