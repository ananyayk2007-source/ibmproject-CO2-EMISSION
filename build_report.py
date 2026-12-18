# -*- coding: utf-8 -*-
"""
Build 3-panel HTML report from analysis_results.json
Left (20%) = navigation | Center (60%) = content | Right (20%) = controls/stats
"""
import os, json, pandas as pd

# ── Load cleaning results ──────────────────────────────────────────────────────
clean_path = os.path.join(os.path.dirname(os.path.abspath(__file__)), "cleaning_results.json")
with open(clean_path, "r", encoding="utf-8") as _f:
    CR = json.load(_f)

# ── Load distribution results ─────────────────────────────────────────────────
dist_path = os.path.join(os.path.dirname(os.path.abspath(__file__)), "distribution_results.json")
with open(dist_path, "r", encoding="utf-8") as _f:
    DR = json.load(_f)

# ── Load correlation results ──────────────────────────────────────────────────
corr_path = os.path.join(os.path.dirname(os.path.abspath(__file__)), "correlation_results.json")
with open(corr_path, "r", encoding="utf-8") as _f:
    CORRR = json.load(_f)

BASE = os.path.dirname(os.path.abspath(__file__))
json_path = os.path.join(BASE, "analysis_results.json")
with open(json_path, "r", encoding="utf-8") as f:
    R = json.load(f)

meta   = R["meta"]
stats  = R["stats_2022"]
top10  = R["top10_emitters"]
top10p = R["top10_percapita"]
fuel   = R["fuel_breakdown_2022"]
charts = R["charts"]

def img(key, alt="chart"):
    return f'<img src="data:image/png;base64,{charts[key]}" alt="{alt}">'

def stat_val(col, key, fmt="{:,.2f}"):
    v = stats.get(col, {}).get(key)
    if v is None: return "–"
    try: return fmt.format(v)
    except: return str(v)

# ── About Data: build sample table rows + column legend ──────────────────────
_df = pd.read_csv(os.path.join(BASE, "owid_co2_data.csv"))
_df = _df[_df["iso_code"].notna() & ~_df["iso_code"].str.startswith("OWID")]
# 19 core display columns (ordered for the preview table)
DISPLAY_COLS = [
    "country","iso_code","year","population","gdp",
    "co2","co2_per_capita","co2_per_gdp",
    "coal_co2","oil_co2","gas_co2","cement_co2",
    "share_global_co2","cumulative_co2",
    "primary_energy_consumption","energy_per_capita",
    "methane","nitrous_oxide","total_ghg"
]
DISPLAY_COLS = [c for c in DISPLAY_COLS if c in _df.columns]
# 20 recent rows from well-known countries for preview
_sample = _df[_df["country"].isin([
    "China","United States","India","Germany","Brazil",
    "Russia","Japan","Australia","South Korea","Indonesia",
    "United Kingdom","France","Canada","Italy","Mexico",
    "South Africa","Saudi Arabia","Iran","Pakistan","Nigeria"
]) & (_df["year"] == 2022)][DISPLAY_COLS].head(20)

# Column metadata: (display_name, type, description)
# type: "id" = identifier/unique (purple), "cat" = categorical (teal), "num" = numerical (blue)
COL_META = {
    "country":                    ("Country",                   "cat", "Country or region name"),
    "iso_code":                   ("ISO Code",                  "id",  "3-letter ISO 3166-1 alpha-3 identifier"),
    "year":                       ("Year",                      "cat", "Year of observation (1750–2025)"),
    "population":                 ("Population",                "num", "Total population (persons)"),
    "gdp":                        ("GDP",                       "num", "GDP in 2011 international dollars (PPP-adjusted)"),
    "co2":                        ("CO\u2082 (Mt)",             "num", "Annual total CO\u2082 emissions excluding land-use change (million tonnes)"),
    "co2_per_capita":             ("CO\u2082/capita",          "num", "CO\u2082 emissions per person (tonnes/person)"),
    "co2_per_gdp":                ("CO\u2082/GDP",             "num", "CO\u2082 per dollar of GDP (kg per 2011 Int$)"),
    "coal_co2":                   ("Coal CO\u2082",            "num", "Annual CO\u2082 from coal combustion (million tonnes)"),
    "oil_co2":                    ("Oil CO\u2082",             "num", "Annual CO\u2082 from oil combustion (million tonnes)"),
    "gas_co2":                    ("Gas CO\u2082",             "num", "Annual CO\u2082 from natural gas combustion (million tonnes)"),
    "cement_co2":                 ("Cement CO\u2082",          "num", "Annual CO\u2082 from cement production (million tonnes)"),
    "share_global_co2":           ("Global Share %",           "num", "Country's share of global annual CO\u2082 (%)"),
    "cumulative_co2":             ("Cumulative CO\u2082",      "num", "Total CO\u2082 emitted since records began (million tonnes)"),
    "primary_energy_consumption": ("Energy (TWh)",             "num", "Total primary energy consumption (terawatt-hours)"),
    "energy_per_capita":          ("Energy/capita",            "num", "Primary energy consumption per person (kWh/person)"),
    "methane":                    ("Methane (Mt)",             "num", "Annual methane emissions incl. land use (million tonnes CO\u2082-eq)"),
    "nitrous_oxide":              ("N\u2082O (Mt)",            "num", "Annual nitrous oxide emissions incl. land use (million tonnes CO\u2082-eq)"),
    "total_ghg":                  ("Total GHG",               "num", "Total greenhouse gas emissions incl. land use (million tonnes CO\u2082-eq)"),
}

def fmt_cell(val, col):
    if pd.isna(val): return '<span style="color:#ccc">—</span>'
    ctype = COL_META.get(col, ("","num",""))[1]
    if ctype in ("id","cat"): return str(val)
    # numerical: smart formatting
    try:
        f = float(val)
        if abs(f) >= 1e9:   return f"{f/1e9:.2f}B"
        if abs(f) >= 1e6:   return f"{f/1e6:.2f}M"
        if abs(f) >= 1000:  return f"{f:,.0f}"
        if abs(f) >= 1:     return f"{f:,.2f}"
        return f"{f:.4f}"
    except: return str(val)

# build header cells
def col_header(col):
    info = COL_META.get(col, (col,"num",""))
    label, ctype, _ = info
    cls = {"id":"col-id","cat":"col-cat","num":"col-num"}[ctype]
    return f'<th class="{cls}">{label}</th>'

# build data rows
_TD_CLS = {"id":"td-id","cat":"td-cat","num":"td-num"}
def data_rows():
    rows = ""
    for _, row in _sample.iterrows():
        cells = ""
        for c in DISPLAY_COLS:
            ctype = COL_META.get(c, ("","num",""))[1]
            td_cls = _TD_CLS[ctype]
            cells += f'<td class="{td_cls}">{fmt_cell(row[c], c)}</td>'
        rows += f"<tr>{cells}</tr>"
    return rows

# column legend rows (one per column)
def legend_rows():
    rows = ""
    for col in DISPLAY_COLS:
        label, ctype, desc = COL_META.get(col, (col,"num",""))
        badge = {"id":"ID / Unique","cat":"Categorical","num":"Numerical"}[ctype]
        badge_cls = {"id":"badge-id","cat":"badge-cat","num":"badge-num"}[ctype]
        rows += (f'<tr><td class="leg-col">{label}</td>'
                 f'<td><span class="{badge_cls}">{badge}</span></td>'
                 f'<td class="leg-desc">{desc}</td></tr>')
    return rows

_data_rows_html   = data_rows()
_col_headers_html = "".join(col_header(c) for c in DISPLAY_COLS)
_legend_rows_html = legend_rows()

fuel_total = sum(fuel.values())

top10_rows = ""
for i, r in enumerate(top10, 1):
    top10_rows += (
        f'<tr><td class="rank">{i}</td>'
        f'<td>{r["country"]}</td>'
        f'<td>{r["co2"]:,.0f}</td>'
        f'<td>{r["co2_per_capita"]}</td>'
        f'<td>{r["share_global_co2"]}%</td></tr>'
    )

pc_rows = ""
for i, r in enumerate(top10p, 1):
    pc_rows += (
        f'<tr><td class="rank">{i}</td>'
        f'<td>{r["country"]}</td>'
        f'<td>{r["co2_per_capita"]}</td>'
        f'<td>{r["co2"]:,.0f}</td></tr>'
    )

fuel_rows = ""
for src, val in sorted(fuel.items(), key=lambda x: -x[1]):
    pct = val / fuel_total * 100
    fuel_rows += f'<tr><td>{src}</td><td>{val:,.1f} Mt</td><td>{pct:.1f}%</td></tr>'

missing_rows = ""
for col, v in list(R["missing_summary"].items())[:15]:
    missing_rows += f'<tr><td>{col}</td><td>{v["missing"]:,}</td><td>{v["pct"]}%</td></tr>'

# ── Build cleaning issue cards ────────────────────────────────────────────────
_SEVERITY_STYLE = {
    "High":   ("background:#fff0f0;border-color:#fca5a5", "#b91c1c", "&#9888;"),
    "Medium": ("background:#fffbeb;border-color:#fcd34d", "#92400e", "&#9432;"),
    "Low":    ("background:#f0fdf4;border-color:#86efac", "#166534", "&#9432;"),
    "Info":   ("background:#f0f7ff;border-color:#93c5fd", "#1e40af", "&#9432;"),
}
_STATUS_BADGE = {
    "Fixed":    ("background:#e6f4ea;color:#1e7e34;border:1px solid #a8d5b5", "&#10003; Fixed"),
    "Noted":    ("background:#fff8e1;color:#a16207;border:1px solid #fcd34d", "&#9432; Noted"),
    "Accepted": ("background:#f3f4f6;color:#374151;border:1px solid #d1d5db", "&#8212; Accepted"),
    "Clean":    ("background:#e0f7fa;color:#006064;border:1px solid #80deea",  "&#9679; Clean"),
}
_TYPE_BADGE = {
    "Structural":  "background:#ede9fe;color:#6d28d9;border:1px solid #c4b5fd",
    "Duplication": "background:#fce7f3;color:#9d174d;border:1px solid #f9a8d4",
    "Temporal":    "background:#e0f2fe;color:#0369a1;border:1px solid #7dd3fc",
    "Value":       "background:#fff7ed;color:#c2410c;border:1px solid #fed7aa",
    "Outlier":     "background:#fef3c7;color:#92400e;border:1px solid #fcd34d",
    "Rounding":    "background:#f1f5f9;color:#334155;border:1px solid #cbd5e1",
    "Missing Data":"background:#faf5ff;color:#7e22ce;border:1px solid #d8b4fe",
}

def _make_issue_cards():
    cards = ""
    issue_keys = [k for k in CR if k.startswith("issue")]
    for key in issue_keys:
        iss = CR[key]
        sev = iss.get("severity","Info")
        card_style, sev_color, sev_icon = _SEVERITY_STYLE.get(sev, _SEVERITY_STYLE["Info"])
        status = iss.get("status","Noted")
        stat_style, stat_label = _STATUS_BADGE.get(status, _STATUS_BADGE["Noted"])
        typ = iss.get("type","")
        type_style = _TYPE_BADGE.get(typ, "background:#f1f5f9;color:#334155;border:1px solid #cbd5e1")
        rows_aff = iss.get("rows_affected", 0)

        # sample rows if present
        sample_html = ""
        if "sample" in iss and iss["sample"]:
            sample_html = '<div style="margin-top:8px;font-size:11px;color:#57606a">Sample rows:</div>'
            sample_html += '<table style="margin-top:4px;font-size:11px;width:auto"><thead><tr>'
            # determine headers from first row
            row0 = iss["sample"][0]
            for i,_ in enumerate(row0):
                hdr = ["Country","Year","Value"][i] if i < 3 else f"Col{i}"
                sample_html += f'<th style="padding:3px 10px;background:#f0f4f8;font-weight:600">{hdr}</th>'
            sample_html += "</tr></thead><tbody>"
            for srow in iss["sample"][:5]:
                sample_html += "<tr>"
                for cell in srow:
                    sample_html += f'<td style="padding:3px 10px;border-bottom:1px solid #f0f1f3">{cell}</td>'
                sample_html += "</tr>"
            sample_html += "</tbody></table>"

        if "sample_countries" in iss:
            sc_list = ", ".join(str(c) for c in iss["sample_countries"][:6])
            sample_html += f'<div style="margin-top:8px;font-size:11px;color:#57606a">Countries: <strong>{sc_list}</strong></div>'

        cards += f"""
      <div class="card" style="{card_style};padding:16px 18px">
        <div style="display:flex;align-items:flex-start;gap:10px;margin-bottom:10px">
          <span style="font-size:16px;color:{sev_color}">{sev_icon}</span>
          <div style="flex:1">
            <div style="display:flex;align-items:center;gap:8px;flex-wrap:wrap;margin-bottom:4px">
              <span style="font-size:13.5px;font-weight:700;color:#1f2328">{iss["title"]}</span>
              <span style="display:inline-block;{type_style};border-radius:3px;padding:1px 7px;font-size:10px;font-weight:600">{typ}</span>
              <span style="display:inline-block;{stat_style};border-radius:3px;padding:1px 7px;font-size:10px;font-weight:600">{stat_label}</span>
            </div>
            <div style="font-size:11px;color:#888">Severity: <strong style="color:{sev_color}">{sev}</strong> &nbsp;|&nbsp; Rows affected: <strong>{rows_aff:,}</strong></div>
          </div>
        </div>
        <table style="width:100%;border-collapse:collapse;font-size:12px">
          <tr style="border-bottom:1px solid rgba(0,0,0,.07)">
            <td style="padding:7px 10px;width:90px;font-weight:700;color:#57606a;vertical-align:top">Before</td>
            <td style="padding:7px 10px;color:#b91c1c;vertical-align:top">{iss["before"]}</td>
          </tr>
          <tr style="border-bottom:1px solid rgba(0,0,0,.07)">
            <td style="padding:7px 10px;font-weight:700;color:#57606a;vertical-align:top">Action</td>
            <td style="padding:7px 10px;color:#1f2328;vertical-align:top">{iss["action"]}</td>
          </tr>
          <tr>
            <td style="padding:7px 10px;font-weight:700;color:#57606a;vertical-align:top">After</td>
            <td style="padding:7px 10px;color:#166534;vertical-align:top">{iss["after"]}</td>
          </tr>
        </table>
        {sample_html}
      </div>"""
    return cards

_cleaning_cards_html = _make_issue_cards()

# ── Build distribution section helpers ────────────────────────────────────────
_dist_stats  = DR["stats"]
_dist_charts = DR["charts"]

def _skew_label(skew):
    if   abs(skew) < 0.3:  return ("Symmetric",        "#1e7e34")
    elif skew > 2:         return ("Heavy right-skew",  "#b91c1c")
    elif skew > 0.5:       return ("Right-skewed",      "#c65a00")
    elif skew < -2:        return ("Heavy left-skew",   "#6b21a8")
    else:                  return ("Left-skewed",        "#1565c0")

def _fmt_num(v):
    if v is None: return "—"
    if abs(v) >= 1e6:  return f"{v/1e6:.2f}M"
    if abs(v) >= 1000: return f"{v:,.1f}"
    return f"{v:.3f}"

# tab buttons
_dist_col_order = list(_dist_stats.keys())
_dist_tab_buttons_html = ""
for i, col in enumerate(_dist_col_order):
    label = _dist_stats[col]["label"]
    active = ' style="background:#1f4e79;color:#fff;border-color:#1f4e79"' if i == 0 else ""
    _dist_tab_buttons_html += (
        f'<button data-col="{col}" onclick="showDist(this.dataset.col,this)" '
        f'style="padding:5px 11px;border:1px solid #d0d7de;border-radius:4px;'
        f'font-size:11px;cursor:pointer;background:#f7f8fa;color:#1f2328;'
        f'transition:background .15s"{active}>{label}</button>'
    )

# summary table rows
_dist_summary_table_html = ""
for col, s in _dist_stats.items():
    skew_txt, skew_col = _skew_label(s["skew"])
    _dist_summary_table_html += (
        f'<tr id="dtr_{col}">'
        f'<td style="font-weight:600">{s["label"]}</td>'
        f'<td>{s["n"]}</td>'
        f'<td>{_fmt_num(s["mean"])}</td>'
        f'<td>{_fmt_num(s["median"])}</td>'
        f'<td>{_fmt_num(s["std"])}</td>'
        f'<td style="font-weight:600;color:{skew_col}">{s["skew"]:.2f}</td>'
        f'<td>{s["kurtosis"]:.2f}</td>'
        f'<td>{s["n_outliers"]}</td>'
        f'<td><span style="font-size:10.5px;font-weight:600;color:{skew_col}">{skew_txt}</span></td>'
        f'</tr>'
    )

# right-panel HTML for first column (default shown)
def _dist_right_panel(col):
    s = _dist_stats[col]
    skew_txt, skew_col = _skew_label(s["skew"])
    log_note = ""
    if s.get("log_scale"):
        log_note = '<div class="stat-block"><div class="label">Scale</div><div class="value">Log\u2081\u2080</div><div class="sub">Plotted on log scale</div></div>'
    parts = [
        f'<div class="stat-block"><div class="label">Column</div>',
        f'<div class="value" style="font-size:13px">{s["label"]}</div>',
        f'<div class="sub">{s["desc"]}</div></div>',
        f'<div class="stat-block"><div class="label">Shape</div>',
        f'<div class="value" style="font-size:13px;color:{skew_col}">{skew_txt}</div>',
        f'<div class="sub">Skew = {s["skew"]:.3f}</div></div>',
        f'<div class="stat-block"><div class="label">Mean</div>',
        f'<div class="value">{_fmt_num(s["mean"])}</div></div>',
        f'<div class="stat-block"><div class="label">Median</div>',
        f'<div class="value">{_fmt_num(s["median"])}</div></div>',
        f'<div class="stat-block"><div class="label">Std Dev</div>',
        f'<div class="value">{_fmt_num(s["std"])}</div></div>',
        f'<div class="stat-block"><div class="label">IQR (Q1\u2013Q3)</div>',
        f'<div class="value">{_fmt_num(s["q1"])} \u2013 {_fmt_num(s["q3"])}</div></div>',
        f'<div class="stat-block"><div class="label">Outliers (IQR rule)</div>',
        f'<div class="value">{s["n_outliers"]}</div>',
        f'<div class="sub">out of {s["n"]} values</div></div>',
        f'<div class="stat-block"><div class="label">Kurtosis</div>',
        f'<div class="value">{s["kurtosis"]:.2f}</div>',
        f'<div class="sub">&gt;0 heavy-tailed</div></div>',
        log_note,
    ]
    return "".join(parts)

_dist_right_first_html = _dist_right_panel(_dist_col_order[0])

# build JS chart data object (all charts as base64 strings + right-panel HTML)
_dist_js_data_entries = ""
for col in _dist_col_order:
    b64 = _dist_charts.get(col, "")
    right_html = _dist_right_panel(col).replace("`","\\`").replace("${","\\${")
    _dist_js_data_entries += (
        f'  "{col}": {{\n'
        f'    img: "data:image/png;base64,{b64}",\n'
        f'    desc: `{_dist_stats[col]["dist_desc"].replace(chr(10)," ")}`,\n'
        f'    right: `{right_html}`\n'
        f'  }},\n'
    )

# ── Build correlation section helpers ─────────────────────────────────────────
_corr_data  = CORRR
_corr_pairs = CORRR["top_pairs"]

def _strength_badge(strength, color):
    return f'<span style="display:inline-block;background:{color}22;color:{color};border:1px solid {color}55;border-radius:3px;padding:1px 7px;font-size:10px;font-weight:600">{strength}</span>'

def _dir_badge(direction):
    if direction == "Positive":
        return '<span style="display:inline-block;background:#e6f4ea;color:#1e7e34;border:1px solid #a8d5b5;border-radius:3px;padding:1px 7px;font-size:10px;font-weight:600">+ Positive</span>'
    return '<span style="display:inline-block;background:#fce7f3;color:#9d174d;border:1px solid #f9a8d4;border-radius:3px;padding:1px 7px;font-size:10px;font-weight:600">\u2212 Negative</span>'

_corr_pairs_table_html = ""
for i, p in enumerate(_corr_pairs, 1):
    r_color = "#1e7e34" if p["pearson_r"] > 0 else "#b91c1c"
    _corr_pairs_table_html += (
        f'<tr>'
        f'<td class="rank">{i}</td>'
        f'<td style="font-weight:600">{p["col_a"]}</td>'
        f'<td style="font-weight:600">{p["col_b"]}</td>'
        f'<td style="font-weight:700;color:{r_color}">{p["pearson_r"]:.4f}</td>'
        f'<td style="color:#57606a">{p["spearman_rho"]:.4f}</td>'
        f'<td>{_strength_badge(p["strength"], p["strength_color"])}</td>'
        f'<td>{_dir_badge(p["direction"])}</td>'
        f'<td style="font-size:11px;color:#57606a">{p["interpretation"]}</td>'
        f'</tr>'
    )

# right panel for correlation section
_top1 = _corr_pairs[0]
_top2 = _corr_pairs[1]
_top3 = _corr_pairs[2]
_corr_right_html = (
    f'<div class="stat-block"><div class="label">Columns analysed</div><div class="value">15</div><div class="sub">Numeric columns, 2022</div></div>'
    f'<div class="stat-block"><div class="label">Pairs tested</div><div class="value">105</div><div class="sub">All unique pairs</div></div>'
    f'<div class="stat-block"><div class="label">Top pair</div><div class="value" style="font-size:12px">{_top1["col_a"]} vs {_top1["col_b"]}</div><div class="sub">r = {_top1["pearson_r"]:.3f}</div></div>'
    f'<div class="stat-block"><div class="label">#2 pair</div><div class="value" style="font-size:12px">{_top2["col_a"]} vs {_top2["col_b"]}</div><div class="sub">r = {_top2["pearson_r"]:.3f}</div></div>'
    f'<div class="stat-block"><div class="label">#3 pair</div><div class="value" style="font-size:12px">{_top3["col_a"]} vs {_top3["col_b"]}</div><div class="sub">r = {_top3["pearson_r"]:.3f}</div></div>'
    f'<div class="stat-block"><div class="label">Key finding</div><div class="value" style="font-size:11.5px;color:#1e7e34">Energy = CO\u2082</div><div class="sub">Strongest structural driver</div></div>'
    f'<div style="padding:12px 14px;border-bottom:1px solid #f0f1f3">'
    f'<div style="font-size:10px;color:#57606a;text-transform:uppercase;letter-spacing:.5px;margin-bottom:6px">Strength Scale</div>'
    f'<div style="font-size:10.5px;line-height:1.9">'
    f'<span style="color:#1e7e34;font-weight:700">\u2265 0.9</span> Very Strong<br>'
    f'<span style="color:#2e75b6;font-weight:700">0.7\u20130.9</span> Strong<br>'
    f'<span style="color:#c65a00;font-weight:700">0.5\u20130.7</span> Moderate<br>'
    f'<span style="color:#7030a0;font-weight:700">0.3\u20130.5</span> Weak<br>'
    f'<span style="color:#888;font-weight:700">&lt; 0.3</span> Very Weak'
    f'</div></div>'
)

html = f"""<!DOCTYPE html>
<html lang="en">
<head>
<meta charset="UTF-8">
<meta name="viewport" content="width=device-width,initial-scale=1">
<title>Global CO2 Emissions &mdash; Analysis Report</title>
<style>
/* ── Reset ── */
*{{box-sizing:border-box;margin:0;padding:0}}
html,body{{height:100%;overflow:hidden}}

/* ── Layout ── */
body{{
  font-family:-apple-system,"Segoe UI",system-ui,sans-serif;
  font-size:13px;line-height:1.55;color:#1f2328;
  background:linear-gradient(135deg,#f0f2f5 0%,#e8eaee 50%,#dde1e7 100%);
  display:flex;flex-direction:column;
}}

/* ── Top bar ── */
.topbar{{
  flex-shrink:0;
  background:#1f4e79;color:#fff;
  padding:10px 20px;
  display:flex;align-items:center;gap:14px;
  box-shadow:0 2px 6px rgba(0,0,0,.25);
  z-index:10;
}}
.topbar h1{{font-size:17px;font-weight:700;letter-spacing:.3px}}
.topbar .meta{{font-size:11px;color:#b8d4f0;margin-left:auto;text-align:right;line-height:1.4}}

/* ── 3-panel wrapper ── */
.panels{{
  flex:1;display:flex;overflow:hidden;
}}

/* ── LEFT PANEL ── */
.left{{
  width:20%;min-width:170px;
  background:#1a3a5c;
  color:#c8dff0;
  overflow-y:auto;
  display:flex;flex-direction:column;
  flex-shrink:0;
}}
.left .panel-title{{
  font-size:10px;font-weight:700;letter-spacing:1px;text-transform:uppercase;
  color:#7aadcf;padding:16px 16px 6px;
}}
.nav-item{{
  display:flex;align-items:center;gap:10px;
  padding:9px 16px;cursor:pointer;
  border-left:3px solid transparent;
  transition:background .15s,border-color .15s;
  font-size:12.5px;
}}
.nav-item:hover{{background:rgba(255,255,255,.07);border-left-color:#5ba3d0}}
.nav-item.active{{background:rgba(255,255,255,.12);border-left-color:#3b82d4;color:#fff;font-weight:600}}
.nav-num{{
  width:20px;height:20px;border-radius:50%;
  background:#2e75b6;color:#fff;
  font-size:10px;font-weight:700;
  display:flex;align-items:center;justify-content:center;
  flex-shrink:0;
}}
.nav-item.active .nav-num{{background:#3b82d4}}
.left-footer{{
  margin-top:auto;padding:14px 16px;font-size:10px;color:#5a8aaa;line-height:1.5;border-top:1px solid #274e6e;
}}

/* ── CENTER PANEL ── */
.center{{
  flex:1;overflow-y:auto;padding:24px 28px;
}}
.section{{display:none}}
.section.active{{display:block}}

.section-header{{margin-bottom:18px}}
.section-header h2{{font-size:18px;font-weight:700;color:#1f4e79;margin-bottom:4px}}
.section-header p{{font-size:12px;color:#57606a}}

.card{{background:#fff;border:1px solid #dde1e7;border-radius:8px;padding:18px;margin-bottom:18px;box-shadow:0 1px 4px rgba(0,0,0,.06)}}
.card img{{width:100%;border-radius:4px}}
.note{{font-size:11.5px;color:#57606a;margin-top:10px;line-height:1.5}}

/* ── About Data table ── */
.data-table-wrap{{overflow-x:auto;border-radius:6px;border:1px solid #dde1e7}}
.data-table{{width:max-content;min-width:100%;border-collapse:collapse;font-size:11.5px}}
.data-table th,.data-table td{{padding:6px 11px;white-space:nowrap;border-bottom:1px solid #f0f1f3}}
.data-table th{{border-bottom:2px solid #dde1e7;font-weight:600;font-size:11px;position:sticky;top:0;z-index:2}}
.data-table tr:hover td{{background:#f7f9fc}}
/* column type colours */
.col-id {{background:#f3eeff;color:#6b21a8}}
.col-cat{{background:#e0f7fa;color:#006064}}
.col-num{{background:#e3f2fd;color:#1565c0}}
.td-id  {{color:#6b21a8;font-weight:500}}
.td-cat {{color:#006064}}
.td-num {{color:#1f2328;font-variant-numeric:tabular-nums}}
/* scrollable body: 7 rows fixed */
.data-scroll{{max-height:224px;overflow-y:auto;overflow-x:auto}}
/* badges */
.badge-id {{display:inline-block;background:#f3eeff;color:#6b21a8;border:1px solid #d8b4fe;border-radius:3px;padding:1px 7px;font-size:10px;font-weight:600}}
.badge-cat{{display:inline-block;background:#e0f7fa;color:#006064;border:1px solid #80deea;border-radius:3px;padding:1px 7px;font-size:10px;font-weight:600}}
.badge-num{{display:inline-block;background:#e3f2fd;color:#1565c0;border:1px solid #90caf9;border-radius:3px;padding:1px 7px;font-size:10px;font-weight:600}}
/* legend table */
.leg-col{{font-weight:600;color:#1f2328;width:120px}}
.leg-desc{{color:#57606a;font-size:11px}}
/* colour key strip */
.col-key{{display:flex;gap:14px;flex-wrap:wrap;margin-bottom:12px;font-size:11.5px;align-items:center}}
.col-key-item{{display:flex;align-items:center;gap:5px}}
.col-dot{{width:12px;height:12px;border-radius:3px;flex-shrink:0}}

.kpi-row{{display:flex;gap:12px;margin-bottom:18px;flex-wrap:wrap}}
.kpi{{background:#fff;border:1px solid #dde1e7;border-radius:8px;padding:14px 16px;flex:1;min-width:130px;box-shadow:0 1px 4px rgba(0,0,0,.06)}}
.kpi .val{{font-size:22px;font-weight:700;color:#2e75b6;line-height:1.1}}
.kpi .lbl{{font-size:11px;color:#57606a;margin-top:3px}}

table{{width:100%;border-collapse:collapse;font-size:12px}}
th{{background:#f0f4f8;border-bottom:2px solid #dde1e7;padding:7px 10px;text-align:left;font-weight:600;color:#445;white-space:nowrap}}
td{{border-bottom:1px solid #f0f1f3;padding:6px 10px}}
tr:last-child td{{border-bottom:none}}
tr:hover td{{background:#f7f9fc}}
td.rank{{font-weight:700;color:#2e75b6;text-align:center;width:28px}}

.two-col{{display:grid;grid-template-columns:1fr 1fr;gap:16px}}
.two-col .card{{margin-bottom:0}}

/* ── RIGHT PANEL ── */
.right{{
  width:20%;min-width:180px;
  background:#fff;
  border-left:1px solid #dde1e7;
  overflow-y:auto;
  flex-shrink:0;
  padding:0 0 20px;
}}
.right .panel-title{{
  font-size:10px;font-weight:700;letter-spacing:1px;text-transform:uppercase;
  color:#57606a;padding:16px 14px 6px;border-bottom:1px solid #eee;
}}
.stat-block{{padding:12px 14px;border-bottom:1px solid #f0f1f3}}
.stat-block .label{{font-size:10px;color:#57606a;text-transform:uppercase;letter-spacing:.5px;margin-bottom:4px}}
.stat-block .value{{font-size:15px;font-weight:700;color:#1f4e79}}
.stat-block .sub{{font-size:10.5px;color:#888;margin-top:1px}}

.progress-wrap{{padding:12px 14px;border-bottom:1px solid #f0f1f3}}
.progress-wrap .label{{font-size:10px;color:#57606a;margin-bottom:5px}}
.progress-bar-bg{{background:#eef0f3;border-radius:4px;height:8px;overflow:hidden}}
.progress-bar-fill{{height:8px;border-radius:4px;background:#2e75b6}}

.tag-list{{padding:12px 14px;border-bottom:1px solid #f0f1f3;display:flex;flex-wrap:wrap;gap:5px}}
.tag{{background:#e8f0fe;color:#1a56db;border-radius:3px;padding:2px 7px;font-size:10.5px;font-weight:600}}
.tag.green{{background:#e6f4ea;color:#1e7e34}}
.tag.orange{{background:#fff3e0;color:#c65a00}}

.right-footer{{padding:14px;font-size:10px;color:#aaa;line-height:1.5}}

/* ── scrollbar ── */
::-webkit-scrollbar{{width:5px;height:5px}}
::-webkit-scrollbar-track{{background:transparent}}
::-webkit-scrollbar-thumb{{background:#ccc;border-radius:3px}}
</style>
</head>
<body>

<!-- TOP BAR -->
<div class="topbar">
  <div>
    <h1>&#127757; Global CO&#8322; Emissions &amp; Climate Analysis</h1>
  </div>
  <div class="meta">
    Source: Our World in Data &nbsp;|&nbsp;
    {meta["total_rows"]:,} rows &nbsp;|&nbsp; {meta["total_countries"]} countries &nbsp;|&nbsp;
    {meta["year_range"][0]}&ndash;{meta["year_range"][1]}
  </div>
</div>

<!-- 3-PANEL BODY -->
<div class="panels">

  <!-- ══ LEFT: NAVIGATION ══ -->
  <nav class="left" id="leftNav">
    <div class="panel-title">Sections</div>

    <div class="nav-item active" onclick="showSection('s0',this)">
      <span class="nav-num">&#9679;</span>About Data
    </div>
    <div class="nav-item" onclick="showSection('sc',this)">
      <span class="nav-num" style="background:#e67e22">&#10003;</span>Data Cleaning
    </div>
    <div class="nav-item" onclick="showSection('sd',this)">
      <span class="nav-num" style="background:#7030a0">&#126;</span>Distribution
    </div>
    <div class="nav-item" onclick="showSection('scorr',this)">
      <span class="nav-num" style="background:#c00000">&#8769;</span>Correlation
    </div>
    <div class="nav-item" onclick="showSection('s1',this)">
      <span class="nav-num">1</span>Global Trend
    </div>
    <div class="nav-item" onclick="showSection('s2',this)">
      <span class="nav-num">2</span>Statistics
    </div>
    <div class="nav-item" onclick="showSection('s3',this)">
      <span class="nav-num">3</span>Top Emitters
    </div>
    <div class="nav-item" onclick="showSection('s4',this)">
      <span class="nav-num">4</span>Per Capita
    </div>
    <div class="nav-item" onclick="showSection('s5',this)">
      <span class="nav-num">5</span>Fuel Sources
    </div>
    <div class="nav-item" onclick="showSection('s6',this)">
      <span class="nav-num">6</span>Country Trends
    </div>
    <div class="nav-item" onclick="showSection('s7',this)">
      <span class="nav-num">7</span>CO&#8322; vs GDP
    </div>
    <div class="nav-item" onclick="showSection('s8',this)">
      <span class="nav-num">8</span>Data Quality
    </div>

    <div class="left-footer">
      Analysis Year: <strong style="color:#8bbfd8">{meta["latest_year"]}</strong><br>
      Dataset: OWID CO&#8322; v2026
    </div>
  </nav>

  <!-- ══ CENTER: CONTENT ══ -->
  <main class="center" id="centerPanel">

    <!-- SECTION 0: About Data -->
    <section class="section active" id="s0">
      <div class="section-header">
        <h2>About the Data</h2>
        <p>Source overview, sample rows, and column-by-column guide for the OWID CO&#8322; dataset</p>
      </div>

      <!-- Description card -->
      <div class="card" style="padding:16px 18px">
        <p style="font-size:13.5px;font-weight:700;color:#1f4e79;margin-bottom:6px">
          Our World in Data &mdash; Global CO&#8322; and Greenhouse Gas Emissions Dataset
        </p>
        <p style="font-size:12.5px;color:#333;line-height:1.75">
          A comprehensive long-run dataset covering <strong>223 countries &amp; territories</strong> from
          <strong>1750 to 2025</strong>. It tracks annual CO&#8322; from fossil fuels, land-use change, and
          industry, as well as methane, nitrous oxide, total GHG, GDP, population, and energy consumption.
          Primary sources include the <em>Global Carbon Budget 2026</em>, the <em>Maddison Project Database</em>,
          and the <em>Energy Institute Statistical Review</em>.
        </p>
        <div style="display:flex;gap:20px;margin-top:12px;flex-wrap:wrap">
          <div style="font-size:12px"><span style="color:#57606a">Rows:</span> <strong>{meta["total_rows"]:,}</strong></div>
          <div style="font-size:12px"><span style="color:#57606a">Countries:</span> <strong>{meta["total_countries"]}</strong></div>
          <div style="font-size:12px"><span style="color:#57606a">Columns:</span> <strong>79</strong></div>
          <div style="font-size:12px"><span style="color:#57606a">Year range:</span> <strong>{meta["year_range"][0]}&ndash;{meta["year_range"][1]}</strong></div>
          <div style="font-size:12px"><span style="color:#57606a">License:</span> <strong>CC BY 4.0</strong></div>
        </div>
      </div>

      <!-- Data preview table -->
      <div class="card" style="padding:14px 16px">
        <div style="font-size:13px;font-weight:700;color:#1f4e79;margin-bottom:8px">
          Data Preview &nbsp;<span style="font-size:11px;font-weight:400;color:#57606a">(showing 20 rows, 2022 &mdash; 19 key columns)</span>
        </div>
        <div class="col-key">
          <div class="col-key-item"><div class="col-dot" style="background:#f3eeff;border:1px solid #d8b4fe"></div><span style="color:#6b21a8;font-weight:600">ID / Unique</span></div>
          <div class="col-key-item"><div class="col-dot" style="background:#e0f7fa;border:1px solid #80deea"></div><span style="color:#006064;font-weight:600">Categorical</span></div>
          <div class="col-key-item"><div class="col-dot" style="background:#e3f2fd;border:1px solid #90caf9"></div><span style="color:#1565c0;font-weight:600">Numerical</span></div>
        </div>
        <!-- sticky header outside the scroll div -->
        <div class="data-table-wrap">
          <table class="data-table" style="width:max-content">
            <thead><tr>{_col_headers_html}</tr></thead>
          </table>
          <div class="data-scroll">
            <table class="data-table" style="width:max-content">
              <tbody>{_data_rows_html}</tbody>
            </table>
          </div>
        </div>
      </div>

      <!-- Column guide -->
      <div class="card" style="padding:14px 16px">
        <div style="font-size:13px;font-weight:700;color:#1f4e79;margin-bottom:10px">
          Column Guide &nbsp;<span style="font-size:11px;font-weight:400;color:#57606a">({len(DISPLAY_COLS)} columns shown)</span>
        </div>
        <table>
          <thead><tr><th style="width:120px">Column</th><th style="width:100px">Type</th><th>Description</th></tr></thead>
          <tbody>{_legend_rows_html}</tbody>
        </table>
      </div>
    </section>

    <!-- SECTION C: Data Cleaning -->
    <section class="section" id="sc">
      <div class="section-header">
        <h2>Data Cleaning &amp; Quality Audit</h2>
        <p>All issues found in the OWID CO&#8322; dataset, what was done, and before &amp; after for each</p>
      </div>

      <!-- Summary banner -->
      <div class="card" style="padding:14px 18px;background:#f0f7ff;border-color:#bdd7f5">
        <div style="display:flex;gap:24px;flex-wrap:wrap;align-items:center">
          <div>
            <div style="font-size:11px;color:#57606a;text-transform:uppercase;letter-spacing:.5px">Raw rows</div>
            <div style="font-size:22px;font-weight:700;color:#1f4e79">{CR["summary"]["raw_rows"]:,}</div>
          </div>
          <div style="color:#aaa;font-size:20px">&rarr;</div>
          <div>
            <div style="font-size:11px;color:#57606a;text-transform:uppercase;letter-spacing:.5px">Clean rows</div>
            <div style="font-size:22px;font-weight:700;color:#1e7e34">{CR["summary"]["clean_rows"]:,}</div>
          </div>
          <div style="color:#aaa;font-size:20px">&rarr;</div>
          <div>
            <div style="font-size:11px;color:#57606a;text-transform:uppercase;letter-spacing:.5px">Rows removed</div>
            <div style="font-size:22px;font-weight:700;color:#c65a00">{CR["summary"]["rows_removed"]:,}</div>
            <div style="font-size:10px;color:#888">aggregate/continent rows</div>
          </div>
          <div style="margin-left:auto;display:flex;gap:10px;flex-wrap:wrap">
            <span style="display:inline-flex;align-items:center;gap:5px;background:#e6f4ea;color:#1e7e34;border:1px solid #a8d5b5;border-radius:4px;padding:4px 10px;font-size:11.5px;font-weight:600">&#10003; Fixed: 1</span>
            <span style="display:inline-flex;align-items:center;gap:5px;background:#fff8e1;color:#a16207;border:1px solid #fcd34d;border-radius:4px;padding:4px 10px;font-size:11.5px;font-weight:600">&#9432; Noted: 6</span>
            <span style="display:inline-flex;align-items:center;gap:5px;background:#f0fdf4;color:#166534;border:1px solid #bbf7d0;border-radius:4px;padding:4px 10px;font-size:11.5px;font-weight:600">&#9679; Clean: 1</span>
          </div>
        </div>
      </div>

{_cleaning_cards_html}

    </section>

    <!-- SECTION D: Data Distribution -->
    <section class="section" id="sd">
      <div class="section-header">
        <h2>Data Distribution</h2>
        <p>Histogram + box plot for each numeric column &mdash; 2022 snapshot &mdash; understand shape, spread, and outliers</p>
      </div>

      <!-- Column selector tabs -->
      <div class="card" style="padding:12px 16px">
        <div style="font-size:11px;color:#57606a;margin-bottom:8px;font-weight:600;text-transform:uppercase;letter-spacing:.5px">Select Column</div>
        <div id="distTabs" style="display:flex;flex-wrap:wrap;gap:6px">{_dist_tab_buttons_html}</div>
      </div>

      <!-- Chart display area -->
      <div id="distChartArea"></div>

      <!-- Summary table -->
      <div class="card" style="padding:14px 16px">
        <div style="font-size:13px;font-weight:700;color:#1f4e79;margin-bottom:10px">Distribution Summary Table &mdash; All Columns (2022)</div>
        <div style="overflow-x:auto">
          <table>
            <thead>
              <tr>
                <th>Column</th><th>N</th><th>Mean</th><th>Median</th><th>Std Dev</th>
                <th>Skew</th><th>Kurtosis</th><th>Outliers</th><th>Shape</th>
              </tr>
            </thead>
            <tbody>{_dist_summary_table_html}</tbody>
          </table>
        </div>
      </div>
    </section>

    <!-- SECTION CORR: Correlation -->
    <section class="section" id="scorr">
      <div class="section-header">
        <h2>Correlation Analysis</h2>
        <p>How columns relate to each other &mdash; Pearson &amp; Spearman heatmaps, scatter grids, and pairwise strength table</p>
      </div>

      <!-- View switcher -->
      <div class="card" style="padding:10px 16px">
        <div style="display:flex;gap:8px;flex-wrap:wrap">
          <button data-view="heatmap_p"  onclick="showCorrView(this)" style="padding:5px 13px;border:1px solid #d0d7de;border-radius:4px;font-size:11px;cursor:pointer;background:#1f4e79;color:#fff;border-color:#1f4e79">Pearson Heatmap</button>
          <button data-view="heatmap_s"  onclick="showCorrView(this)" style="padding:5px 13px;border:1px solid #d0d7de;border-radius:4px;font-size:11px;cursor:pointer;background:#f7f8fa;color:#1f2328">Spearman Heatmap</button>
          <button data-view="scatters"   onclick="showCorrView(this)" style="padding:5px 13px;border:1px solid #d0d7de;border-radius:4px;font-size:11px;cursor:pointer;background:#f7f8fa;color:#1f2328">Top 9 Scatter Grid</button>
          <button data-view="drivers"    onclick="showCorrView(this)" style="padding:5px 13px;border:1px solid #d0d7de;border-radius:4px;font-size:11px;cursor:pointer;background:#f7f8fa;color:#1f2328">CO&#8322; vs Drivers</button>
        </div>
      </div>

      <!-- Chart display -->
      <div id="corrChartArea" class="card" style="padding:14px 16px">
        <img id="corrChartImg" src="data:image/png;base64,{CORRR["charts"]["heatmap"]}" style="width:100%;border-radius:4px">
        <p id="corrChartNote" class="note" style="margin-top:10px">
          Red = positive correlation, Blue = negative. Values close to +1 or -1 indicate strong relationships.
          Diagonal is always 1.0 (self-correlation). Bold values indicate |r| &gt; 0.7.
        </p>
      </div>

      <!-- Top pairs table -->
      <div class="card" style="padding:14px 16px">
        <div style="font-size:13px;font-weight:700;color:#1f4e79;margin-bottom:10px">Top 20 Strongest Pairwise Correlations (Pearson r)</div>
        <div style="overflow-x:auto">
          <table>
            <thead>
              <tr>
                <th>#</th><th>Column A</th><th>Column B</th>
                <th>Pearson r</th><th>Spearman &rho;</th>
                <th>Strength</th><th>Direction</th><th>Interpretation</th>
              </tr>
            </thead>
            <tbody>{_corr_pairs_table_html}</tbody>
          </table>
        </div>
      </div>
    </section>

    <!-- SECTION 1: Global Trend -->
    <section class="section" id="s1">
      <div class="section-header">
        <h2>1. Global CO&#8322; Emissions Trend (1900&ndash;2022)</h2>
        <p>How total annual emissions have changed over more than a century</p>
      </div>
      <div class="card">
        {img("global_trend", "Global CO2 trend")}
        <p class="note">
          Emissions grew slowly through the early industrial era, then accelerated sharply after 1950 with post-war
          economic expansion. A brief dip appeared around 2008&ndash;09 (financial crisis) and 2020 (COVID-19),
          but the long-term trajectory remains steeply upward.
        </p>
      </div>
    </section>

    <!-- SECTION 2: Statistics -->
    <section class="section" id="s2">
      <div class="section-header">
        <h2>2. Summary Statistics (2022)</h2>
        <p>Descriptive statistics across all countries with reported CO&#8322; data</p>
      </div>
      <div class="card">
        <table>
          <thead>
            <tr><th>Metric</th><th>Count</th><th>Mean</th><th>Median</th><th>Max</th></tr>
          </thead>
          <tbody>
            <tr><td>Total CO&#8322; (Mt)</td><td>{stat_val("co2","count","{:,.0f}")}</td><td>{stat_val("co2","mean")}</td><td>{stat_val("co2","50%")}</td><td>{stat_val("co2","max")}</td></tr>
            <tr><td>CO&#8322; per Capita (t)</td><td>{stat_val("co2_per_capita","count","{:,.0f}")}</td><td>{stat_val("co2_per_capita","mean")}</td><td>{stat_val("co2_per_capita","50%")}</td><td>{stat_val("co2_per_capita","max")}</td></tr>
            <tr><td>CO&#8322; per GDP (kg/$)</td><td>{stat_val("co2_per_gdp","count","{:,.0f}")}</td><td>{stat_val("co2_per_gdp","mean")}</td><td>{stat_val("co2_per_gdp","50%")}</td><td>{stat_val("co2_per_gdp","max")}</td></tr>
            <tr><td>Population</td><td>{stat_val("population","count","{:,.0f}")}</td><td>{stat_val("population","mean","{:,.0f}")}</td><td>{stat_val("population","50%","{:,.0f}")}</td><td>{stat_val("population","max","{:,.0f}")}</td></tr>
            <tr><td>GDP (Int$ 2011)</td><td>{stat_val("gdp","count","{:,.0f}")}</td><td>{stat_val("gdp","mean","{:,.0f}")}</td><td>{stat_val("gdp","50%","{:,.0f}")}</td><td>{stat_val("gdp","max","{:,.0f}")}</td></tr>
          </tbody>
        </table>
        <p class="note">The huge gap between mean (165 Mt) and median (10.5 Mt) reflects extreme right-skew &mdash; a few large emitters dominate total output while most countries emit relatively little.</p>
      </div>
    </section>

    <!-- SECTION 3: Top Emitters -->
    <section class="section" id="s3">
      <div class="section-header">
        <h2>3. Top 10 CO&#8322; Emitters (2022)</h2>
        <p>Countries producing the most absolute CO&#8322; in 2022</p>
      </div>
      <div class="card">{img("top10_emitters", "Top 10 emitters")}</div>
      <div class="card">
        <table>
          <thead><tr><th>#</th><th>Country</th><th>Total CO&#8322; (Mt)</th><th>Per Capita (t)</th><th>Global Share</th></tr></thead>
          <tbody>{top10_rows}</tbody>
        </table>
        <p class="note">China and the US together account for ~45% of global emissions. The top 10 collectively produce over 70%.</p>
      </div>
    </section>

    <!-- SECTION 4: Per Capita -->
    <section class="section" id="s4">
      <div class="section-header">
        <h2>4. CO&#8322; Per Capita Leaders (2022)</h2>
        <p>Countries with the highest emissions per person (population &ge; 1 million)</p>
      </div>
      <div class="card">{img("top10_percapita", "Top 10 per capita")}</div>
      <div class="card">
        <table>
          <thead><tr><th>#</th><th>Country</th><th>CO&#8322; per Person (t)</th><th>Total CO&#8322; (Mt)</th></tr></thead>
          <tbody>{pc_rows}</tbody>
        </table>
        <p class="note">Gulf states dominate per-capita rankings, driven by high energy consumption, petrochemical industries, and subsidised fuel prices.</p>
      </div>
    </section>

    <!-- SECTION 5: Fuel Sources -->
    <section class="section" id="s5">
      <div class="section-header">
        <h2>5. CO&#8322; by Fuel Source &mdash; Global 2022</h2>
        <p>Breakdown of emissions by energy source</p>
      </div>
      <div class="two-col">
        <div class="card">{img("fuel_breakdown", "Fuel source pie")}</div>
        <div class="card">
          <table>
            <thead><tr><th>Source</th><th>CO&#8322; (Mt)</th><th>Share</th></tr></thead>
            <tbody>{fuel_rows}</tbody>
          </table>
          <p class="note" style="margin-top:12px">
            Coal is the most carbon-intensive fuel and remains the largest single source despite renewable growth.
            Gas emissions have risen with LNG trade expansion.
          </p>
        </div>
      </div>
    </section>

    <!-- SECTION 6: Country Trends -->
    <section class="section" id="s6">
      <div class="section-header">
        <h2>6. Emissions Trends &mdash; Top 5 Countries (1990&ndash;2022)</h2>
        <p>How the biggest emitters have changed over three decades</p>
      </div>
      <div class="card">
        {img("top5_trends", "Top 5 country trends")}
        <p class="note">
          China&rsquo;s emissions surged ~4&times; since 1990, overtaking the US around 2006.
          The US has declined steadily since 2007. India is on a steep growth trajectory.
          Russia and Japan have remained broadly flat.
        </p>
      </div>
    </section>

    <!-- SECTION 7: CO2 vs GDP -->
    <section class="section" id="s7">
      <div class="section-header">
        <h2>7. CO&#8322; per Capita vs GDP (2022)</h2>
        <p>Relationship between economic output and emissions intensity &mdash; bubble size = population</p>
      </div>
      <div class="card">
        {img("co2_vs_gdp", "CO2 vs GDP scatter")}
        <p class="note">
          Wealthier nations tend to emit more per person, but nuclear &amp; renewables adoption creates notable
          outliers (France, Sweden, Switzerland). Large developing economies (India, China) cluster in the
          lower-middle zone. Gulf states appear as high-income, high-emission outliers.
        </p>
      </div>
    </section>

    <!-- SECTION 8: Data Quality -->
    <section class="section" id="s8">
      <div class="section-header">
        <h2>8. Data Quality &mdash; Missing Values</h2>
        <p>Share of missing data per column across the full dataset</p>
      </div>
      <div class="card">
        <table>
          <thead><tr><th>Column</th><th>Missing Rows</th><th>Missing %</th></tr></thead>
          <tbody>{missing_rows}</tbody>
        </table>
        <p class="note">
          Historical data before 1900 and trade-adjusted metrics drive high missing rates in GDP and energy columns.
          Core CO&#8322; emissions from 1950 onward are well populated for major economies.
        </p>
      </div>
    </section>

  </main><!-- end center -->

  <!-- ══ RIGHT: CONTROLS / STATS ══ -->
  <aside class="right" id="rightPanel">
    <div class="panel-title">Context &amp; Stats</div>

    <!-- Dynamic content updated by JS -->
    <div id="rightContent"></div>

    <div class="right-footer">
      CO&#8322; Data Analysis<br>
      Source: Our World in Data<br>
      Python &middot; pandas &middot; matplotlib
    </div>
  </aside>

</div><!-- end panels -->

<script>
// ── Section data for right panel ──────────────────────────────────────────────
var rightData = {{
  s0: `
    <div class="stat-block"><div class="label">Dataset</div><div class="value">OWID CO&#8322;</div><div class="sub">Our World in Data</div></div>
    <div class="stat-block"><div class="label">Total rows</div><div class="value">{meta["total_rows"]:,}</div><div class="sub">All countries &amp; years</div></div>
    <div class="stat-block"><div class="label">Countries</div><div class="value">{meta["total_countries"]}</div><div class="sub">Incl. territories</div></div>
    <div class="stat-block"><div class="label">Year span</div><div class="value">{meta["year_range"][0]}&ndash;{meta["year_range"][1]}</div><div class="sub">275 years of data</div></div>
    <div class="stat-block"><div class="label">Columns</div><div class="value">79 total</div><div class="sub">19 shown in preview</div></div>
    <div class="stat-block"><div class="label">License</div><div class="value">CC BY 4.0</div><div class="sub">Free to share &amp; adapt</div></div>
    <div class="stat-block"><div class="label">Column types</div><div class="value">3 types</div><div class="sub">ID / Cat / Numerical</div></div>
    <div class="tag-list">
      <span class="badge-id">ID / Unique</span>
      <span class="badge-cat">Categorical</span>
      <span class="badge-num">Numerical</span>
    </div>
    <div style="padding:12px 14px;font-size:10.5px;color:#57606a;line-height:1.6">
      <strong>ID/Unique</strong> &mdash; identifiers like country name, ISO code<br>
      <strong>Categorical</strong> &mdash; discrete labels like year<br>
      <strong>Numerical</strong> &mdash; measurable quantities (CO&#8322;, GDP&hellip;)
    </div>`,

  sc: `
    <div class="stat-block"><div class="label">Raw rows</div><div class="value">{CR["summary"]["raw_rows"]:,}</div><div class="sub">Before cleaning</div></div>
    <div class="stat-block"><div class="label">Clean rows</div><div class="value">{CR["summary"]["clean_rows"]:,}</div><div class="sub">After removing aggregates</div></div>
    <div class="stat-block"><div class="label">Removed</div><div class="value">{CR["summary"]["rows_removed"]:,}</div><div class="sub">Continent / world rows</div></div>
    <div class="stat-block"><div class="label">Issues found</div><div class="value">8</div><div class="sub">Across all checks</div></div>
    <div class="stat-block"><div class="label">Actually fixed</div><div class="value">1</div><div class="sub">Aggregate row removal</div></div>
    <div class="stat-block"><div class="label">Verdict</div><div class="value" style="color:#1e7e34">Mostly Clean</div><div class="sub">No imputation needed</div></div>
    <div class="tag-list">
      <span style="display:inline-block;background:#e6f4ea;color:#1e7e34;border:1px solid #a8d5b5;border-radius:3px;padding:1px 7px;font-size:10px;font-weight:600">&#10003; No duplicates</span>
      <span style="display:inline-block;background:#e6f4ea;color:#1e7e34;border:1px solid #a8d5b5;border-radius:3px;padding:1px 7px;font-size:10px;font-weight:600">&#10003; Valid ISO codes</span>
      <span style="display:inline-block;background:#fff8e1;color:#a16207;border:1px solid #fcd34d;border-radius:3px;padding:1px 7px;font-size:10px;font-weight:600">&#9432; Missing data</span>
      <span style="display:inline-block;background:#fff8e1;color:#a16207;border:1px solid #fcd34d;border-radius:3px;padding:1px 7px;font-size:10px;font-weight:600">&#9432; Neg GHG (valid)</span>
    </div>`,

  sd: `
    <div id="rightDistContent">{_dist_right_first_html}</div>`,

  scorr: `{_corr_right_html}`,

  s1: `
    <div class="stat-block"><div class="label">Global CO&#8322; 2022</div><div class="value">37,491 Mt</div><div class="sub">Million tonnes</div></div>
    <div class="stat-block"><div class="label">Global CO&#8322; 1900</div><div class="value">~2,000 Mt</div><div class="sub">~19x growth since 1900</div></div>
    <div class="stat-block"><div class="label">Peak growth</div><div class="value">1950&ndash;1980</div><div class="sub">Post-war industrialisation</div></div>
    <div class="stat-block"><div class="label">Largest dip</div><div class="value">2020</div><div class="sub">COVID-19 (-5.4%)</div></div>
    <div class="progress-wrap">
      <div class="label">1900 &rarr; 2022 growth</div>
      <div class="progress-bar-bg"><div class="progress-bar-fill" style="width:95%"></div></div>
      <div style="font-size:10px;color:#888;margin-top:3px">~1,800% increase</div>
    </div>`,

  s2: `
    <div class="stat-block"><div class="label">Mean CO&#8322; / country</div><div class="value">165.7 Mt</div><div class="sub">2022</div></div>
    <div class="stat-block"><div class="label">Median CO&#8322; / country</div><div class="value">10.5 Mt</div><div class="sub">Severe right-skew</div></div>
    <div class="stat-block"><div class="label">Mean per capita</div><div class="value">4.59 t</div><div class="sub">tonnes/person 2022</div></div>
    <div class="stat-block"><div class="label">Median per capita</div><div class="value">3.18 t</div><div class="sub">tonnes/person 2022</div></div>
    <div class="stat-block"><div class="label">Mean CO&#8322;/GDP</div><div class="value">0.24 kg/$</div><div class="sub">Carbon intensity</div></div>`,

  s3: `
    <div class="stat-block"><div class="label">#1 Emitter</div><div class="value">China</div><div class="sub">11,695 Mt &bull; 31.2%</div></div>
    <div class="stat-block"><div class="label">#2 Emitter</div><div class="value">USA</div><div class="sub">5,066 Mt &bull; 13.5%</div></div>
    <div class="stat-block"><div class="label">#3 Emitter</div><div class="value">India</div><div class="sub">2,821 Mt &bull; 7.5%</div></div>
    <div class="stat-block"><div class="label">Top 10 share</div><div class="value">~70%</div><div class="sub">of global emissions</div></div>
    <div class="progress-wrap">
      <div class="label">China share</div>
      <div class="progress-bar-bg"><div class="progress-bar-fill" style="width:31%"></div></div>
      <div style="font-size:10px;color:#888;margin-top:3px">31.2% of global total</div>
    </div>
    <div class="progress-wrap">
      <div class="label">USA share</div>
      <div class="progress-bar-bg"><div class="progress-bar-fill" style="width:13.5%;background:#ed7d31"></div></div>
      <div style="font-size:10px;color:#888;margin-top:3px">13.5% of global total</div>
    </div>`,

  s4: `
    <div class="stat-block"><div class="label">Highest per capita</div><div class="value">Qatar</div><div class="sub">35.77 t/person</div></div>
    <div class="stat-block"><div class="label">Global average</div><div class="value">4.59 t</div><div class="sub">per person, 2022</div></div>
    <div class="stat-block"><div class="label">Qatar vs avg</div><div class="value">7.8&times;</div><div class="sub">above global mean</div></div>
    <div class="stat-block"><div class="label">Filter</div><div class="value">Pop &ge; 1M</div><div class="sub">Excludes micro-states</div></div>
    <div class="tag-list">
      <span class="tag orange">Qatar</span><span class="tag orange">Bahrain</span>
      <span class="tag orange">Kuwait</span><span class="tag orange">UAE</span>
      <span class="tag">USA</span><span class="tag">Australia</span>
    </div>`,

  s5: `
    <div class="stat-block"><div class="label">Coal share</div><div class="value">41.6%</div><div class="sub">15,249 Mt</div></div>
    <div class="stat-block"><div class="label">Oil share</div><div class="value">33.0%</div><div class="sub">12,080 Mt</div></div>
    <div class="stat-block"><div class="label">Gas share</div><div class="value">21.1%</div><div class="sub">7,721 Mt</div></div>
    <div class="stat-block"><div class="label">Cement share</div><div class="value">4.3%</div><div class="sub">1,589 Mt</div></div>
    <div class="progress-wrap">
      <div class="label">Coal dominance</div>
      <div class="progress-bar-bg"><div class="progress-bar-fill" style="width:42%;background:#c00000"></div></div>
    </div>
    <div class="progress-wrap">
      <div class="label">Oil</div>
      <div class="progress-bar-bg"><div class="progress-bar-fill" style="width:33%;background:#ed7d31"></div></div>
    </div>
    <div class="progress-wrap">
      <div class="label">Gas</div>
      <div class="progress-bar-bg"><div class="progress-bar-fill" style="width:21%;background:#ffc000"></div></div>
    </div>`,

  s6: `
    <div class="stat-block"><div class="label">China growth</div><div class="value">+317%</div><div class="sub">1990 &rarr; 2022</div></div>
    <div class="stat-block"><div class="label">USA change</div><div class="value">&minus;17%</div><div class="sub">1990 &rarr; 2022</div></div>
    <div class="stat-block"><div class="label">India growth</div><div class="value">+380%</div><div class="sub">1990 &rarr; 2022</div></div>
    <div class="stat-block"><div class="label">Period</div><div class="value">1990&ndash;2022</div><div class="sub">32 years</div></div>
    <div class="tag-list">
      <span class="tag orange">China &#8679;</span>
      <span class="tag orange">India &#8679;</span>
      <span class="tag green">USA &#8681;</span>
      <span class="tag">Russia &mdash;</span>
      <span class="tag">Japan &mdash;</span>
    </div>`,

  s7: `
    <div class="stat-block"><div class="label">Chart type</div><div class="value">Bubble</div><div class="sub">CO&#8322;/cap vs GDP</div></div>
    <div class="stat-block"><div class="label">Countries shown</div><div class="value">Top 60</div><div class="sub">By population</div></div>
    <div class="stat-block"><div class="label">Bubble size</div><div class="value">Population</div><div class="sub">Larger = more people</div></div>
    <div class="stat-block"><div class="label">Colour</div><div class="value">CO&#8322;/capita</div><div class="sub">Red = higher emissions</div></div>
    <div class="tag-list">
      <span class="tag green">Low-carbon outliers</span>
      <span class="tag orange">Gulf states</span>
      <span class="tag">G7</span>
    </div>`,

  s8: `
    <div class="stat-block"><div class="label">Best coverage</div><div class="value">CO&#8322; (1950+)</div><div class="sub">~50% overall due to 1750</div></div>
    <div class="stat-block"><div class="label">Worst coverage</div><div class="value">Energy cols</div><div class="sub">~79% missing (pre-1965)</div></div>
    <div class="stat-block"><div class="label">GDP coverage</div><div class="value">~32%</div><div class="sub">Maddison series</div></div>
    <div class="stat-block"><div class="label">Columns checked</div><div class="value">15</div><div class="sub">Core analysis cols</div></div>
    <div class="tag-list">
      <span class="tag green">CO&#8322; &#10003;</span>
      <span class="tag orange">Energy ~</span>
      <span class="tag orange">GDP ~</span>
      <span class="tag">Methane &#10003;</span>
    </div>`
}};

// ── Correlation view switcher ──────────────────────────────────────────────────
var corrImgs = {{
  heatmap_p: "data:image/png;base64,{CORRR["charts"]["heatmap"]}",
  heatmap_s: "data:image/png;base64,{CORRR["charts"]["spearman"]}",
  scatters:  "data:image/png;base64,{CORRR["charts"]["scatters"]}",
  drivers:   "data:image/png;base64,{CORRR["charts"]["drivers"]}",
}};
var corrNotes = {{
  heatmap_p: "Pearson r heatmap. Red = positive, Blue = negative. Measures linear relationships. Bold = |r| > 0.7.",
  heatmap_s: "Spearman \u03c1 heatmap. Rank-based measure \u2014 more robust to outliers and non-linear monotonic relationships.",
  scatters:  "Top 9 strongest pairwise correlations. Each scatter includes a red OLS regression line and Pearson r value.",
  drivers:   "CO\u2082 vs four key economic and energy drivers. *** p<0.001. Both Pearson r and Spearman \u03c1 shown.",
}};
function showCorrView(btn) {{
  document.querySelectorAll('#scorr .card button').forEach(function(b) {{
    b.style.background = '#f7f8fa'; b.style.color = '#1f2328'; b.style.borderColor = '#d0d7de';
  }});
  btn.style.background = '#1f4e79'; btn.style.color = '#fff'; btn.style.borderColor = '#1f4e79';
  var view = btn.dataset.view;
  document.getElementById('corrChartImg').src  = corrImgs[view]  || '';
  document.getElementById('corrChartNote').textContent = corrNotes[view] || '';
}}

// ── Distribution chart data ────────────────────────────────────────────────────
var distData = {{
{_dist_js_data_entries}}};

// Show a distribution chart
function showDist(col, btn) {{
  // update active tab button
  document.querySelectorAll('#distTabs button').forEach(function(b) {{
    b.style.background = '#f7f8fa';
    b.style.color      = '#1f2328';
    b.style.borderColor= '#d0d7de';
  }});
  btn.style.background  = '#1f4e79';
  btn.style.color       = '#fff';
  btn.style.borderColor = '#1f4e79';

  var d = distData[col];
  if (!d) return;

  // update chart area
  document.getElementById('distChartArea').innerHTML =
    '<div class="card" style="padding:14px 16px">' +
    '<div style="font-size:11px;color:#57606a;margin-bottom:8px;line-height:1.6">' + d.desc + '</div>' +
    '<img src="' + d.img + '" alt="distribution chart" style="width:100%;border-radius:4px">' +
    '</div>';

  // highlight summary table row
  document.querySelectorAll('[id^="dtr_"]').forEach(function(r) {{
    r.style.background = '';
  }});
  var row = document.getElementById('dtr_' + col);
  if (row) {{
    row.style.background = '#eef4ff';
    row.scrollIntoView({{block:'nearest'}});
  }}

  // update right panel
  document.getElementById('rightContent').innerHTML = d.right;
}}

// ── Navigation logic ───────────────────────────────────────────────────────────
function showSection(id, el) {{
  document.querySelectorAll('.section').forEach(function(s){{s.classList.remove('active')}});
  document.querySelectorAll('.nav-item').forEach(function(n){{n.classList.remove('active')}});
  document.getElementById(id).classList.add('active');
  el.classList.add('active');
  document.getElementById('rightContent').innerHTML = rightData[id] || '';
  document.getElementById('centerPanel').scrollTop = 0;
  // when entering distribution section, show first chart automatically
  if (id === 'sd') {{
    var firstBtn = document.querySelector('#distTabs button');
    if (firstBtn && !document.getElementById('distChartArea').innerHTML.trim()) {{
      showDist(firstBtn.dataset.col, firstBtn);
    }}
  }}
}}

// initialise right panel
document.getElementById('rightContent').innerHTML = rightData['s0'];
// pre-render first distribution chart so it shows immediately on tab click
(function() {{
  var firstBtn = document.querySelector('#distTabs button');
  if (firstBtn) {{ showDist(firstBtn.dataset.col, firstBtn); }}
}})();
</script>

</body>
</html>"""

out = os.path.join(BASE, "co2_report.html")
with open(out, "w", encoding="utf-8") as f:
    f.write(html)
print("3-panel HTML report written to", out)
