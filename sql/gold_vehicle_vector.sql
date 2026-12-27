DROP TABLE IF EXISTS gold_vehicle_vector;

CREATE TABLE gold_vehicle_vector AS
WITH params AS (
    SELECT MAX(load_date) AS as_of_date
    FROM silver_sales
),
service_agg AS (
    SELECT
        vin,
        COUNT(*) AS service_count,
        MAX(service_date) AS last_service_date,
        SUM(CAST(service_amount AS REAL)) AS total_service_amount
    FROM silver_service
    GROUP BY vin
),
inspection_agg AS (
    SELECT
        vin,
        MAX(inspection_date) AS last_inspection_date,
        SUM(CASE WHEN checklist_status = 'FAIL' THEN 1 ELSE 0 END)
            AS failed_checklist_items
    FROM silver_vehicle_inspection_checklist
    GROUP BY vin
),
next_appointment AS (
    SELECT
        vin,
        MIN(appointment_date) AS next_appointment_date
    FROM silver_appointment
    WHERE appointment_date >= (SELECT as_of_date FROM params)
    GROUP BY vin
)
SELECT
    m.vin,
    m.customer_id,
    m.assigned_dealer_id AS dealer_id,
    d.region,
    s.model,
    s.sale_date,
    CAST(julianday(p.as_of_date) - julianday(s.sale_date) AS INTEGER)
        AS vehicle_age_days,
    sa.last_service_date,
    CASE
        WHEN sa.last_service_date IS NULL THEN NULL
        ELSE CAST(
            julianday(p.as_of_date) - julianday(sa.last_service_date)
            AS INTEGER
        )
    END AS days_since_last_service,
    COALESCE(sa.service_count, 0) AS service_count,
    COALESCE(sa.total_service_amount, 0) AS total_service_amount,
    w.status AS warranty_status,
    ia.last_inspection_date,
    COALESCE(ia.failed_checklist_items, 0) AS failed_checklist_items,
    na.next_appointment_date,
    CASE
        WHEN sa.last_service_date IS NULL THEN 'Y'
        WHEN julianday(p.as_of_date) - julianday(sa.last_service_date) > 180
            THEN 'Y'
        ELSE 'N'
    END AS service_due_flag,
    CASE
        WHEN sa.last_service_date >= date(p.as_of_date, '-12 months')
            THEN 'RETAINED'
        ELSE 'AT_RISK'
    END AS retention_status,
    p.as_of_date AS load_date
FROM silver_customer_vehicle_dealer m
JOIN silver_sales s
    ON s.vin = m.vin
JOIN silver_dealer_profile d
    ON d.dealer_id = m.assigned_dealer_id
CROSS JOIN params p
LEFT JOIN service_agg sa
    ON sa.vin = m.vin
LEFT JOIN silver_warranty_contract w
    ON w.vin = m.vin
LEFT JOIN inspection_agg ia
    ON ia.vin = m.vin
LEFT JOIN next_appointment na
    ON na.vin = m.vin;