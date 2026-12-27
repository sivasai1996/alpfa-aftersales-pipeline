FROM apache/airflow:2.10.5-python3.11

WORKDIR /opt/airflow/project

COPY requirements.txt .
RUN pip install --no-cache-dir -r requirements.txt

COPY src ./src
COPY sql ./sql
COPY config ./config
COPY dags /opt/airflow/dags