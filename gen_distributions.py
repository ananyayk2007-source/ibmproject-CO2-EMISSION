# -*- coding: utf-8 -*-
"""
Generate histogram + boxplot for each numeric column (2022 data).
Saves base64-encoded PNGs into distribution_results.json
"""
import os, sys, json, base64, warnings
import pandas as pd
import numpy as np
import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
import matplotlib.ticker as mticker
from scipy import stats as sp_stats

sys.stdout.reconfigure(encoding="utf-8")
warnings.filterwarnings("ignore")

BASE = os.path.dirname(os.path.abspath(__file__))
OUT  = os.path.join(BASE, "charts", "dist")
os.makedirs(OUT, exist_ok=True)

# ── Load & clean ───────────────────────────────────────────────────────────────
df_raw = pd.read_csv(os.path.join(BASE, "owid_co2_data.csv"))
df = df_raw[df_raw["iso_code"].notna() & ~df_raw["iso_code"].str.startswith("OWID")].copy()
df2022 = df[df["year"] == 2022].copy()

NUM_COLS = [
    ("co2",                        "CO\u2082 (Mt)",             "Annual CO\u2082 emissions (million tonnes)"),
    ("co2_per_capita",             "CO\u2082 per Capita (t)",   "CO\u2082 per person (tonnes)"),
    ("co2_per_gdp",                "CO\u2082 per GDP (kg/$)",   "CO\u2082 per dollar of GDP"),
    ("population",                 "Population",                 "Total country population"),
    ("gdp",                        "GDP (Int$ 2011)",            "GDP in 2011 international dollars"),
    ("coal_co2",                   "Coal CO\u2082 (Mt)",         "CO\u2082 from coal combustion"),
    ("oil_co2",                    "Oil CO\u2082 (Mt)",          "CO\u2082 from oil combustion"),
    ("gas_co2",                    "Gas CO\u2082 (Mt)",          "CO\u2082 from natural gas"),
    ("cement_co2",                 "Cement CO\u2082 (Mt)",       "CO\u2082 from cement production"),
    ("share_global_co2",           "Global Share (%)",           "Country's % of global CO\u2082"),
    ("primary_energy_consumption", "Energy (TWh)",               "Primary energy consumption"),
    ("energy_per_capita",          "Energy per Capita (kWh)",    "Energy consumption per person"),
    ("methane",                    "Methane (Mt CO\u2082-eq)",   "Annual methane emissions"),
    ("nitrous_oxide",              "N\u2082O (Mt CO\u2082-eq)", "Annual nitrous oxide emissions"),
    ("total_ghg",                  "Total GHG (Mt CO\u2082-eq)","Total greenhouse gas emissions"),
]
NUM_COLS = [(c,l,d) for c,l,d in NUM_COLS if c in df2022.columns]

# ── Colour palette ─────────────────────────────────────────────────────────────
HIST_COLOR = "#2e75b6"
BOX_COLOR  = "#1f4e79"
MEDIAN_COLOR = "#ed7d31"

plt.rcParams.update({
    "font.family": "sans-serif",
    "axes.spines.top": False,
    "axes.spines.right": False,
    "figure.dpi": 110,
    "axes.labelsize": 10,
    "axes.titlesize": 11,
    "xtick.labelsize": 9,
    "ytick.labelsize": 9,
})

def describe_distribution(series):
    """Return a plain-English description of the distribution shape."""
    s = series.dropna()
    if len(s) < 5:
        return "Insufficient data"
    skew = sp_stats.skew(s)
    kurt = sp_stats.kurtosis(s)
    mean, median = s.mean(), s.median()
    pct_zero = (s == 0).sum() / len(s) * 100
    q1, q3 = s.quantile(0.25), s.quantile(0.75)
    iqr = q3 - q1
    n_outliers = ((s < q1 - 1.5*iqr) | (s > q3 + 1.5*iqr)).sum()
    pct_outliers = n_outliers / len(s) * 100

    if abs(skew) < 0.3:
        shape = "Approximately symmetric (normal-like)"
    elif skew > 2:
        shape = "Heavily right-skewed (long right tail)"
    elif skew > 0.5:
        shape = "Moderately right-skewed"
    elif skew < -2:
        shape = "Heavily left-skewed (long left tail)"
    else:
        shape = "Moderately left-skewed"

    if kurt > 3:
        tail = "heavy-tailed (leptokurtic)"
    elif kurt < -1:
        tail = "flat (platykurtic)"
    else:
        tail = "normal tails (mesokurtic)"

    parts = [shape, f"{tail}", f"Mean={mean:,.2f}, Median={median:,.2f}"]
    if abs(mean - median) / (abs(median) + 1e-9) > 0.3:
        parts.append("mean > median" if mean > median else "median > mean (pulled by zeros)")
    if pct_outliers > 5:
        parts.append(f"{n_outliers} outliers ({pct_outliers:.1f}%)")
    if pct_zero > 10:
        parts.append(f"{pct_zero:.1f}% zeros")
    return " \u2022 ".join(parts)

def smart_formatter(x, _):
    if abs(x) >= 1e9:   return f"{x/1e9:.1f}B"
    if abs(x) >= 1e6:   return f"{x/1e6:.1f}M"
    if abs(x) >= 1000:  return f"{x/1000:.0f}K"
    return f"{x:.1f}"

results = {}
charts_b64 = {}

for col, label, desc in NUM_COLS:
    series = df2022[col].dropna()
    if len(series) < 10:
        print(f"  Skipping {col} (too few values: {len(series)})")
        continue

    dist_desc = describe_distribution(series)

    # ── Figure: 1 row, 2 cols (histogram left, boxplot right) ─────────────────
    fig, (ax1, ax2) = plt.subplots(1, 2, figsize=(11, 4),
                                    gridspec_kw={"width_ratios": [2.2, 1]})
    fig.patch.set_facecolor("white")

    # --- Histogram ---
    # use log scale if range > 3 orders of magnitude
    use_log = (series.max() / max(series.min() if series.min() > 0 else 1, 1e-9)) > 500
    if use_log:
        pos = series[series > 0]
        log_vals = np.log10(pos)
        n_bins = min(30, max(10, len(pos)//8))
        ax1.hist(log_vals, bins=n_bins, color=HIST_COLOR, edgecolor="white",
                 linewidth=0.5, alpha=0.88)
        ax1.set_xlabel(f"log\u2081\u2080({label})", fontsize=10)
        # re-draw x ticks as actual values
        ticks = ax1.get_xticks()
        ax1.set_xticklabels([f"10^{t:.0f}" for t in ticks], fontsize=8)
    else:
        n_bins = min(30, max(10, len(series)//6))
        ax1.hist(series, bins=n_bins, color=HIST_COLOR, edgecolor="white",
                 linewidth=0.5, alpha=0.88)
        ax1.set_xlabel(label, fontsize=10)
        ax1.xaxis.set_major_formatter(mticker.FuncFormatter(smart_formatter))

    # mean & median lines
    mean_v   = series.mean()
    median_v = series.median()
    ax1.axvline(np.log10(mean_v) if (use_log and mean_v > 0) else mean_v,
                color="#c00000", linewidth=1.5, linestyle="--", label=f"Mean {smart_formatter(mean_v,None)}")
    ax1.axvline(np.log10(median_v) if (use_log and median_v > 0) else median_v,
                color=MEDIAN_COLOR, linewidth=1.5, linestyle="-", label=f"Median {smart_formatter(median_v,None)}")
    ax1.legend(fontsize=8, frameon=False)
    ax1.set_title(f"Histogram — {label}", fontweight="bold", pad=8)
    ax1.set_ylabel("Frequency")
    ax1.yaxis.set_major_formatter(mticker.FuncFormatter(lambda x,_: f"{int(x)}"))

    # --- Box plot ---
    bp = ax2.boxplot(series, vert=True, patch_artist=True, widths=0.5,
                     medianprops=dict(color=MEDIAN_COLOR, linewidth=2),
                     boxprops=dict(facecolor=HIST_COLOR + "55", linewidth=1.2, edgecolor=BOX_COLOR),
                     whiskerprops=dict(color=BOX_COLOR, linewidth=1.2),
                     capprops=dict(color=BOX_COLOR, linewidth=1.5),
                     flierprops=dict(marker="o", markerfacecolor="#c00000",
                                     markersize=3, alpha=0.5, linewidth=0))
    ax2.set_title(f"Box Plot — {label}", fontweight="bold", pad=8)
    ax2.set_xticks([])
    ax2.yaxis.set_major_formatter(mticker.FuncFormatter(smart_formatter))

    # stat annotations on box plot
    q1_v  = series.quantile(0.25)
    q3_v  = series.quantile(0.75)
    ax2.annotate(f"Q3 {smart_formatter(q3_v,None)}",
                 xy=(1, q3_v), xytext=(1.35, q3_v),
                 fontsize=7.5, color="#444", va="center")
    ax2.annotate(f"Q1 {smart_formatter(q1_v,None)}",
                 xy=(1, q1_v), xytext=(1.35, q1_v),
                 fontsize=7.5, color="#444", va="center")

    plt.tight_layout(pad=1.5)
    path = os.path.join(OUT, f"dist_{col}.png")
    fig.savefig(path, bbox_inches="tight")
    plt.close()

    with open(path, "rb") as fh:
        charts_b64[col] = base64.b64encode(fh.read()).decode()

    # stats for right panel
    results[col] = {
        "label":       label,
        "desc":        desc,
        "dist_desc":   dist_desc,
        "n":           int(len(series)),
        "mean":        round(float(series.mean()), 4),
        "median":      round(float(series.median()), 4),
        "std":         round(float(series.std()), 4),
        "min":         round(float(series.min()), 4),
        "max":         round(float(series.max()), 4),
        "q1":          round(float(series.quantile(0.25)), 4),
        "q3":          round(float(series.quantile(0.75)), 4),
        "skew":        round(float(sp_stats.skew(series)), 3),
        "kurtosis":    round(float(sp_stats.kurtosis(series)), 3),
        "n_outliers":  int(((series < series.quantile(0.25) - 1.5*(series.quantile(0.75)-series.quantile(0.25))) |
                            (series > series.quantile(0.75) + 1.5*(series.quantile(0.75)-series.quantile(0.25)))).sum()),
        "log_scale":   bool(use_log),
    }
    print(f"  {col}: skew={results[col]['skew']:.2f}  n={results[col]['n']}")

out_path = os.path.join(BASE, "distribution_results.json")
with open(out_path, "w", encoding="utf-8") as fh:
    json.dump({"stats": results, "charts": charts_b64}, fh)

print(f"\nSaved {len(results)} distributions to {out_path}")
