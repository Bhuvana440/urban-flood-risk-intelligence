-- ============================================================================
-- Urban Flood Risk Intelligence & Infrastructure Analytics (Hyderabad, Telangana)
-- Relational Database Schema (MySQL 8+ / PostgreSQL compatible)
-- ============================================================================

CREATE TABLE locations (
    location_id   INT PRIMARY KEY,
    location_name VARCHAR(120) NOT NULL,
    latitude      DECIMAL(9, 6) NOT NULL,
    longitude     DECIMAL(9, 6) NOT NULL,
    elevation     DECIMAL(7, 2) NOT NULL, -- meters above sea level
    area_sq_km    DECIMAL(7, 2) NOT NULL
);

CREATE TABLE rainfall (
    rainfall_id       INT PRIMARY KEY,
    date              DATE NOT NULL,
    location_id       INT NOT NULL,
    rainfall_mm       DECIMAL(7, 2) NOT NULL,
    rainfall_duration DECIMAL(5, 2) NOT NULL, -- hours
    CONSTRAINT fk_rainfall_location
        FOREIGN KEY (location_id) REFERENCES locations(location_id)
);

CREATE TABLE flood_incidents (
    incident_id     INT PRIMARY KEY,
    incident_date   DATE NOT NULL,
    location_id     INT NOT NULL,
    severity        VARCHAR(30) NOT NULL, -- Low, Moderate, High, Severe
    affected_roads  INT NOT NULL,
    reported_damage VARCHAR(255) NOT NULL,
    CONSTRAINT fk_incident_location
        FOREIGN KEY (location_id) REFERENCES locations(location_id)
);

CREATE TABLE population (
    location_id        INT NOT NULL,
    population         INT NOT NULL,
    population_density DECIMAL(10, 2) NOT NULL, -- persons per sq km
    year               INT NOT NULL,
    PRIMARY KEY (location_id, year),
    CONSTRAINT fk_population_location
        FOREIGN KEY (location_id) REFERENCES locations(location_id)
);

CREATE TABLE infrastructure (
    infrastructure_id   INT PRIMARY KEY,
    location_id         INT NOT NULL,
    infrastructure_type VARCHAR(80) NOT NULL,
    condition           VARCHAR(30) NOT NULL, -- Poor, Fair, Good
    capacity            DECIMAL(10, 2) NOT NULL, -- m3/s or drainage capacity index
    CONSTRAINT fk_infrastructure_location
        FOREIGN KEY (location_id) REFERENCES locations(location_id)
);

CREATE INDEX idx_rainfall_loc_date ON rainfall (location_id, date);
CREATE INDEX idx_incidents_loc_date ON flood_incidents (location_id, incident_date);
CREATE INDEX idx_infra_loc ON infrastructure (location_id);

-- Analytical View: Core Area KPIs (FFI, FID, Population Exposure)
CREATE VIEW vw_area_risk_kpis AS
SELECT
    l.location_id,
    l.location_name,
    l.latitude,
    l.longitude,
    l.elevation,
    l.area_sq_km,
    p.population AS latest_population,
    p.population_density,
    COUNT(DISTINCT fi.incident_id) AS total_incidents,
    ROUND(COUNT(DISTINCT fi.incident_id) / 5.0, 2) AS flood_frequency_index,
    ROUND(COUNT(DISTINCT fi.incident_id) / NULLIF(l.area_sq_km, 0), 2) AS flood_incident_density,
    COALESCE(SUM(fi.affected_roads), 0) AS total_affected_roads,
    ROUND(AVG(r.rainfall_mm), 2) AS avg_event_rainfall_mm,
    SUM(CASE WHEN r.rainfall_mm >= 64.5 THEN 1 ELSE 0 END) AS extreme_rainfall_days
FROM locations l
LEFT JOIN flood_incidents fi ON l.location_id = fi.location_id
LEFT JOIN rainfall r ON l.location_id = r.location_id
LEFT JOIN population p ON l.location_id = p.location_id AND p.year = 2025
GROUP BY
    l.location_id, l.location_name, l.latitude, l.longitude,
    l.elevation, l.area_sq_km, p.population, p.population_density;
