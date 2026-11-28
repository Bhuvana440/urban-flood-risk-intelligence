# Power BI 5-Page Dashboard Architecture

## Page 1: Executive Overview
- **KPI Cards**: Total Flood Incidents, Number of Affected Areas, Total / Avg Rainfall, High-Risk Areas, Population Exposed (`PE`)
- **Visuals**: Monthly Flood Trend (Line/Bar), Flood Severity Distribution (Donut), Risk Category Distribution (Stacked Bar)

## Page 2: Geographic Risk Map
- **Visuals**: Interactive Bubble/Filled Map using `latitude` & `longitude`, Bubble Size = `Total Incidents`, Color = `RiskScore` / `Priority`, Rainfall Intensity tooltip, High-Risk Hotspot table

## Page 3: Rainfall Analysis
- **Visuals**: Rainfall by Month, Rainfall Intensity Distribution, Scatter Plot (Extreme Rainfall vs Flood Incidents), Annual Extreme Rainfall Events trend

## Page 4: Infrastructure & Population Impact
- **Visuals**: Flood-Prone Population by Area, Total Affected Roads (`affected_roads`), Drainage Asset Condition breakdown (`Poor`/`Fair`/`Good`), Elevation vs Incidents scatter

## Page 5: Priority Intervention
- **Visuals**: Ranked Priority Intervention Matrix (`Rank`, `Area`, `FFI`, `FID`, `Population`, `RiskScore`, `Priority` tier: Critical / High / Medium / Low) with conditional formatting
