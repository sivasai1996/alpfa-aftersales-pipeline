from pyspark.sql import functions as F
from pyspark.sql.window import Window

dbutils.widgets.text("env", "dev")
env = dbutils.widgets.get("env")
load_date = "2026-12-27"
catalog = f"alpfa_{env}"

entities = [
    ("dealer_profile", "dealer_id", ["dealer_id"]),
    ("sales", "sale_id", ["sale_id", "vin", "customer_id", "dealer_id"]),
    ("service", "service_id", ["service_id", "vin", "customer_id", "dealer_id"]),
    ("customer_vehicle_dealer", "vin", ["customer_id", "vin", "assigned_dealer_id"]),
    ("warranty_contract", "warranty_id", ["warranty_id", "vin"]),
    ("appointment", "appointment_id", ["appointment_id", "vin", "customer_id"]),
    ("vehicle_inspection", "inspection_id", ["inspection_id", "vin", "dealer_id"]),
    ("communication_preference", "customer_id", ["customer_id"]),
]

error_dfs = []
audit_rows = []

for entity, business_key, required_fields in entities:
    bronze_df = spark.table(f"{catalog}.bronze.{entity}")

    window_spec = Window.partitionBy(business_key).orderBy(F.col("ingestion_ts").desc())

    checked_df = bronze_df.withColumn("row_number", F.row_number().over(window_spec))

    missing_condition = None
    for field in required_fields:
        condition = F.col(field).isNull() | (F.trim(F.col(field).cast("string")) == "")
        missing_condition = condition if missing_condition is None else missing_condition | condition

    checked_df = checked_df.withColumn(
        "error_reason",
        F.when(missing_condition, "Missing required field")
         .when(F.col("row_number") > 1, "Duplicate business key")
         .otherwise(None)
    )

    silver_df = checked_df.filter(F.col("error_reason").isNull()).drop("row_number", "error_reason")
    bad_df = checked_df.filter(F.col("error_reason").isNotNull())

    (
        silver_df.write
        .format("delta")
        .mode("overwrite")
        .option("overwriteSchema", "true")
        .saveAsTable(f"{catalog}.silver.{entity}")
    )

    error_df = bad_df.select(
        F.lit(entity).alias("entity"),
        F.col(business_key).cast("string").alias("business_key"),
        F.col("error_reason"),
        F.to_json(F.struct("*")).alias("record_json"),
        F.lit(load_date).alias("load_date")
    )
    error_dfs.append(error_df)

    source_count = bronze_df.count()
    silver_count = silver_df.count()
    error_count = bad_df.count()
    audit_rows.append((entity, source_count, silver_count, error_count, load_date))
    print(entity, "source", source_count, "silver", silver_count, "error", error_count)

all_errors_df = error_dfs[0]
for error_df in error_dfs[1:]:
    all_errors_df = all_errors_df.unionByName(error_df)

(
    all_errors_df.write
    .format("delta")
    .mode("overwrite")
    .option("overwriteSchema", "true")
    .saveAsTable(f"{catalog}.silver.error_records")
)

audit_df = spark.createDataFrame(
    audit_rows,
    ["entity", "source_count", "silver_count", "error_count", "load_date"]
)

(
    audit_df.write
    .format("delta")
    .mode("overwrite")
    .option("overwriteSchema", "true")
    .saveAsTable(f"{catalog}.silver.pipeline_audit")
)

inspection_df = spark.table(f"{catalog}.silver.vehicle_inspection")

checklist_df = inspection_df.select(
    "inspection_id",
    "vin",
    "dealer_id",
    "inspection_date",
    F.explode("checklist").alias("check_item"),
    "load_date"
).select(
    "inspection_id",
    "vin",
    "dealer_id",
    "inspection_date",
    F.col("check_item.item").alias("checklist_item"),
    F.col("check_item.status").alias("checklist_status"),
    "load_date"
)

(
    checklist_df.write
    .format("delta")
    .mode("overwrite")
    .option("overwriteSchema", "true")
    .saveAsTable(f"{catalog}.silver.vehicle_inspection_checklist")
)

print("checklist", checklist_df.count())
print("Silver completed")