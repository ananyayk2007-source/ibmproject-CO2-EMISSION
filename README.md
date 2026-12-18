# 🌍 Global CO₂ Emissions & Climate Analysis

A data analysis project that explores global CO₂ and greenhouse gas emissions using the **Our World in Data (OWID) CO₂ dataset**. The pipeline downloads, cleans, analyses, and visualises over 270 years of emissions data across 200+ countries, then compiles everything into a self-contained interactive HTML report.

---

## 📊 Output

The final output is [`CO2 report (1).html`](CO2%20report%20(1).html) — a fully self-contained, three-panel interactive HTML report with:

- **About Data** — dataset overview, sample rows, and column guide
- **Data Cleaning** — full audit of issues found and actions taken
- **Distribution** — histogram + box plot for every numeric column
- **Correlation** — Pearson & Spearman heatmaps, scatter grids, and pairwise strength table
- **Global Trend** — CO₂ from 1900 to 2022
- **Statistics** — descriptive stats for 2022
- **Top Emitters** — top 10 countries by absolute CO₂ (2022)
- **Per Capita** — top 10 countries by CO₂ per person (2022)
- **Fuel Sources** — breakdown by coal, oil, gas, and cement
- **Country Trends** — 1990–2022 trend lines for the top 5 emitters
- **CO₂ vs GDP** — bubble scatter of emissions intensity vs economic size
- **Data Quality** — missing value summary

---

## 🗂️ Project Structure

```
ibmproject/
│
├── owid_co2_data.csv          # Raw dataset (auto-downloaded if missing)
├── data.csv                   # Working copy / intermediate data
│
├── check_quality.py           # Step 0 — quick data quality audit (stdout)
├── clean_data.py              # Step 1 — data cleaning; writes cleaning_results.json
├── analyze.py                 # Step 2 — core analysis & 6 charts; writes analysis_results.json
├── gen_distributions.py       # Step 3 — distribution charts; writes distribution_results.json
├── gen_correlations.py        # Step 4 — correlation charts; writes correlation_results.json
├── build_report.py            # Step 5 — assembles everything into the HTML report
│
├── analysis_results.json      # Output of analyze.py
├── cleaning_results.json      # Output of clean_data.py
├── distribution_results.json  # Output of gen_distributions.py
├── correlation_results.json   # Output of gen_correlations.py
│
├── charts/                    # Saved PNG chart files
│   ├── chart1_global_trend.png
│   ├── chart2_top10_emitters.png
│   ├── chart3_top10_percapita.png
│   ├── chart4_fuel_breakdown.png
│   ├── chart5_top5_trends.png
│   ├── chart6_co2_vs_gdp.png
│   ├── dist/                  # Distribution charts (one per column)
│   └── corr/                  # Correlation charts (heatmaps, scatter grid, driver plots)
│
└── CO2 report (1).html        # ✅ Final self-contained HTML report
```

---

## 🚀 Getting Started

### Prerequisites

- Python 3.8+
- pip

### Install dependencies

```bash
pip install pandas numpy matplotlib seaborn scipy requests
```

### Run the full pipeline

Execute the scripts in order:

```bash
# Step 0 (optional) — quick quality audit printed to console
python check_quality.py

# Step 1 — data cleaning audit
python clean_data.py

# Step 2 — core statistical analysis and primary charts
python analyze.py

# Step 3 — distribution charts (histogram + box plot per column)
python gen_distributions.py

# Step 4 — correlation analysis (heatmaps, scatter grids)
python gen_correlations.py

# Step 5 — build the final HTML report
python build_report.py
```

> **Note:** `analyze.py` will automatically download `owid_co2_data.csv` from the OWID GitHub repository if the file is not already present.

---

## 📦 Data Source

| Field | Details |
|-------|---------|
| **Source** | [Our World in Data — CO₂ and Greenhouse Gas Emissions](https://github.com/owid/co2-data) |
| **License** | [CC BY 4.0](https://creativecommons.org/licenses/by/4.0/) |
| **Coverage** | 223 countries & territories, 1750–2025 |
| **Rows** | ~50,000+ |
| **Columns** | 79 |
| **Primary sources** | Global Carbon Budget 2026, Maddison Project Database, Energy Institute Statistical Review |

### Key columns used

| Column | Description |
|--------|-------------|
| `co2` | Annual CO₂ emissions (million tonnes) |
| `co2_per_capita` | CO₂ per person (tonnes/person) |
| `co2_per_gdp` | CO₂ per dollar of GDP |
| `coal_co2` / `oil_co2` / `gas_co2` | Emissions by fuel source |
| `total_ghg` | Total greenhouse gas emissions (Mt CO₂-eq) |
| `primary_energy_consumption` | Total primary energy use (TWh) |
| `gdp` | GDP in 2011 international dollars (PPP) |
| `population` | Country population |

---

## 🔍 Analysis Highlights

- **China + US** together account for ~45% of global CO₂ emissions (2022).
- **Top 10 emitters** collectively produce over 70% of global output.
- **Gulf states** (Kuwait, UAE, Qatar, Bahrain) dominate per-capita rankings driven by petrochemical industry and subsidised fuel.
- Global emissions show a **steep post-1950 rise**, with minor dips during the 2008–09 financial crisis and COVID-19 (2020).
- **Coal** remains the single largest fuel-source contributor to CO₂ globally.
- **Energy consumption** is the strongest structural driver of CO₂ (Pearson r ≈ 0.99).

---

## 🧹 Data Cleaning Summary

| Issue | Type | Severity | Status |
|-------|------|----------|--------|
| Aggregate / continental rows mixed with country data | Structural | High | ✅ Fixed |
| Duplicate (country, year) records | Duplication | Low | ✅ Clean |
| Rows with year > 2024 (preliminary estimates) | Temporal | Info | 📝 Noted |
| Zero CO₂ values (uninhabited territories) | Value | Info | 📝 Noted |
| Negative `total_ghg` values (forest sinks) | Value | Medium | 📝 Noted |
| Extreme per-capita outliers > 100 t/person | Outlier | Medium | 📝 Noted |
| Minor rounding in `co2_per_capita` | Rounding | Low | 📝 Noted |
| Missing values in key columns | Missing Data | High | ✅ Accepted |

---

## 🛠️ Tech Stack

- **Python** — data processing and chart generation
- **pandas** — data loading, cleaning, and aggregation
- **NumPy** — numerical operations
- **Matplotlib / Seaborn** — chart generation
- **SciPy** — statistical tests (Pearson, Spearman, skew, kurtosis)
- **HTML / CSS / JavaScript** — interactive report layout (no external dependencies)

---

## 📄 License

This project is for educational and analytical purposes. The underlying dataset is published by Our World in Data under the [CC BY 4.0](https://creativecommons.org/licenses/by/4.0/) license. Please attribute accordingly when using or reproducing the data.
