"""
Urban Flood Risk Intelligence & Infrastructure Analytics — Python Pipeline
Performs:
  A. Rainfall analysis (monthly, seasonal, extreme days, trends)
  B. Flood incident analysis (frequency, severity, area hotspots, repeat flooding)
  C. Geographic & population exposure analysis
  D. Relationship & correlation analysis (rainfall, elevation, density vs impact)
  E. KPIs (FFI, PE, FID, Composite RiskScore) + Weight Sensitivity Analysis
Exports CSV summaries, JSON metrics, and dashboard_data.js for the 5-page dashboard.
"""

import json
from pathlib import Path
import numpy as np
import pandas as pd

BASE_DIR = Path(__file__).resolve().parent.parent
DATA_DIR = BASE_DIR / "data"
OUT_DIR = BASE_DIR / "outputs"
OUT_DIR.mkdir(parents=True, exist_ok=True)


def min_max_norm(series: pd.Series) -> pd.Series:
    span = series.max() - series.min()
    if span == 0:
        return pd.Series(np.zeros(len(series)), index=series.index)
    return (series - series.min()) / span


def assign_season(month: int) -> str:
    if 6 <= month <= 9:
        return "SW Monsoon (Jun-Sep)"
    if 10 <= month <= 12:
        return "NE / Post-Monsoon (Oct-Dec)"
    if 3 <= month <= 5:
        return "Pre-Monsoon (Mar-May)"
    return "Winter (Jan-Feb)"


def assign_priority(score: float) -> str:
    if score >= 75:
        return "Critical"
    if score >= 55:
        return "High"
    if score >= 35:
        return "Medium"
    return "Low"


def main() -> None:
    locations = pd.read_csv(DATA_DIR / "locations.csv")
    rainfall = pd.read_csv(DATA_DIR / "rainfall.csv", parse_dates=["date"])
    incidents = pd.read_csv(DATA_DIR / "flood_incidents.csv", parse_dates=["incident_date"])
    population = pd.read_csv(DATA_DIR / "population.csv")
    infrastructure = pd.read_csv(DATA_DIR / "infrastructure.csv")

    study_years = rainfall["date"].dt.year.nunique()
    pop_latest = population[population["year"] == population["year"].max()].copy()

    # ------------------------------------------------------------------
    # A. Rainfall Analysis
    # ------------------------------------------------------------------
    rainfall["year"] = rainfall["date"].dt.year
    rainfall["month_num"] = rainfall["date"].dt.month
    rainfall["month_name"] = rainfall["date"].dt.strftime("%b")
    rainfall["season"] = rainfall["month_num"].apply(assign_season)
    rainfall["is_extreme"] = rainfall["rainfall_mm"] >= 64.5  # IMD Heavy/Very Heavy threshold

    city_daily_rain = (
        rainfall.groupby(["date", "year", "month_num", "month_name", "season"], as_index=False)
        .agg(
            mean_rainfall_mm=("rainfall_mm", "mean"),
            max_rainfall_mm=("rainfall_mm", "max"),
            extreme_stations=("is_extreme", "sum"),
        )
    )

    monthly_rain = (
        city_daily_rain.groupby(["month_num", "month_name"], as_index=False)
        .agg(
            avg_monthly_rain_mm=("mean_rainfall_mm", "sum"),
            rainy_days=("date", "count"),
            extreme_station_events=("extreme_stations", "sum"),
        )
    )
    monthly_rain["avg_monthly_rain_mm"] = (monthly_rain["avg_monthly_rain_mm"] / study_years).round(1)

    seasonal_rain = (
        city_daily_rain.groupby("season", as_index=False)
        .agg(
            total_station_avg_mm=("mean_rainfall_mm", "sum"),
            extreme_events=("extreme_stations", "sum"),
        )
    )
    seasonal_rain["avg_annual_mm"] = (seasonal_rain["total_station_avg_mm"] / study_years).round(1)

    annual_rain = (
        rainfall.groupby("year", as_index=False)
        .agg(
            avg_station_rain_mm=("rainfall_mm", "mean"),
            extreme_days_count=("is_extreme", "sum"),
        )
        .round(2)
    )

    # ------------------------------------------------------------------
    # B. Flood Incident Analysis
    # ------------------------------------------------------------------
    incidents["year"] = incidents["incident_date"].dt.year
    incidents["month_num"] = incidents["incident_date"].dt.month
    incidents["month_name"] = incidents["incident_date"].dt.strftime("%b")
    incidents["season"] = incidents["month_num"].apply(assign_season)

    monthly_incidents = (
        incidents.groupby(["month_num", "month_name"], as_index=False)
        .agg(
            incidents=("incident_id", "count"),
            affected_roads=("affected_roads", "sum"),
        )
    )

    monthly_summary = (
        monthly_rain.merge(monthly_incidents, on=["month_num", "month_name"], how="left")
        .fillna({"incidents": 0, "affected_roads": 0})
        .sort_values("month_num")
    )
    monthly_summary["incidents"] = monthly_summary["incidents"].astype(int)
    monthly_summary["affected_roads"] = monthly_summary["affected_roads"].astype(int)
    monthly_summary.to_csv(OUT_DIR / "monthly_summary.csv", index=False)

    severity_dist = (
        incidents["severity"]
        .value_counts()
        .reindex(["Severe", "High", "Moderate", "Low"], fill_value=0)
        .to_dict()
    )

    # Join incidents with same-day rainfall at that locality
    inc_rain = incidents.merge(
        rainfall[["date", "location_id", "rainfall_mm", "rainfall_duration"]],
        left_on=["incident_date", "location_id"],
        right_on=["date", "location_id"],
        how="left",
    )

    # ------------------------------------------------------------------
    # C & E. Area KPIs, Population Exposure & Composite Risk Score
    # ------------------------------------------------------------------
    area_inc = (
        incidents.groupby("location_id", as_index=False)
        .agg(
            total_incidents=("incident_id", "count"),
            high_severe_incidents=("severity", lambda s: s.isin(["High", "Severe"]).sum()),
            total_affected_roads=("affected_roads", "sum"),
            years_with_flood=("year", "nunique"),
        )
    )

    area_rain = (
        rainfall.groupby("location_id", as_index=False)
        .agg(
            total_rainfall_mm=("rainfall_mm", "sum"),
            mean_event_rain_mm=("rainfall_mm", "mean"),
            extreme_rain_days=("is_extreme", "sum"),
        )
    )

    cond_score_map = {"Poor": 1.0, "Fair": 0.5, "Good": 0.1}
    infrastructure["vuln_point"] = infrastructure["condition"].map(cond_score_map)
    area_infra = (
        infrastructure.groupby("location_id", as_index=False)
        .agg(
            infra_assets=("infrastructure_id", "count"),
            poor_assets=("condition", lambda s: (s == "Poor").sum()),
            avg_capacity=("capacity", "mean"),
            infra_vuln_raw=("vuln_point", "mean"),
        )
    )

    area_df = (
        locations.merge(pop_latest[["location_id", "population", "population_density"]], on="location_id")
        .merge(area_inc, on="location_id", how="left")
        .merge(area_rain, on="location_id", how="left")
        .merge(area_infra, on="location_id", how="left")
        .fillna(0)
    )

    # Unique KPIs
    area_df["FFI"] = (area_df["total_incidents"] / study_years).round(2)
    area_df["FID"] = (area_df["total_incidents"] / area_df["area_sq_km"]).round(2)

    # Normalized components [0, 1]
    area_df["F_norm"] = min_max_norm(area_df["FFI"])
    area_df["R_norm"] = min_max_norm(area_df["extreme_rain_days"] * 0.6 + area_df["total_rainfall_mm"] * 0.4 / 100.0)
    area_df["T_norm"] = min_max_norm(area_df["elevation"].max() - area_df["elevation"])
    area_df["P_norm"] = min_max_norm(area_df["population_density"])
    area_df["I_norm"] = min_max_norm(area_df["infra_vuln_raw"])

    # Baseline composite relative risk score (0 - 100)
    area_df["RiskScore"] = (
        (
            0.30 * area_df["F_norm"]
            + 0.25 * area_df["R_norm"]
            + 0.20 * area_df["T_norm"]
            + 0.15 * area_df["P_norm"]
            + 0.10 * area_df["I_norm"]
        )
        * 100.0
    ).round(1)

    area_df["Priority"] = area_df["RiskScore"].apply(assign_priority)

    # Sensitivity analysis across alternative weighting schemes
    area_df["RiskScore_Equal"] = (
        0.20 * (area_df["F_norm"] + area_df["R_norm"] + area_df["T_norm"] + area_df["P_norm"] + area_df["I_norm"]) * 100.0
    ).round(1)
    area_df["RiskScore_RainHeavy"] = (
        (
            0.25 * area_df["F_norm"]
            + 0.35 * area_df["R_norm"]
            + 0.15 * area_df["T_norm"]
            + 0.15 * area_df["P_norm"]
            + 0.10 * area_df["I_norm"]
        )
        * 100.0
    ).round(1)

    spearman_equal = float(area_df["RiskScore"].corr(area_df["RiskScore_Equal"], method="spearman"))
    spearman_rain = float(area_df["RiskScore"].corr(area_df["RiskScore_RainHeavy"], method="spearman"))

    area_df = area_df.sort_values("RiskScore", ascending=False).reset_index(drop=True)
    area_df["Rank"] = area_df.index + 1

    # Population Exposure (PE): residents in Critical & High risk areas (plus Severe/High hotspots)
    flood_prone_df = area_df[area_df["Priority"].isin(["Critical", "High"])]
    population_exposed = int(flood_prone_df["population"].sum())
    total_population = int(area_df["population"].sum())

    area_df.to_csv(OUT_DIR / "area_risk_ranking.csv", index=False)

    # ------------------------------------------------------------------
    # D. Relationship Analysis (Correlations)
    # ------------------------------------------------------------------
    correlations = {
        "extreme_rain_vs_incidents": round(float(area_df["extreme_rain_days"].corr(area_df["total_incidents"])), 3),
        "elevation_vs_incidents": round(float(area_df["elevation"].corr(area_df["total_incidents"])), 3),
        "pop_density_vs_affected_roads": round(float(area_df["population_density"].corr(area_df["total_affected_roads"])), 3),
        "poor_infra_vs_incidents": round(float(area_df["poor_assets"].corr(area_df["total_incidents"])), 3),
        "sensitivity_spearman_equal_weights": round(spearman_equal, 3),
        "sensitivity_spearman_rain_heavy": round(spearman_rain, 3),
    }

    # Concentration insight: top 4 areas share of total incidents
    top4_share_pct = round(float(area_df.head(4)["total_incidents"].sum() / area_df["total_incidents"].sum() * 100.0), 1)
    monsoon_share_pct = round(
        float(incidents[incidents["month_num"].isin([6, 7, 8, 9, 10])].shape[0] / incidents.shape[0] * 100.0), 1
    )

    summary_payload = {
        "scope": "Hyderabad, Telangana (12 Localities, 2021-2025)",
        "study_years": int(study_years),
        "kpis": {
            "total_flood_incidents": int(len(incidents)),
            "affected_areas": int((area_df["total_incidents"] > 0).sum()),
            "total_locations": int(len(area_df)),
            "avg_annual_city_rain_mm": round(float(rainfall.groupby("year")["rainfall_mm"].sum().mean() / len(area_df)), 1),
            "total_extreme_rain_events": int(rainfall["is_extreme"].sum()),
            "high_and_critical_areas": int(len(flood_prone_df)),
            "population_exposed": population_exposed,
            "total_population": total_population,
            "population_exposed_pct": round(population_exposed / total_population * 100.0, 1),
            "total_affected_roads": int(incidents["affected_roads"].sum()),
            "avg_incident_rainfall_mm": round(float(inc_rain["rainfall_mm"].mean()), 1),
        },
        "severity_distribution": severity_dist,
        "priority_distribution": area_df["Priority"].value_counts().to_dict(),
        "correlations": correlations,
        "key_findings": {
            "top4_areas_incident_share_pct": top4_share_pct,
            "monsoon_jun_oct_incident_share_pct": monsoon_share_pct,
            "highest_risk_area": str(area_df.iloc[0]["location_name"]),
            "highest_risk_score": float(area_df.iloc[0]["RiskScore"]),
        },
        "monthly_summary": monthly_summary.to_dict(orient="records"),
        "seasonal_rainfall": seasonal_rain.round(1).to_dict(orient="records"),
        "annual_trend": annual_rain.to_dict(orient="records"),
        "areas": area_df[
            [
                "Rank", "location_id", "location_name", "latitude", "longitude",
                "elevation", "area_sq_km", "population", "population_density",
                "total_incidents", "high_severe_incidents", "total_affected_roads",
                "extreme_rain_days", "poor_assets", "FFI", "FID", "RiskScore", "Priority",
            ]
        ].to_dict(orient="records"),
    }

    with open(OUT_DIR / "summary_metrics.json", "w", encoding="utf-8") as f:
        json.dump(summary_payload, f, indent=2)

    with open(OUT_DIR / "dashboard_data.js", "w", encoding="utf-8") as f:
        f.write("window.FLOOD_DASHBOARD_DATA = ")
        json.dump(summary_payload, f, indent=2)
        f.write(";\n")

    print("Analysis complete:")
    print(f"  Total incidents: {summary_payload['kpis']['total_flood_incidents']}")
    print(f"  High/Critical areas: {summary_payload['kpis']['high_and_critical_areas']}")
    print(f"  Population exposed (PE): {population_exposed:,} ({summary_payload['kpis']['population_exposed_pct']}%)")
    print(f"  Top-4 areas share of incidents: {top4_share_pct}%")
    print(f"  Correlations: {correlations}")


if __name__ == "__main__":
    main()
