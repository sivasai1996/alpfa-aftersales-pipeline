import os
import sys
from datetime import datetime, timedelta

sys.path.insert(0, "/opt/airflow/project")

from airflow import DAG
from airflow.operators.python import PythonOperator

from src.bronze import run_bronze
from src.gold import run_gold
from src.silver import run_silver


ENVIRONMENT = os.getenv("ALPFA_ENV", "dev")

default_args = {
    "owner": "sivasai",
    "retries": 1,
    "retry_delay": timedelta(minutes=2),
}

with DAG(
    dag_id="alpfa_aftersales_pipeline",
    description="ALPFA Bronze Silver Gold pipeline",
    start_date=datetime(2026, 12, 26),
    schedule_interval=None,
    catchup=False,
    max_active_runs=1,
    default_args=default_args,
    tags=["alpfa", ENVIRONMENT],
) as dag:

    bronze_task = PythonOperator(
        task_id="bronze_ingestion",
        python_callable=run_bronze,
        op_kwargs={"environment": ENVIRONMENT},
    )

    silver_task = PythonOperator(
        task_id="silver_validation",
        python_callable=run_silver,
        op_kwargs={"environment": ENVIRONMENT},
    )

    gold_task = PythonOperator(
        task_id="gold_build",
        python_callable=run_gold,
        op_kwargs={"environment": ENVIRONMENT},
    )

    bronze_task >> silver_task >> gold_task