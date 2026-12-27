from pyspark.sql import functions as F

dbutils.widgets.text("env", "dev")
env = dbutils.widgets.get("env")
load_date = "2026-12-27"
catalog = f"alpfa_{env}"
landing_path = f"/Volumes/{catalog}/bronze/landing"

entities = [
    ("dealer_profile", "dealer_profile.csv", "csv", ","),
    ("sales", "sales.csv", "csv", ","),
    ("service", "service.tsv", "csv", "\t"),
    ("customer_vehicle_dealer", "customer_vehicle_dealer.csv", "csv", ","),
    ("warranty_contract", "warranty_contract.csv", "csv", ","),
    ("appointment", "appointment.csv", "csv", ","),
    ("vehicle_inspection", "vehicle_inspection.json", "json", None),
    ("communication_preference", "communication_preference.csv", "csv", ","),
]

for entity, file_name, file_format, delimiter in entities:
    file_path = f"{landing_path}/{file_name}"

    if file_format == "json":
        df = spark.read.option("multiline", "true").json(file_path)
    else:
        df = (
            spark.read
            .option("header", "true")
            .option("delimiter", delimiter)
            .option("inferSchema", "false")
            .csv(file_path)
        )

    bronze_df = (
        df.withColumn("load_date", F.lit(load_date))
          .withColumn("source_file", F.lit(file_name))
          .withColumn("ingestion_ts", F.current_timestamp())
    )

    table_name = f"{catalog}.bronze.{entity}"

    (
        bronze_df.write
        .format("delta")
        .mode("overwrite")
        .option("overwriteSchema", "true")
        .saveAsTable(table_name)
    )

    print(entity, bronze_df.count(), table_name)