"""
Reproducible Dataset Generator for Urban Flood Risk Intelligence System
Scope: Hyderabad, Telangana (12 localities, 2021-2025)

Note: Generates structured, realistic synthetic data modeled on Hyderabad's
topography, monsoon patterns, nala/drainage bottlenecks, and locality densities
so the end-to-end SQL + Python + Power BI analytics pipeline is fully runnable.
"""

from pathlib import Path
import numpy as np
import pandas as pd

BASE_DIR = Path(__file__).resolve().parent.parent
DATA_DIR = BASE_DIR / "data"
DATA_DIR.mkdir(parents=True, exist_ok=True)

SEED = 2026
rng = np.random.default_rng(SEED)

# 12 Hyderabad localities with realistic coordinates, elevation (m), area (km2),
# 2025 baseline population, and structural vulnerability traits.
LOCALITIES = [
    # (id, name, lat, lon, elevation_m, area_sq_km, pop_2025, rain_mult, infra_vuln_bias)
    (1, "Begumpet",       17.4447, 78.4664, 504.0, 9.8,  215000, 1.15, 0.85),
    (2, "Khairatabad",    17.4106, 78.4608, 498.5, 8.4,  248000, 1.12, 0.88),
    (3, "Amberpet",       17.3920, 78.5152, 489.0, 7.6,  234000, 1.14, 0.92),
    (4, "LB Nagar",       17.3457, 78.5522, 496.0, 14.2, 312000, 1.18, 0.82),
    (5, "Old City (Charminar)", 17.3616, 78.4747, 491.5, 11.5, 365000, 1.10, 0.90),
    (6, "Kukatpally",     17.4948, 78.3996, 536.0, 16.4, 398000, 1.08, 0.68),
    (7, "Secunderabad",   17.4399, 78.4983, 518.0, 13.1, 286000, 1.06, 0.62),
    (8, "Malkajgiri",     17.4474, 78.5290, 512.0, 12.6, 268000, 1.07, 0.72),
    (9, "Uppal",          17.4018, 78.5602, 486.5, 13.8, 254000, 1.12, 0.84),
    (10, "Madhapur",      17.4483, 78.3915, 548.0, 10.9, 198000, 1.02, 0.45),
    (11, "Rajendranagar", 17.3193, 78.4014, 522.0, 18.5, 182000, 0.98, 0.50),
    (12, "Jubilee Hills", 17.4319, 78.4071, 568.0, 11.2, 164000, 0.96, 0.30),
]


def build_locations() -> pd.DataFrame:
    rows = [
        {
            "location_id": loc[0],
            "location_name": loc[1],
            "latitude": loc[2],
            "longitude": loc[3],
            "elevation": loc[4],
            "area_sq_km": loc[5],
        }
        for loc in LOCALITIES
    ]
    return pd.DataFrame(rows)


def build_population() -> pd.DataFrame:
    rows = []
    years = [2021, 2022, 2023, 2024, 2025]
    for loc in LOCALITIES:
        loc_id, _, _, _, _, area, pop_2025, _, _ = loc
        for idx, yr in enumerate(years):
            growth_factor = 0.92 + 0.02 * idx
            pop_yr = int(round(pop_2025 * growth_factor, -2))
            density = round(pop_yr / area, 2)
            rows.append(
                {
                    "location_id": loc_id,
                    "population": pop_yr,
                    "population_density": density,
                    "year": yr,
                }
            )
    return pd.DataFrame(rows)


def build_infrastructure() -> pd.DataFrame:
    infra_types = [
        ("Storm Drain", 42.0),
        ("Nala Channel", 85.0),
        ("Road Culvert", 28.0),
        ("Pumping Station", 110.0),
    ]
    rows = []
    infra_id = 1
    for loc in LOCALITIES:
        loc_id, _, _, _, _, _, _, _, vuln_bias = loc
        for itype, base_cap in infra_types:
            # Higher vuln_bias => more likely Poor condition and lower effective capacity
            roll = rng.random()
            if roll < vuln_bias * 0.72:
                cond = "Poor"
                cap = round(base_cap * rng.uniform(0.45, 0.70), 2)
            elif roll < vuln_bias * 0.95 + 0.20:
                cond = "Fair"
                cap = round(base_cap * rng.uniform(0.70, 0.92), 2)
            else:
                cond = "Good"
                cap = round(base_cap * rng.uniform(0.95, 1.25), 2)

            rows.append(
                {
                    "infrastructure_id": infra_id,
                    "location_id": loc_id,
                    "infrastructure_type": itype,
                    "condition": cond,
                    "capacity": cap,
                }
            )
            infra_id += 1
    return pd.DataFrame(rows)


def build_rainfall_and_incidents(infra_df: pd.DataFrame) -> tuple[pd.DataFrame, pd.DataFrame]:
    dates = pd.date_range("2021-01-01", "2025-12-31", freq="D")
    rain_rows = []
    incident_rows = []
    rain_id = 1
    incident_id = 1

    poor_share = (
        infra_df.assign(is_poor=(infra_df["condition"] == "Poor").astype(float))
        .groupby("location_id")["is_poor"]
        .mean()
        .to_dict()
    )

    # Monthly wet-day probabilities & intensity scale for Hyderabad climate
    month_prob = {
        1: 0.03, 2: 0.03, 3: 0.05, 4: 0.08, 5: 0.14,
        6: 0.42, 7: 0.56, 8: 0.54, 9: 0.48, 10: 0.28, 11: 0.10, 12: 0.04,
    }
    month_scale = {
        1: 6.0, 2: 7.0, 3: 10.0, 4: 14.0, 5: 20.0,
        6: 26.0, 7: 34.0, 8: 33.0, 9: 31.0, 10: 27.0, 11: 15.0, 12: 8.0,
    }

    damage_templates = {
        "Low": "Localized street waterlogging and traffic slowdown",
        "Moderate": "Junction inundation, residential lane waterlogging, minor commercial disruption",
        "High": "Submerged arterial roads, low-lying home water entry, drainage overflow",
        "Severe": "Major nala overflow, severe traffic paralysis, basement flooding and emergency pumping",
    }

    elev_map = {loc[0]: loc[4] for loc in LOCALITIES}
    min_elev, max_elev = 486.5, 568.0

    for d in dates:
        m = d.month
        p_wet = month_prob[m]
        # Slight upward extreme rainfall tendency 2021 -> 2025
        yr_boost = 1.0 + 0.03 * (d.year - 2021)

        # City-wide storm trigger on some monsoon days
        city_storm = rng.random() < (0.045 if m in (7, 8, 9, 10) else 0.005)

        for loc in LOCALITIES:
            loc_id, _, _, _, elev, _, _, rain_mult, _ = loc
            if not (city_storm or rng.random() < p_wet):
                continue

            base = rng.gamma(shape=1.6, scale=month_scale[m] * 0.55)
            if city_storm:
                base += rng.uniform(38.0, 92.0)

            rainfall_mm = round(float(max(1.5, base * rain_mult * yr_boost)), 2)
            duration = round(float(np.clip(rainfall_mm / rng.uniform(7.5, 16.0), 0.5, 18.0)), 2)

            rain_rows.append(
                {
                    "rainfall_id": rain_id,
                    "date": d.strftime("%Y-%m-%d"),
                    "location_id": loc_id,
                    "rainfall_mm": rainfall_mm,
                    "rainfall_duration": duration,
                }
            )
            rain_id += 1

            # Terrain vulnerability (lower elevation -> higher risk)
            terrain_vuln = (max_elev - elev) / (max_elev - min_elev)
            drain_vuln = poor_share.get(loc_id, 0.4)

            if rainfall_mm >= 42.0:
                intensity_factor = (rainfall_mm - 35.0) / 100.0
                flood_prob = np.clip(
                    0.06 + 0.42 * intensity_factor + 0.24 * terrain_vuln + 0.22 * drain_vuln,
                    0.0,
                    0.92,
                )
                if rng.random() < flood_prob:
                    severity_score = rainfall_mm * 0.55 + terrain_vuln * 35.0 + drain_vuln * 28.0
                    if severity_score >= 92:
                        severity = "Severe"
                        roads = int(rng.integers(6, 15))
                    elif severity_score >= 68:
                        severity = "High"
                        roads = int(rng.integers(4, 9))
                    elif severity_score >= 48:
                        severity = "Moderate"
                        roads = int(rng.integers(2, 5))
                    else:
                        severity = "Low"
                        roads = int(rng.integers(1, 3))

                    incident_rows.append(
                        {
                            "incident_id": incident_id,
                            "incident_date": d.strftime("%Y-%m-%d"),
                            "location_id": loc_id,
                            "severity": severity,
                            "affected_roads": roads,
                            "reported_damage": damage_templates[severity],
                        }
                    )
                    incident_id += 1

    return pd.DataFrame(rain_rows), pd.DataFrame(incident_rows)


def main() -> None:
    locations_df = build_locations()
    population_df = build_population()
    infrastructure_df = build_infrastructure()
    rainfall_df, incidents_df = build_rainfall_and_incidents(infrastructure_df)

    locations_df.to_csv(DATA_DIR / "locations.csv", index=False)
    population_df.to_csv(DATA_DIR / "population.csv", index=False)
    infrastructure_df.to_csv(DATA_DIR / "infrastructure.csv", index=False)
    rainfall_df.to_csv(DATA_DIR / "rainfall.csv", index=False)
    incidents_df.to_csv(DATA_DIR / "flood_incidents.csv", index=False)

    print(
        f"Generated dataset in {DATA_DIR}:\n"
        f"  locations.csv:       {len(locations_df)} rows\n"
        f"  population.csv:      {len(population_df)} rows\n"
        f"  infrastructure.csv:  {len(infrastructure_df)} rows\n"
        f"  rainfall.csv:        {len(rainfall_df)} rows\n"
        f"  flood_incidents.csv: {len(incidents_df)} rows"
    )


if __name__ == "__main__":
    main()
