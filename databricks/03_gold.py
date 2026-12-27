dbutils.widgets.text("env", "dev")
env = dbutils.widgets.get("env")
load_date = "2026-12-27"
catalog = f"alpfa_{env}"

spark.sql(f"""
CREATE OR REPLACE TABLE {catalog}.gold.dealer_retention_summary
USING DELTA
AS
WITH assigned AS (
    SELECT assigned_dealer_id AS dealer_id, COUNT(DISTINCT vin) AS assigned_vehicles
    FROM {catalog}.silver.customer_vehicle_dealer
    GROUP BY assigned_dealer_id
),
retained AS (
    SELECT c.assigned_dealer_id AS dealer_id, COUNT(DISTINCT c.vin) AS retained_vehicles
    FROM {catalog}.silver.customer_vehicle_dealer c
    JOIN {catalog}.silver.service s
      ON c.vin = s.vin
     AND c.assigned_dealer_id = s.dealer_id
    WHERE CAST(s.service_date AS DATE) >= DATE_ADD(CAST('{load_date}' AS DATE), -365)
      AND CAST(s.service_date AS DATE) <= CAST('{load_date}' AS DATE)
    GROUP BY c.assigned_dealer_id
)
SELECT
    d.dealer_id,
    d.dealer_name,
    d.region,
    d.city,
    a.assigned_vehicles,
    COALESCE(r.retained_vehicles, 0) AS retained_vehicles,
    ROUND(COALESCE(r.retained_vehicles, 0) * 100.0 / a.assigned_vehicles, 2) AS retention_percentage,
    CAST('{load_date}' AS DATE) AS load_date
FROM {catalog}.silver.dealer_profile d
JOIN assigned a ON d.dealer_id = a.dealer_id
LEFT JOIN retained r ON d.dealer_id = r.dealer_id
""")

spark.sql(f"""
CREATE OR REPLACE TABLE {catalog}.gold.vehicle_vector
USING DELTA
AS
WITH service_agg AS (
    SELECT
        vin,
        MAX(CAST(service_date AS DATE)) AS last_service_date,
        COUNT(*) AS service_count,
        SUM(CAST(service_amount AS DOUBLE)) AS total_service_amount
    FROM {catalog}.silver.service
    GROUP BY vin
),
warranty_agg AS (
    SELECT vin, MAX(CAST(warranty_end_date AS DATE)) AS warranty_end_date
    FROM {catalog}.silver.warranty_contract
    GROUP BY vin
),
inspection_agg AS (
    SELECT
        vin,
        MAX(CAST(inspection_date AS DATE)) AS last_inspection_date,
        SUM(CASE WHEN UPPER(checklist_status) = 'FAIL' THEN 1 ELSE 0 END) AS failed_checklist_items
    FROM {catalog}.silver.vehicle_inspection_checklist
    GROUP BY vin
),
appointment_agg AS (
    SELECT vin, MIN(CAST(appointment_date AS DATE)) AS next_appointment_date
    FROM {catalog}.silver.appointment
    WHERE CAST(appointment_date AS DATE) >= CAST('{load_date}' AS DATE)
    GROUP BY vin
)
SELECT
    c.vin,
    c.customer_id,
    c.assigned_dealer_id AS dealer_id,
    d.dealer_name,
    d.region,
    s.model,
    CAST(s.sale_date AS DATE) AS sale_date,
    DATEDIFF(CAST('{load_date}' AS DATE), CAST(s.sale_date AS DATE)) AS vehicle_age_days,
    sa.last_service_date,
    DATEDIFF(CAST('{load_date}' AS DATE), sa.last_service_date) AS days_since_last_service,
    COALESCE(sa.service_count, 0) AS service_count,
    COALESCE(sa.total_service_amount, 0) AS total_service_amount,
    CASE WHEN w.warranty_end_date >= CAST('{load_date}' AS DATE) THEN 'ACTIVE' ELSE 'EXPIRED' END AS warranty_status,
    ia.last_inspection_date,
    COALESCE(ia.failed_checklist_items, 0) AS failed_checklist_items,
    aa.next_appointment_date,
    CASE WHEN sa.last_service_date IS NULL OR DATEDIFF(CAST('{load_date}' AS DATE), sa.last_service_date) > 180 THEN true ELSE false END AS service_due_flag,
    CASE WHEN sa.last_service_date >= DATE_ADD(CAST('{load_date}' AS DATE), -365) THEN 'RETAINED' ELSE 'AT_RISK' END AS retention_status,
    CAST('{load_date}' AS DATE) AS load_date
FROM {catalog}.silver.customer_vehicle_dealer c
LEFT JOIN {catalog}.silver.dealer_profile d ON c.assigned_dealer_id = d.dealer_id
LEFT JOIN {catalog}.silver.sales s ON c.vin = s.vin
LEFT JOIN service_agg sa ON c.vin = sa.vin
LEFT JOIN warranty_agg w ON c.vin = w.vin
LEFT JOIN inspection_agg ia ON c.vin = ia.vin
LEFT JOIN appointment_agg aa ON c.vin = aa.vin
""")

print("dealer_retention_summary", spark.table(f"{catalog}.gold.dealer_retention_summary").count())
print("vehicle_vector", spark.table(f"{catalog}.gold.vehicle_vector").count())

display(spark.table(f"{catalog}.gold.dealer_retention_summary").orderBy("dealer_id"))