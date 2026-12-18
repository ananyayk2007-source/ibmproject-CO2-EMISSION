# -*- coding: utf-8 -*-
"""
CO2 & Climate Data Analysis
Data source: Our World in Data - owid-co2-data.csv
"""

import os, json, warnings, sys
import pandas as pd
import numpy as np
import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
import matplotlib.ticker as mticker
import seaborn as sns
import requests

# force utf-8 output
sys.stdout.reconfigure(encoding="utf-8")
warnings.filterwarnings("ignore")

BASE   = os.path.dirname(os.path.abspath(__file__))
CSV    = os.path.join(BASE, "owid_co2_data.csv")
CHARTS = os.path.join(BASE, "charts")
os.makedirs(CHARTS, exist_ok=True)

# ── 1. Download data ───────────────────────────────────────────────────────────
URL = "https://raw.githubusercontent.com/owid/co2-data/master/owid-co2-data.csv"
if not os.path.exists(CSV):
    print("Downloading OWID CO2 dataset ...")
    r = requests.get(URL, timeout=60)
    r.raise_for_status()
    with open(CSV, "wb") as f:
        f.write(r.content)
    print("  Saved to", CSV)
else:
    print("Dataset already present, skipping download.")

# ── 2. Load & inspect ──────────────────────────────────────────────────────────
df = pd.read_csv(CSV)
print(f"\nShape: {df.shape[0]:,} rows x {df.shape[1]} columns")

# ── 3. Clean ───────────────────────────────────────────────────────────────────
countries_df = df[df["iso_code"].notna() & ~df["iso_code"].str.startswith("OWID")].copy()
print(f"After filtering aggregates: {countries_df.shape[0]:,} rows, {countries_df['country'].nunique()} countries")

CORE = ["country", "iso_code", "year", "population", "gdp",
        "co2", "co2_per_capita", "co2_per_gdp",
        "coal_co2", "oil_co2", "gas_co2", "cement_co2",
        "share_global_co2", "cumulative_co2",
        "primary_energy_consumption", "energy_per_capita",
        "methane", "nitrous_oxide", "total_ghg"]
core = [c for c in CORE if c in countries_df.columns]
df_c = countries_df[core].copy()

mv = df_c.isnull().sum()
mv_pct = (mv / len(df_c) * 100).round(1)
missing_summary = {col: {"missing": int(mv[col]), "pct": float(mv_pct[col])}
                   for col in core if mv[col] > 0}

# ── 4. Summary statistics ──────────────────────────────────────────────────────
LATEST = 2022
latest = df_c[df_c["year"] == LATEST].dropna(subset=["co2"])

desc = latest[["co2", "co2_per_capita", "co2_per_gdp", "population", "gdp"]].describe()
stats_dict = desc.round(3).to_dict()

top10 = latest.nlargest(10, "co2")[["country", "co2", "co2_per_capita", "share_global_co2"]].reset_index(drop=True)
top10_dict = top10.round(2).to_dict(orient="records")

top10_pc = (latest[latest["population"] >= 1_000_000]
            .nlargest(10, "co2_per_capita")[["country", "co2_per_capita", "co2"]].reset_index(drop=True))
top10_pc_dict = top10_pc.round(2).to_dict(orient="records")

world = df[df["country"] == "World"][["year", "co2", "co2_per_capita"]].copy()
world_recent = world[world["year"] >= 1900]

# ── 5. Charts ──────────────────────────────────────────────────────────────────
PALETTE = ["#1f4e79", "#2e75b6", "#70ad47", "#ed7d31", "#a9d18e", "#bdd7ee",
           "#ffc000", "#c00000", "#7030a0", "#00b0f0"]
plt.rcParams.update({"font.family": "sans-serif", "axes.spines.top": False,
                     "axes.spines.right": False, "figure.dpi": 120})
chart_files = {}

# Chart 1 - Global CO2 trend
fig, ax = plt.subplots(figsize=(10, 5))
ax.fill_between(world_recent["year"], world_recent["co2"], alpha=0.25, color=PALETTE[0])
ax.plot(world_recent["year"], world_recent["co2"], color=PALETTE[0], linewidth=2)
ax.set_title("Global Annual CO2 Emissions (1900-2022)", fontsize=14, fontweight="bold")
ax.set_xlabel("Year"); ax.set_ylabel("Million Tonnes CO2")
ax.yaxis.set_major_formatter(mticker.FuncFormatter(lambda x, _: f"{x:,.0f}"))
plt.tight_layout()
p = os.path.join(CHARTS, "chart1_global_trend.png")
fig.savefig(p); plt.close(); chart_files["global_trend"] = p
print("Chart 1 saved")

# Chart 2 - Top 10 emitters (2022)
fig, ax = plt.subplots(figsize=(10, 6))
bars = ax.barh(top10["country"][::-1], top10["co2"][::-1], color=PALETTE[:10])
ax.set_title(f"Top 10 CO2 Emitters - {LATEST}", fontsize=14, fontweight="bold")
ax.set_xlabel("Annual CO2 Emissions (Million Tonnes)")
for bar, val in zip(bars, top10["co2"][::-1]):
    ax.text(bar.get_width() + 50, bar.get_y() + bar.get_height()/2,
            f"{val:,.0f}", va="center", fontsize=9)
plt.tight_layout()
p = os.path.join(CHARTS, "chart2_top10_emitters.png")
fig.savefig(p); plt.close(); chart_files["top10_emitters"] = p
print("Chart 2 saved")

# Chart 3 - Per capita top 10 (2022)
fig, ax = plt.subplots(figsize=(10, 6))
ax.barh(top10_pc["country"][::-1], top10_pc["co2_per_capita"][::-1], color=PALETTE[2])
ax.set_title(f"Top 10 Countries by CO2 Per Capita - {LATEST}\n(population >= 1 million)",
             fontsize=13, fontweight="bold")
ax.set_xlabel("Tonnes CO2 per Person")
plt.tight_layout()
p = os.path.join(CHARTS, "chart3_top10_percapita.png")
fig.savefig(p); plt.close(); chart_files["top10_percapita"] = p
print("Chart 3 saved")

# Chart 4 - Fuel source breakdown (global 2022)
world_2022 = df[(df["country"] == "World") & (df["year"] == LATEST)].iloc[0]
fuel_cols = {"Coal": world_2022.get("coal_co2", np.nan),
             "Oil":  world_2022.get("oil_co2",  np.nan),
             "Gas":  world_2022.get("gas_co2",  np.nan),
             "Cement": world_2022.get("cement_co2", np.nan)}
fuel_data = {k: v for k, v in fuel_cols.items() if not np.isnan(v)}
fig, ax = plt.subplots(figsize=(7, 7))
ax.pie(list(fuel_data.values()), labels=list(fuel_data.keys()),
       autopct="%1.1f%%", colors=PALETTE[:4], startangle=90,
       pctdistance=0.82, textprops={"fontsize": 12})
ax.set_title(f"Global CO2 by Fuel Source - {LATEST}", fontsize=14, fontweight="bold")
plt.tight_layout()
p = os.path.join(CHARTS, "chart4_fuel_breakdown.png")
fig.savefig(p); plt.close(); chart_files["fuel_breakdown"] = p
print("Chart 4 saved")

# Chart 5 - Top 5 country trends (1990-2022)
TOP5 = top10["country"].head(5).tolist()
fig, ax = plt.subplots(figsize=(11, 6))
trend_df = df_c[(df_c["country"].isin(TOP5)) & (df_c["year"].between(1990, LATEST))]
for i, country in enumerate(TOP5):
    sub = trend_df[trend_df["country"] == country].sort_values("year")
    ax.plot(sub["year"], sub["co2"], label=country, color=PALETTE[i], linewidth=2)
ax.set_title("CO2 Emissions Trend - Top 5 Emitters (1990-2022)", fontsize=14, fontweight="bold")
ax.set_xlabel("Year"); ax.set_ylabel("Million Tonnes CO2")
ax.legend(fontsize=10)
ax.yaxis.set_major_formatter(mticker.FuncFormatter(lambda x, _: f"{x:,.0f}"))
plt.tight_layout()
p = os.path.join(CHARTS, "chart5_top5_trends.png")
fig.savefig(p); plt.close(); chart_files["top5_trends"] = p
print("Chart 5 saved")

# Chart 6 - CO2 vs GDP scatter (2022)
scatter_df = latest.dropna(subset=["co2_per_capita","gdp","population"]).nlargest(60, "population")
fig, ax = plt.subplots(figsize=(11, 7))
sc = ax.scatter(scatter_df["gdp"] / 1e9, scatter_df["co2_per_capita"],
                s=scatter_df["population"] / 5e5, alpha=0.6,
                c=scatter_df["co2_per_capita"], cmap="YlOrRd", edgecolors="grey", linewidth=0.4)
for _, row in scatter_df.nlargest(10, "co2_per_capita").iterrows():
    ax.annotate(row["country"], (row["gdp"]/1e9, row["co2_per_capita"]),
                fontsize=7, ha="left", va="bottom")
ax.set_xlabel("GDP (Billions USD, 2011 Int$)")
ax.set_ylabel("CO2 per Capita (tonnes/person)")
ax.set_title(f"CO2 per Capita vs GDP - Top 60 Countries by Population ({LATEST})\nBubble size = population",
             fontsize=13, fontweight="bold")
plt.colorbar(sc, ax=ax, label="CO2 per Capita")
plt.tight_layout()
p = os.path.join(CHARTS, "chart6_co2_vs_gdp.png")
fig.savefig(p); plt.close(); chart_files["co2_vs_gdp"] = p
print("Chart 6 saved")

# ── 6. Encode charts as base64 ─────────────────────────────────────────────────
import base64
charts_b64 = {}
for key, path in chart_files.items():
    with open(path, "rb") as f:
        charts_b64[key] = base64.b64encode(f.read()).decode()

# ── 7. Build results JSON ──────────────────────────────────────────────────────
results = {
    "meta": {
        "source": "Our World in Data - Global CO2 and GHG Emissions Dataset",
        "latest_year": LATEST,
        "total_rows": int(df.shape[0]),
        "total_countries": int(df_c["country"].nunique()),
        "year_range": [int(df_c["year"].min()), int(df_c["year"].max())]
    },
    "missing_summary": missing_summary,
    "stats_2022": {
        col: {k: round(v, 3) for k, v in vals.items()}
        for col, vals in stats_dict.items()
    },
    "top10_emitters": top10_dict,
    "top10_percapita": top10_pc_dict,
    "global_trend": {
        "years": world_recent["year"].tolist(),
        "co2":   world_recent["co2"].round(1).tolist()
    },
    "fuel_breakdown_2022": {k: round(float(v), 2) for k, v in fuel_data.items()},
    "charts": charts_b64
}

out_path = os.path.join(BASE, "analysis_results.json")
with open(out_path, "w", encoding="utf-8") as f:
    json.dump(results, f)
print(f"\nResults saved to {out_path}")
print("Analysis complete.")
