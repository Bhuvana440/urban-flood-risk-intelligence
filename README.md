# Urban Flood Risk Intelligence & Infrastructure Analytics

> **GitHub Repository Description:**  
> `SQL, Python, and 5-page Power BI analytics system evaluating urban flood risk, rainfall hotspots, and infrastructure exposure in Hyderabad.`

An end-to-end urban flood analytics project scoped to **Hyderabad, Telangana** (`12` localities, `2021–2025`), integrating relational SQL database modeling, Python statistical/spatial analysis, composite risk scoring with sensitivity validation, and a 5-page Power BI dashboard architecture.

## Tech Stack
- **Database**: MySQL / PostgreSQL (`5` tables + analytical KPI view)
- **Python**: Pandas, NumPy, Scikit-learn (optional Matplotlib, Seaborn, GeoPandas, Folium)
- **BI & Dashboard**: Power BI (5-page spec + DAX measures) & interactive HTML/SVG dashboard

## Project Structure
- `sql/schema.sql` — 5-table relational schema (`locations`, `rainfall`, `flood_incidents`, `population`, `infrastructure`) and `vw_area_risk_kpis` view.
- `sql/analytical_queries.sql` — SQL queries answering repeat flooding, rainfall bands, seasonality, population exposure, and drainage vulnerability.
- `python/generate_dataset.py` — Reproducible 2021–2025 Hyderabad dataset generator (`5,204` rainfall rows, `724` flood incidents, `60` population rows, `48` infrastructure assets).
- `python/analyze_flood_risk.py` — Computes **FFI**, **PE**, **FID**, `RiskScore = (0.30F + 0.25R + 0.20T + 0.15P + 0.10I) * 100`, sensitivity checks, and exports `outputs/`.
- `powerbi/dax_measures.dax` & `powerbi/dashboard_spec.md` — Power BI DAX measures and 5-page report design.
- `dashboard/index.html` — Interactive 5-page analytics dashboard driven by `outputs/dashboard_data.js`.

## Observed Findings (`outputs/summary_metrics.json`)
- **Hotspot Concentration**: The top 4 localities (**LB Nagar**, **Amberpet**, **Old City (Charminar)**, **Begumpet**) account for **43.4%** of all `724` flood incidents.
- **Seasonality**: **95.6%** of incidents occur during **June–October**, peaking in July (`198`) and August (`173`).
- **Population Exposure (`PE`)**: `1,628,000` residents (**52.1%**) live in the `6` Critical/High-risk localities.
- **Correlations & Sensitivity**: Elevation vs incidents (`r = -0.891`), poor drainage vs incidents (`r = 0.765`), extreme rainfall vs incidents (`r = 0.750`); Spearman rank stability is `0.972` (equal weights) and `0.944` (rain-heavy weights).

## How to Run
```bash
python python/generate_dataset.py
python python/analyze_flood_risk.py
```
Open `dashboard/index.html` in any browser to explore all 5 dashboard pages.

> **Disclaimer:** Uses documented synthetic Hyderabad data modeled for analytical demonstration. The Composite RiskScore is a relative prioritization index, not a calibrated hydrological forecast model.


## Publish the dashboard with GitHub Pages

This project is prepared to publish from the repository root:
1. Keep `index.html` in the top-level repository folder.
2. Keep the `outputs/` folder beside `index.html` (it contains `dashboard_data.js`).
3. In GitHub, open **Settings → Pages**.
4. Under **Build and deployment**, choose **Deploy from a branch**.
5. Select branch **main** and folder **/(root)**, then click **Save**.
6. Open **Actions** and wait for **pages build and deployment** to finish successfully.

The expected project URL is:
`https://YOUR-GITHUB-USERNAME.github.io/REPOSITORY-NAME/`

The original `dashboard/index.html` is retained. The root `index.html` is an additional GitHub Pages entry point with its data-script path adjusted for root publishing.
