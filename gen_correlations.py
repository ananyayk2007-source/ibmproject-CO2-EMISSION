# -*- coding: utf-8 -*-
"""
Generate correlation analysis charts and data.
Saves correlation_results.json
"""
import os, sys, json, base64, warnings
import pandas as pd
import numpy as np
import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
import matplotlib.ticker as mticker
from matplotlib.colors import TwoSlopeNorm
import seaborn as sns
from scipy import stats as sp_stats

sys.stdout.reconfigure(encoding="utf-8")
warnings.filterwarnings("ignore")

BASE = os.path.dirname(os.path.abspath(__file__))
OUT  = os.path.join(BASE, "charts", "corr")
os.makedirs(OUT, exist_ok=True)

# ── Load & clean ───────────────────────────────────────────────────────────────
df_raw = pd.read_csv(os.path.join(BASE, "owid_co2_data.csv"))
df = df_raw[df_raw["iso_code"].notna() & ~df_raw["iso_code"].str.startswith("OWID")].copy()
df2022 = df[df["year"] == 2022].copy()

NUM_COLS = [
    "co2", "co2_per_capita", "co2_per_gdp",
    "population", "gdp",
    "coal_co2", "oil_co2", "gas_co2", "cement_co2",
    "primary_energy_consumption", "energy_per_capita",
    "methane", "nitrous_oxide", "total_ghg",
    "share_global_co2",
]
NUM_COLS = [c for c in NUM_COLS if c in df2022.columns]

SHORT_LABELS = {
    "co2":                        "CO\u2082",
    "co2_per_capita":             "CO\u2082/cap",
    "co2_per_gdp":                "CO\u2082/GDP",
    "population":                 "Population",
    "gdp":                        "GDP",
    "coal_co2":                   "Coal",
    "oil_co2":                    "Oil",
    "gas_co2":                    "Gas",
    "cement_co2":                 "Cement",
    "primary_energy_consumption": "Energy",
    "energy_per_capita":          "Energy/cap",
    "methane":                    "Methane",
    "nitrous_oxide":              "N\u2082O",
    "total_ghg":                  "Total GHG",
    "share_global_co2":           "Global %",
}

data = df2022[NUM_COLS].dropna(how="all")
plt.rcParams.update({"font.family": "sans-serif", "figure.dpi": 120})

def b64(path):
    with open(path, "rb") as f:
        return base64.b64encode(f.read()).decode()

charts = {}
results = {}

# ── 1. Pearson Correlation Heatmap ────────────────────────────────────────────
corr_p = data[NUM_COLS].corr(method="pearson")
labels = [SHORT_LABELS.get(c, c) for c in NUM_COLS]

fig, ax = plt.subplots(figsize=(13, 11))
norm = TwoSlopeNorm(vmin=-1, vcenter=0, vmax=1)
im = ax.imshow(corr_p.values, cmap="RdBu_r", norm=norm, aspect="auto")
ax.set_xticks(range(len(NUM_COLS))); ax.set_xticklabels(labels, rotation=40, ha="right", fontsize=9)
ax.set_yticks(range(len(NUM_COLS))); ax.set_yticklabels(labels, fontsize=9)
# annotate cells
for i in range(len(NUM_COLS)):
    for j in range(len(NUM_COLS)):
        val = corr_p.iloc[i, j]
        color = "white" if abs(val) > 0.6 else "#333"
        ax.text(j, i, f"{val:.2f}", ha="center", va="center", fontsize=7.5,
                color=color, fontweight="bold" if abs(val) > 0.7 else "normal")
cbar = plt.colorbar(im, ax=ax, shrink=0.8, pad=0.02)
cbar.set_label("Pearson r", fontsize=10)
ax.set_title("Pearson Correlation Matrix (2022)", fontsize=14, fontweight="bold", pad=14)
# grid lines
for i in range(len(NUM_COLS)+1):
    ax.axhline(i - 0.5, color="white", linewidth=0.5)
    ax.axvline(i - 0.5, color="white", linewidth=0.5)
plt.tight_layout()
p = os.path.join(OUT, "corr_heatmap.png")
fig.savefig(p, bbox_inches="tight"); plt.close()
charts["heatmap"] = b64(p)
print("Chart 1: heatmap done")

# ── 2. Spearman Correlation Heatmap ──────────────────────────────────────────
corr_s = data[NUM_COLS].corr(method="spearman")
fig, ax = plt.subplots(figsize=(13, 11))
im = ax.imshow(corr_s.values, cmap="RdBu_r", norm=norm, aspect="auto")
ax.set_xticks(range(len(NUM_COLS))); ax.set_xticklabels(labels, rotation=40, ha="right", fontsize=9)
ax.set_yticks(range(len(NUM_COLS))); ax.set_yticklabels(labels, fontsize=9)
for i in range(len(NUM_COLS)):
    for j in range(len(NUM_COLS)):
        val = corr_s.iloc[i, j]
        color = "white" if abs(val) > 0.6 else "#333"
        ax.text(j, i, f"{val:.2f}", ha="center", va="center", fontsize=7.5,
                color=color, fontweight="bold" if abs(val) > 0.7 else "normal")
plt.colorbar(im, ax=ax, shrink=0.8, pad=0.02).set_label("Spearman \u03c1", fontsize=10)
ax.set_title("Spearman Rank Correlation Matrix (2022)", fontsize=14, fontweight="bold", pad=14)
for i in range(len(NUM_COLS)+1):
    ax.axhline(i - 0.5, color="white", linewidth=0.5)
    ax.axvline(i - 0.5, color="white", linewidth=0.5)
plt.tight_layout()
p = os.path.join(OUT, "corr_spearman.png")
fig.savefig(p, bbox_inches="tight"); plt.close()
charts["spearman"] = b64(p)
print("Chart 2: spearman heatmap done")

# ── 3. Top pairwise scatter plots (top 6 strongest Pearson pairs) ─────────────
# build list of unique pairs sorted by |r|
pairs = []
for i in range(len(NUM_COLS)):
    for j in range(i+1, len(NUM_COLS)):
        r   = corr_p.iloc[i, j]
        rho = corr_s.iloc[i, j]
        pairs.append((abs(r), r, rho, NUM_COLS[i], NUM_COLS[j]))
pairs.sort(reverse=True)
top_pairs = pairs[:9]  # top 9 for 3x3 grid

fig, axes = plt.subplots(3, 3, figsize=(14, 12))
PALETTE = "#2e75b6"
for idx, (abs_r, r, rho, cx, cy) in enumerate(top_pairs):
    ax = axes[idx // 3][idx % 3]
    sub = data[[cx, cy]].dropna()
    ax.scatter(sub[cx], sub[cy], s=18, alpha=0.6, color=PALETTE, edgecolors="none")
    # regression line
    if len(sub) > 5:
        m, b, _, _, _ = sp_stats.linregress(sub[cx], sub[cy])
        x_line = np.linspace(sub[cx].min(), sub[cx].max(), 100)
        ax.plot(x_line, m * x_line + b, color="#c00000", linewidth=1.5, alpha=0.8)
    lx = SHORT_LABELS.get(cx, cx)
    ly = SHORT_LABELS.get(cy, cy)
    ax.set_xlabel(lx, fontsize=9)
    ax.set_ylabel(ly, fontsize=9)
    ax.set_title(f"{lx} vs {ly}", fontsize=9.5, fontweight="bold")
    ax.tick_params(labelsize=7.5)
    ax.xaxis.set_major_formatter(mticker.FuncFormatter(
        lambda x, _: f"{x/1e6:.0f}M" if abs(x) >= 1e6 else (f"{x/1e3:.0f}K" if abs(x) >= 1000 else f"{x:.1f}")))
    ax.yaxis.set_major_formatter(mticker.FuncFormatter(
        lambda x, _: f"{x/1e6:.0f}M" if abs(x) >= 1e6 else (f"{x/1e3:.0f}K" if abs(x) >= 1000 else f"{x:.1f}")))
    # r annotation
    ax.annotate(f"r={r:.3f}", xy=(0.05, 0.92), xycoords="axes fraction",
                fontsize=8.5, color="#c00000", fontweight="bold")
    ax.spines["top"].set_visible(False)
    ax.spines["right"].set_visible(False)
plt.suptitle("Top 9 Strongest Pairwise Correlations (2022)", fontsize=13, fontweight="bold", y=1.01)
plt.tight_layout()
p = os.path.join(OUT, "corr_scatters.png")
fig.savefig(p, bbox_inches="tight"); plt.close()
charts["scatters"] = b64(p)
print("Chart 3: scatter grid done")

# ── 4. CO2 vs key drivers (4 focused scatter plots) ─────────────────────────
focus_pairs = [
    ("gdp",                        "co2",           "GDP vs CO\u2082"),
    ("energy_per_capita",          "co2_per_capita","Energy/cap vs CO\u2082/cap"),
    ("co2_per_capita",             "gdp",           "CO\u2082/cap vs GDP"),
    ("primary_energy_consumption", "co2",           "Energy vs CO\u2082"),
]
focus_pairs = [(cx, cy, t) for cx, cy, t in focus_pairs if cx in data.columns and cy in data.columns]

fig, axes = plt.subplots(2, 2, figsize=(13, 10))
COLORS = ["#2e75b6", "#70ad47", "#ed7d31", "#7030a0"]
for idx, (cx, cy, title) in enumerate(focus_pairs):
    ax = axes[idx // 2][idx % 2]
    sub = data[[cx, cy]].dropna()
    r, pval = sp_stats.pearsonr(sub[cx], sub[cy])
    rho, _ = sp_stats.spearmanr(sub[cx], sub[cy])
    ax.scatter(sub[cx], sub[cy], s=22, alpha=0.65, color=COLORS[idx], edgecolors="none")
    if len(sub) > 5:
        m, b, _, _, _ = sp_stats.linregress(sub[cx], sub[cy])
        x_line = np.linspace(sub[cx].min(), sub[cx].max(), 100)
        ax.plot(x_line, m * x_line + b, color="#c00000", linewidth=2, alpha=0.9)
    ax.set_xlabel(SHORT_LABELS.get(cx, cx), fontsize=10)
    ax.set_ylabel(SHORT_LABELS.get(cy, cy), fontsize=10)
    ax.set_title(title, fontsize=11, fontweight="bold")
    ax.tick_params(labelsize=8)
    for spine in ["top", "right"]:
        ax.spines[spine].set_visible(False)
    ax.xaxis.set_major_formatter(mticker.FuncFormatter(
        lambda x, _: f"{x/1e9:.1f}B" if abs(x) >= 1e9 else (f"{x/1e6:.0f}M" if abs(x) >= 1e6 else f"{x:,.0f}")))
    ax.yaxis.set_major_formatter(mticker.FuncFormatter(
        lambda x, _: f"{x/1e3:.0f}K" if abs(x) >= 1e3 else f"{x:.1f}"))
    sig = "***" if pval < 0.001 else ("**" if pval < 0.01 else ("*" if pval < 0.05 else "ns"))
    ax.annotate(f"r={r:.3f}{sig}  \u03c1={rho:.3f}", xy=(0.05, 0.93), xycoords="axes fraction",
                fontsize=9, color="#c00000", fontweight="bold")
plt.suptitle("CO\u2082 Emissions vs Key Economic & Energy Drivers (2022)", fontsize=13, fontweight="bold")
plt.tight_layout()
p = os.path.join(OUT, "corr_drivers.png")
fig.savefig(p, bbox_inches="tight"); plt.close()
charts["drivers"] = b64(p)
print("Chart 4: driver scatters done")

# ── 5. Build top-pairs table data ──────────────────────────────────────────────
def strength_label(r):
    a = abs(r)
    if   a >= 0.9: return ("Very Strong", "#1e7e34")
    elif a >= 0.7: return ("Strong",      "#2e75b6")
    elif a >= 0.5: return ("Moderate",    "#c65a00")
    elif a >= 0.3: return ("Weak",        "#7030a0")
    else:          return ("Very Weak",   "#888888")

def _interpret(cx, cy, r):
    pair = frozenset([cx, cy])
    known = {
        frozenset(["co2","total_ghg"]):                  "CO\u2082 drives total GHG almost 1:1 \u2014 fossil fuels dominate",
        frozenset(["co2","primary_energy_consumption"]):  "More energy use \u2192 more CO\u2082 in near-perfect lockstep",
        frozenset(["co2","coal_co2"]):                    "Coal is the single largest CO\u2082 source",
        frozenset(["co2","oil_co2"]):                     "Oil is the second-largest CO\u2082 source",
        frozenset(["co2","methane"]):                     "Countries with high fossil output also emit more methane",
        frozenset(["gdp","co2"]):                         "Richer economies burn more energy \u2192 higher absolute CO\u2082",
        frozenset(["gdp","primary_energy_consumption"]):  "Economic size correlates tightly with energy demand",
        frozenset(["gdp","total_ghg"]):                   "Larger economies emit more GHG across all gases",
        frozenset(["energy_per_capita","co2_per_capita"]): "High per-person energy use \u2192 high per-person CO\u2082",
        frozenset(["co2_per_capita","gdp"]):              "Wealthier countries tend to emit more per person",
    }
    return known.get(pair, f"{'Positive' if r>0 else 'Negative'} relationship (r={r:.2f})")

top_pairs_data = []
for abs_r, r, rho, cx, cy in pairs[:20]:
    sl, sc = strength_label(r)
    top_pairs_data.append({
        "col_a": SHORT_LABELS.get(cx, cx),
        "col_b": SHORT_LABELS.get(cy, cy),
        "pearson_r":    round(r, 4),
        "spearman_rho": round(rho, 4),
        "strength":     sl,
        "strength_color": sc,
        "direction":    "Positive" if r > 0 else "Negative",
        "interpretation": _interpret(cx, cy, r),
    })

# ── 6. Full correlation matrix as JSON ────────────────────────────────────────
corr_matrix_json = {}
for col in NUM_COLS:
    corr_matrix_json[col] = {}
    for col2 in NUM_COLS:
        corr_matrix_json[col][col2] = round(float(corr_p.loc[col, col2]), 4)

# ── Save ───────────────────────────────────────────────────────────────────────
out_path = os.path.join(BASE, "correlation_results.json")
with open(out_path, "w", encoding="utf-8") as fh:
    json.dump({
        "charts": charts,
        "top_pairs": top_pairs_data,
        "corr_matrix": corr_matrix_json,
        "columns": NUM_COLS,
        "short_labels": SHORT_LABELS,
    }, fh)

print(f"\nSaved to {out_path}")
print(f"Top pair: {top_pairs_data[0]['col_a']} vs {top_pairs_data[0]['col_b']} r={top_pairs_data[0]['pearson_r']}")
