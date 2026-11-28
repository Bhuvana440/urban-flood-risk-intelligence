-- ============================================================================
-- Analytical SQL Queries Answering Project Objectives (1 - 7)
-- ============================================================================

-- 1. Geographical areas experiencing the highest frequency of flooding & repeat flooding
SELECT
    l.location_name,
    COUNT(fi.incident_id) AS incident_count,
    ROUND(COUNT(fi.incident_id) / 5.0, 2) AS flood_frequency_index_per_year,
    ROUND(COUNT(fi.incident_id) / l.area_sq_km, 2) AS flood_incident_density_per_sqkm,
    SUM(CASE WHEN fi.severity IN ('High', 'Severe') THEN 1 ELSE 0 END) AS high_or_severe_count
FROM locations l
LEFT JOIN flood_incidents fi ON l.location_id = fi.location_id
GROUP BY l.location_id, l.location_name, l.area_sq_km
ORDER BY incident_count DESC;

-- 2. Rainfall conditions associated with flood incidents
SELECT
    CASE
        WHEN r.rainfall_mm < 35 THEN 'Moderate (<35 mm)'
        WHEN r.rainfall_mm < 64.5 THEN 'Heavy (35 - 64.4 mm)'
        WHEN r.rainfall_mm < 115.5 THEN 'Very Heavy (64.5 - 115.4 mm)'
        ELSE 'Extremely Heavy (>=115.5 mm)'
    END AS rainfall_band,
    COUNT(fi.incident_id) AS flood_incidents,
    ROUND(AVG(r.rainfall_mm), 2) AS avg_rainfall_mm,
    ROUND(AVG(r.rainfall_duration), 2) AS avg_duration_hrs
FROM flood_incidents fi
JOIN rainfall r
    ON fi.location_id = r.location_id
   AND fi.incident_date = r.date
GROUP BY rainfall_band
ORDER BY flood_incidents DESC;

-- 3. Months and seasons with highest flood risk
SELECT
    MONTH(fi.incident_date) AS month_num,
    CASE
        WHEN MONTH(fi.incident_date) BETWEEN 6 AND 9 THEN 'SW Monsoon (Jun-Sep)'
        WHEN MONTH(fi.incident_date) BETWEEN 10 AND 12 THEN 'NE / Post-Monsoon (Oct-Dec)'
        WHEN MONTH(fi.incident_date) BETWEEN 3 AND 5 THEN 'Pre-Monsoon (Mar-May)'
        ELSE 'Winter (Jan-Feb)'
    END AS season,
    COUNT(*) AS incident_count,
    SUM(fi.affected_roads) AS affected_roads
FROM flood_incidents fi
GROUP BY month_num, season
ORDER BY incident_count DESC;

-- 4. Population exposure in flood-prone localities
SELECT
    l.location_name,
    p.population,
    p.population_density,
    COUNT(fi.incident_id) AS total_incidents,
    CASE
        WHEN COUNT(fi.incident_id) >= 12 THEN 'High Flood-Prone'
        WHEN COUNT(fi.incident_id) >= 7 THEN 'Moderate Flood-Prone'
        ELSE 'Low Flood-Prone'
    END AS exposure_tier
FROM locations l
JOIN population p ON l.location_id = p.location_id AND p.year = 2025
LEFT JOIN flood_incidents fi ON l.location_id = fi.location_id
GROUP BY l.location_id, l.location_name, p.population, p.population_density
ORDER BY total_incidents DESC, p.population DESC;

-- 5. Road impact & drainage infrastructure vulnerability by area
SELECT
    l.location_name,
    COALESCE(SUM(fi.affected_roads), 0) AS total_affected_roads,
    COUNT(DISTINCT inf.infrastructure_id) AS asset_count,
    SUM(CASE WHEN inf.condition = 'Poor' THEN 1 ELSE 0 END) AS poor_condition_assets,
    ROUND(AVG(inf.capacity), 2) AS avg_drainage_capacity
FROM locations l
LEFT JOIN flood_incidents fi ON l.location_id = fi.location_id
LEFT JOIN infrastructure inf ON l.location_id = inf.location_id
GROUP BY l.location_id, l.location_name
ORDER BY poor_condition_assets DESC, total_affected_roads DESC;
