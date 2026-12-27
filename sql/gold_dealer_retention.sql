DROP TABLE IF EXISTS gold_dealer_retention_summary;

CREATE TABLE gold_dealer_retention_summary AS
WITH params AS (
    SELECT MAX(load_date) AS as_of_date
    FROM silver_sales
),
assigned AS (
    SELECT
        assigned_dealer_id AS dealer_id,
        COUNT(DISTINCT vin) AS assigned_vehicles
    FROM silver_customer_vehicle_dealer
    GROUP BY assigned_dealer_id
),
serviced AS (
    SELECT
        m.assigned_dealer_id AS dealer_id,
        COUNT(DISTINCT m.vin) AS retained_vehicles
    FROM silver_customer_vehicle_dealer m
    JOIN silver_service s
        ON s.vin = m.vin
       AND s.dealer_id = m.assigned_dealer_id
    CROSS JOIN params p
    WHERE s.service_date >= date(p.as_of_date, '-12 months')
      AND s.service_date <= p.as_of_date
    GROUP BY m.assigned_dealer_id
)
SELECT
    d.dealer_id,
    d.dealer_name,
    d.region,
    d.city,
    a.assigned_vehicles,
    COALESCE(s.retained_vehicles, 0) AS retained_vehicles,
    ROUND(
        100.0 * COALESCE(s.retained_vehicles, 0) / a.assigned_vehicles,
        2
    ) AS retention_pct,
    (SELECT as_of_date FROM params) AS load_date
FROM silver_dealer_profile d
JOIN assigned a
    ON a.dealer_id = d.dealer_id
LEFT JOIN serviced s
    ON s.dealer_id = d.dealer_id;