import argparse

from src.bronze import run_bronze
from src.gold import run_gold
from src.silver import run_silver


def run_pipeline(environment="dev"):
    print(f"Starting ALPFA pipeline for {environment}")
    run_bronze(environment)
    run_silver(environment)
    run_gold(environment)
    print(f"ALPFA pipeline completed for {environment}")


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("--env", default="dev", choices=["dev", "prod"])
    args = parser.parse_args()
    run_pipeline(args.env)


if __name__ == "__main__":
    main()