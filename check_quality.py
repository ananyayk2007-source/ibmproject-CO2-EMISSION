# -*- coding: utf-8 -*-
import pandas as pd, numpy as np, sys, json
sys.stdout.reconfigure(encoding="utf-8")

df = pd.read_csv("owid_co2_data.csv")
countries = df[df["iso_code"].notna() & ~df["iso_code"].str.startswith("OWID")].copy()

CORE = ["country","iso_code","year","population","gdp","co2","co2_per_capita","co2_per_gdp",
        "coal_co2","oil_co2","gas_co2","cement_co2","share_global_co2","cumulative_co2",
        "primary_energy_consumption","energy_per_capita","methane","nitrous_oxide","total_ghg"]
CORE = [c for c in CORE if c in countries.columns]
df_c = countries[CORE].copy()

print("=== SHAPE ===")
print(f"Raw rows: {len(df)}, Country rows: {len(df_c)}, Cols: {len(CORE)}")

print("\n=== DUPLICATES ===")
dups = df_c.duplicated(subset=["country","year"])
print(f"Duplicate (country, year) pairs: {dups.sum()}")

print("\n=== MISSING VALUES ===")
mv = df_c.isnull().sum()
mv_pct = (mv / len(df_c) * 100).round(1)
for c in CORE:
    if mv[c] > 0:
        print(f"  {c}: {mv[c]} missing ({mv_pct[c]}%)")

print("\n=== NEGATIVE VALUES ===")
num_cols = [c for c in CORE if df_c[c].dtype in [np.float64, np.int64] and c != "year"]
neg_found = False
for c in num_cols:
    neg = (df_c[c] < 0).sum()
    if neg > 0:
        neg_found = True
        print(f"  {c}: {neg} negative values  min={df_c[c].min():.4f}")
        print(df_c[df_c[c] < 0][["country","year",c]].head(5).to_string(index=False))
if not neg_found:
    print("  None found in core numeric columns")

print("\n=== ZERO CO2 (suspicious) ===")
zeros = (df_c["co2"] == 0).sum()
print(f"  co2 == 0: {zeros} rows")
if zeros:
    print(df_c[df_c["co2"] == 0][["country","year","co2"]].head(5).to_string(index=False))

print("\n=== ZERO POPULATION ===")
zeros_pop = (df_c["population"] == 0).sum()
print(f"  population == 0: {zeros_pop} rows")

print("\n=== YEAR RANGE ===")
print(f"  min={df_c['year'].min()}  max={df_c['year'].max()}")
print(f"  Future years >2024: {(df_c['year'] > 2024).sum()}")

print("\n=== OUTLIERS: co2_per_capita > 100 ===")
ext = df_c[df_c["co2_per_capita"] > 100]
if len(ext):
    print(ext[["country","year","co2_per_capita"]].to_string(index=False))
else:
    print("  None found")

print("\n=== ISO CODE LENGTHS ===")
iso_len = df_c["iso_code"].dropna().str.len()
bad_iso = (iso_len != 3).sum()
print(f"  ISO codes with length != 3: {bad_iso}")
if bad_iso:
    print(df_c[df_c["iso_code"].str.len() != 3][["country","iso_code"]].head(5).to_string(index=False))

print("\n=== CONSISTENCY: co2_per_capita vs co2/population ===")
both = df_c.dropna(subset=["co2","population","co2_per_capita"]).copy()
both["computed_per_capita"] = (both["co2"] * 1e6) / both["population"]
diff = (both["computed_per_capita"] - both["co2_per_capita"]).abs()
print(f"  Rows checked: {len(both)}")
print(f"  Max diff: {diff.max():.6f}  Mean diff: {diff.mean():.8f}")
big = (diff > 0.1).sum()
print(f"  Rows with diff > 0.1 t: {big}")

print("\n=== DTYPE SUMMARY ===")
for c in CORE:
    print(f"  {c}: {df_c[c].dtype}")

print("\n=== LAND-USE CO2 NEGATIVES (expected negatives - forest sinks) ===")
if "land_use_change_co2" in df.columns:
    luc = df["land_use_change_co2"].dropna()
    print(f"  land_use_change_co2 negatives: {(luc < 0).sum()} (sinks - expected)")
    print(f"  min={luc.min():.2f}  max={luc.max():.2f}")

print("\nDone.")
