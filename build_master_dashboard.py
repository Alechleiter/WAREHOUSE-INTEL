import csv, json
from collections import Counter

master = r"C:\Users\albea\WAREHOUSE\Industrial_Warehouse_MASTER_ALL.csv"

with open(master, "r", encoding="utf-8") as f:
    reader = csv.DictReader(f)
    rows = list(reader)

parcels_js = []
use_counts = Counter()
city_counts = Counter()
county_counts = Counter()
sqft_buckets = Counter()
zip_counts = Counter()
total_sqft = 0
max_sqft = 0
la_sqfts = []
rv_sqfts = []
bldg_count = 0
land_count = 0

for r in rows:
    use2 = r.get("Property Use Type", "").strip()
    city = r.get("City", "").strip()
    sqft_raw = r.get("Square Footage", "").strip().replace(",", "")
    zc = r.get("Zip Code", "").strip()
    addr = r.get("Property Location", "").strip()
    lat = r.get("Location Latitude", "").strip()
    lon = r.get("Location Longitude", "").strip()
    yb = r.get("Year Built", "").strip()
    tv = r.get("Total Value", "").strip().replace(",", "")
    county = r.get("County", "").strip()
    pid = r.get("Parcel ID", "").strip()
    size_type = r.get("Size Type", "").strip()
    biz_name = r.get("Business Name", "").strip()

    try: sqft = int(float(sqft_raw))
    except: sqft = 0
    try: total_val = int(float(tv))
    except: total_val = 0
    try: year_built = int(yb)
    except: year_built = 0
    try: lat_f = round(float(lat), 5)
    except: lat_f = 0
    try: lon_f = round(float(lon), 5)
    except: lon_f = 0

    total_sqft += sqft
    if sqft > max_sqft: max_sqft = sqft
    if county == "Los Angeles": la_sqfts.append(sqft)
    elif county == "Riverside": rv_sqfts.append(sqft)
    if size_type == "Building": bldg_count += 1
    else: land_count += 1
    if use2: use_counts[use2] += 1
    if city: city_counts[city] += 1
    if zc: zip_counts[zc] += 1
    if county: county_counts[county] += 1

    if sqft >= 1000000: sqft_buckets["1M+"] += 1
    elif sqft >= 500000: sqft_buckets["500k-1M"] += 1
    elif sqft >= 200000: sqft_buckets["200k-500k"] += 1
    elif sqft >= 100000: sqft_buckets["100k-200k"] += 1
    else: sqft_buckets["50k-100k"] += 1

    # [pid, addr, city, zip, use, sqft, year_built, total_val, lat, lon, county, size_type, biz_name]
    parcels_js.append([pid, addr, city, zc, use2[:20], sqft, year_built, total_val, lat_f, lon_f, county, size_type, biz_name])

parcels_js.sort(key=lambda x: -x[5])

avg_sqft = total_sqft // len(rows)
sqft_list = sorted([p[5] for p in parcels_js])
median_sqft = sqft_list[len(sqft_list) // 2]
la_avg = sum(la_sqfts) // len(la_sqfts) if la_sqfts else 0
la_median = sorted(la_sqfts)[len(la_sqfts) // 2] if la_sqfts else 0
la_max = max(la_sqfts) if la_sqfts else 0
rv_avg = sum(rv_sqfts) // len(rv_sqfts) if rv_sqfts else 0
rv_median = sorted(rv_sqfts)[len(rv_sqfts) // 2] if rv_sqfts else 0
rv_max = max(rv_sqfts) if rv_sqfts else 0

use_sorted = use_counts.most_common(10)
city_sorted = city_counts.most_common(20)
bucket_order = ["50k-100k", "100k-200k", "200k-500k", "500k-1M", "1M+"]
bucket_vals = [sqft_buckets.get(b, 0) for b in bucket_order]
all_zips = sorted(zip_counts.keys())
unique_cities = sorted(city_counts.keys())
unique_uses = sorted(use_counts.keys())

# Build zip-level aggregates for Zip Codes page
zip_agg = {}
for p in parcels_js:
    z = p[3]
    if not z: continue
    if z not in zip_agg:
        zip_agg[z] = {"count": 0, "sqft": 0, "val": 0, "cities": set(), "county": ""}
    zip_agg[z]["count"] += 1
    zip_agg[z]["sqft"] += p[5]
    zip_agg[z]["val"] += p[7]
    if p[2]: zip_agg[z]["cities"].add(p[2])
    if p[10]: zip_agg[z]["county"] = p[10]

zip_data = []
for z in sorted(zip_agg.keys()):
    d = zip_agg[z]
    avg = d["sqft"] // d["count"] if d["count"] else 0
    zip_data.append([z, list(d["cities"])[:3], d["count"], d["sqft"], avg, d["val"], d["county"]])

print(f"Parcels: {len(parcels_js)}")
print(f"Avg sqft: {avg_sqft:,}, Median: {median_sqft:,}, Max: {max_sqft:,}")
print(f"Unique zips: {len(all_zips)}, Cities: {len(unique_cities)}")
print(f"Counties: {dict(county_counts)}")

parcels_json = json.dumps(parcels_js)
zip_data_json = json.dumps(zip_data)
use_labels_json = json.dumps([u[0] for u in use_sorted])
use_values_json = json.dumps([u[1] for u in use_sorted])
city_labels_json = json.dumps([c[0] for c in city_sorted])
city_values_json = json.dumps([c[1] for c in city_sorted])
bucket_labels_json = json.dumps(bucket_order)
bucket_values_json = json.dumps(bucket_vals)
cities_json = json.dumps(unique_cities)
uses_json = json.dumps(unique_uses)

la_count = county_counts.get("Los Angeles", 0)
rv_count = county_counts.get("Riverside", 0)
total_parcels = len(parcels_js)
tenant_count = sum(1 for p in parcels_js if p[12])

# Dashboard enhanced data
top10_zips_data = sorted(zip_agg.items(), key=lambda x: -x[1]["count"])[:10]
top10_props_data = sorted(parcels_js, key=lambda x: -x[5])[:10]
la_pct = round(la_count / total_parcels * 100) if total_parcels else 0
rv_pct = round(rv_count / total_parcels * 100) if total_parcels else 0

top_zips_html = ""
if top10_zips_data:
    max_zc = top10_zips_data[0][1]["count"]
    for z, d in top10_zips_data:
        bar_w = round(d["count"] / max_zc * 100) if max_zc else 0
        cities_str = ", ".join(list(d["cities"])[:2])
        top_zips_html += (
            f'<tr><td style="font-weight:600;color:#f0f6fc">{z}</td>'
            f'<td style="color:#94a3b8">{cities_str}</td>'
            f'<td style="color:#60a5fa;font-weight:600;text-align:right">{d["count"]:,}</td>'
            f'<td style="color:#94a3b8;text-align:right">{d["sqft"]:,}</td>'
            f'<td style="width:80px"><div style="background:#1e293b;border-radius:4px;overflow:hidden;height:6px">'
            f'<div style="height:100%;background:linear-gradient(90deg,#3b82f6,#60a5fa);width:{bar_w}%;border-radius:4px"></div>'
            f'</div></td></tr>'
        )

top_props_html = ""
for i, p in enumerate(top10_props_data):
    badge = '<span class="badge badge-land">LAND</span>' if p[11] == 'Parcel Land' else '<span class="badge badge-bldg">BLDG</span>'
    tenant_tag = f'<div style="font-size:10px;color:#818cf8;margin-top:1px">{p[12]}</div>' if p[12] else ''
    top_props_html += (
        f'<div style="display:flex;align-items:center;gap:12px;padding:10px 0;border-bottom:1px solid #1e293b22">'
        f'<span style="color:#475569;font-size:12px;font-weight:700;width:22px">#{i+1}</span>'
        f'<div style="flex:1;min-width:0"><div style="font-size:13px;font-weight:600;color:#f0f6fc;white-space:nowrap;overflow:hidden;text-overflow:ellipsis">{p[1]}</div>'
        f'<div style="font-size:11px;color:#94a3b8;margin-top:2px">{p[2]}, {p[3]}</div>{tenant_tag}</div>'
        f'<div style="text-align:right;flex-shrink:0">{badge}'
        f'<div style="font-size:14px;font-weight:700;color:#60a5fa;margin-top:2px">{p[5]:,} SF</div></div></div>'
    )

# ── Build HTML ──────────────────────────────────────────────

html = f"""<!DOCTYPE html>
<html lang="en">
<head>
<meta charset="UTF-8">
<meta name="viewport" content="width=device-width, initial-scale=1.0">
<title>Warehouse Intel - Industrial &amp; Warehouse Parcels</title>
<script src="https://cdn.jsdelivr.net/npm/chart.js@4.4.7/dist/chart.umd.min.js"></script>
<script src="https://unpkg.com/leaflet@1.9.4/dist/leaflet.js"></script>
<link rel="stylesheet" href="https://unpkg.com/leaflet@1.9.4/dist/leaflet.css"/>
<style>
*{{margin:0;padding:0;box-sizing:border-box}}
body{{font-family:'Segoe UI',system-ui,-apple-system,sans-serif;background:#0a0e14;color:#c9d1d9;display:flex;height:100vh;overflow:hidden}}

/* ── Sidebar ── */
.sidebar{{width:220px;background:#111827;border-right:1px solid #1e293b;display:flex;flex-direction:column;flex-shrink:0}}
.sidebar-brand{{padding:20px 20px 16px;border-bottom:1px solid #1e293b;display:flex;align-items:center;gap:12px}}
.brand-icon{{width:36px;height:36px;background:linear-gradient(135deg,#3b82f6,#6366f1);border-radius:8px;display:flex;align-items:center;justify-content:center;font-weight:800;font-size:14px;color:#fff}}
.brand-text h2{{font-size:15px;color:#f0f6fc;font-weight:700;letter-spacing:-.3px}}
.brand-text p{{font-size:10px;color:#64748b;margin-top:1px}}
.nav{{flex:1;padding:12px 0;overflow-y:auto}}
.nav a{{display:flex;align-items:center;gap:10px;padding:10px 20px;color:#94a3b8;font-size:13px;font-weight:500;text-decoration:none;transition:all .15s;border-left:3px solid transparent;cursor:pointer}}
.nav a:hover{{background:#1e293b44;color:#e2e8f0}}
.nav a.active{{background:#1e293b88;color:#60a5fa;border-left-color:#3b82f6;font-weight:600}}
.nav a .icon{{font-size:16px;width:20px;text-align:center}}

/* ── Main Content ── */
.main{{flex:1;overflow-y:auto;display:flex;flex-direction:column}}
.page-header{{padding:20px 32px 16px;border-bottom:1px solid #1e293b;background:#0d1117}}
.page-header h1{{font-size:20px;font-weight:700;color:#f0f6fc}}
.page{{display:none;flex:1;overflow-y:auto;padding:0}}
.page.active{{display:block}}

/* ── Stats Cards ── */
.stats-row{{display:grid;grid-template-columns:repeat(5,1fr);gap:14px;padding:20px 32px}}
.stat-card{{background:#111827;border:1px solid #1e293b;border-radius:10px;padding:16px 18px}}
.stat-card .label{{font-size:10px;color:#64748b;text-transform:uppercase;letter-spacing:1px;margin-bottom:4px}}
.stat-card .value{{font-size:24px;font-weight:700;color:#60a5fa}}
.stat-card .sub{{font-size:10px;color:#475569;margin-top:3px}}

/* ── Charts Grid ── */
.charts-grid{{display:grid;grid-template-columns:1fr 1fr;gap:14px;padding:8px 32px 20px}}
.card{{background:#111827;border:1px solid #1e293b;border-radius:10px;padding:18px}}
.card h3{{font-size:12px;font-weight:600;color:#94a3b8;margin-bottom:12px;text-transform:uppercase;letter-spacing:.5px}}
.full-width{{grid-column:1/-1}}
.chart-container{{position:relative;width:100%}}
.chart-container.bar{{height:300px}}
.chart-container.pie{{height:320px}}

/* ── Search & Filters ── */
.toolbar{{display:flex;align-items:center;gap:12px;padding:16px 32px;border-bottom:1px solid #1e293b;background:#0d1117;flex-wrap:wrap}}
.search-input{{flex:1;min-width:250px;background:#111827;border:1px solid #1e293b;color:#f0f6fc;padding:10px 16px 10px 38px;border-radius:8px;font-size:14px;outline:none;transition:border-color .2s;background-image:url("data:image/svg+xml,%3Csvg xmlns='http://www.w3.org/2000/svg' width='16' height='16' fill='%2364748b' viewBox='0 0 16 16'%3E%3Cpath d='M11.742 10.344a6.5 6.5 0 10-1.397 1.398h-.001l3.85 3.85a1 1 0 001.415-1.414l-3.85-3.85zm-5.242.656a5 5 0 110-10 5 5 0 010 10z'/%3E%3C/svg%3E");background-repeat:no-repeat;background-position:12px center}}
.search-input:focus{{border-color:#3b82f6}}
.search-input::placeholder{{color:#374151}}
.btn{{padding:9px 18px;border-radius:8px;font-size:13px;font-weight:600;cursor:pointer;border:none;transition:all .15s;display:flex;align-items:center;gap:6px}}
.btn-primary{{background:#3b82f6;color:#fff}}.btn-primary:hover{{background:#2563eb}}
.btn-secondary{{background:#1e293b;color:#94a3b8}}.btn-secondary:hover{{background:#334155;color:#e2e8f0}}
.btn-filter{{background:#1e293b;color:#94a3b8;border:1px solid #334155}}.btn-filter:hover,.btn-filter.open{{background:#334155;color:#e2e8f0;border-color:#475569}}
.filter-panel{{display:none;padding:16px 32px;background:#111827;border-bottom:1px solid #1e293b}}
.filter-panel.open{{display:grid;grid-template-columns:repeat(4,1fr);gap:12px}}
.filter-group label{{display:block;font-size:10px;color:#64748b;text-transform:uppercase;letter-spacing:.5px;margin-bottom:4px}}
.filter-group select,.filter-group input{{width:100%;background:#0d1117;border:1px solid #1e293b;color:#e2e8f0;padding:8px 10px;border-radius:6px;font-size:13px;outline:none}}
.filter-group select:focus,.filter-group input:focus{{border-color:#3b82f6}}
.results-info{{padding:8px 32px;font-size:12px;color:#64748b;display:flex;justify-content:space-between;align-items:center;border-bottom:1px solid #1e293b11}}

/* ── Property Cards ── */
.prop-list{{padding:8px 32px 20px}}
.prop-card{{background:#111827;border:1px solid #1e293b;border-radius:10px;padding:16px 20px;margin-bottom:10px;display:flex;align-items:center;justify-content:space-between;transition:all .15s;cursor:default}}
.prop-card:hover{{border-color:#334155;background:#151d2e}}
.prop-card .prop-name{{font-size:15px;font-weight:600;color:#f0f6fc}}
.prop-card .prop-addr{{font-size:12px;color:#94a3b8;margin-top:2px}}
.prop-card .prop-stats{{display:flex;gap:16px;margin-top:6px;font-size:12px;color:#64748b}}
.prop-card .prop-stats span{{display:flex;align-items:center;gap:4px}}
.prop-card .prop-right{{display:flex;align-items:center;gap:16px}}
.star-btn{{background:none;border:none;font-size:20px;cursor:pointer;color:#334155;transition:color .15s;padding:4px}}
.star-btn:hover{{color:#fbbf24}}.star-btn.saved{{color:#fbbf24}}
.badge{{display:inline-block;padding:2px 8px;border-radius:4px;font-size:10px;font-weight:700;letter-spacing:.5px}}
.badge-bldg{{background:#1e3a5f;color:#60a5fa;border:1px solid #2563eb44}}
.badge-land{{background:#3b2f1a;color:#fbbf24;border:1px solid #d9770644}}
.badge-county{{background:#1a2e1a;color:#34d399;border:1px solid #22c55e44;margin-left:6px}}
.badge-tenant{{background:#1a1e2e;color:#818cf8;border:1px solid #6366f144}}

/* ── Pagination ── */
.pagination{{display:flex;justify-content:center;align-items:center;gap:8px;padding:16px 32px;border-top:1px solid #1e293b}}
.pagination button{{background:#1e293b;color:#94a3b8;border:none;padding:7px 14px;border-radius:6px;font-size:12px;cursor:pointer;transition:all .15s}}
.pagination button:hover{{background:#334155;color:#e2e8f0}}
.pagination button.active{{background:#3b82f6;color:#fff}}
.pagination button:disabled{{opacity:.3;cursor:not-allowed}}
.page-info{{font-size:12px;color:#64748b}}

/* ── Sort Chips ── */
.sort-chips{{display:flex;gap:6px;padding:0 32px 8px}}
.sort-chip{{background:#1e293b;color:#94a3b8;padding:5px 14px;border-radius:16px;font-size:11px;cursor:pointer;border:1px solid transparent;transition:all .15s;font-weight:600}}
.sort-chip:hover{{background:#334155;color:#e2e8f0}}
.sort-chip.active{{background:#3b82f6;color:#fff;border-color:#60a5fa}}

/* ── Zip Code Cards ── */
.zip-card{{background:#111827;border:1px solid #1e293b;border-radius:10px;padding:16px 20px;margin-bottom:10px;cursor:pointer;transition:all .15s}}
.zip-card:hover{{border-color:#334155}}
.zip-card .zip-top{{display:flex;align-items:center;gap:12px}}
.zip-card .zip-icon{{width:36px;height:36px;background:#1e293b;border-radius:8px;display:flex;align-items:center;justify-content:center;color:#64748b;font-size:14px}}
.zip-card .zip-code{{font-size:16px;font-weight:700;color:#f0f6fc}}
.zip-card .zip-city{{font-size:12px;color:#94a3b8;margin-left:6px}}
.zip-card .zip-stats{{display:flex;gap:16px;margin-top:8px;font-size:12px;color:#64748b}}
.zip-card .zip-expand{{float:right;color:#334155;font-size:18px;transition:transform .2s}}
.zip-card.expanded .zip-expand{{transform:rotate(180deg)}}
.zip-detail{{display:none;margin-top:12px;padding-top:12px;border-top:1px solid #1e293b}}
.zip-card.expanded .zip-detail{{display:block}}

/* ── Bulk ZIPs ── */
.bulk-area{{padding:20px 32px}}
.bulk-area textarea{{width:100%;background:#111827;border:1px solid #1e293b;color:#e2e8f0;padding:14px;border-radius:8px;font-size:14px;font-family:monospace;min-height:140px;resize:vertical;outline:none}}
.bulk-area textarea:focus{{border-color:#3b82f6}}
.bulk-area textarea::placeholder{{color:#374151}}
.bulk-area .help{{font-size:12px;color:#64748b;margin-bottom:8px}}

/* ── Map ── */
#mapFull{{height:calc(100vh - 120px);border-radius:0}}
.legend-row{{display:flex;gap:14px;padding:8px 32px;flex-wrap:wrap}}
.legend-item{{display:flex;align-items:center;gap:5px;font-size:11px;color:#64748b}}
.legend-dot{{width:9px;height:9px;border-radius:50%}}

/* ── Empty State ── */
.empty-state{{display:flex;flex-direction:column;align-items:center;justify-content:center;padding:80px 20px;color:#475569}}
.empty-state .icon{{font-size:48px;margin-bottom:16px;opacity:.4}}
.empty-state h3{{font-size:16px;color:#94a3b8;margin-bottom:6px}}
.empty-state p{{font-size:13px}}

/* ── Responsive ── */
.size-badge{{display:inline-block;padding:1px 5px;border-radius:3px;font-size:9px;font-weight:700;letter-spacing:.5px;margin-right:4px;vertical-align:middle}}
.size-badge.bldg{{background:#1e3a5f;color:#60a5fa;border:1px solid #2563eb44}}
.size-badge.land{{background:#3b2f1a;color:#fbbf24;border:1px solid #d9770644}}
.county-stat{{display:flex;gap:10px;margin-top:4px}}
.county-stat span{{font-size:10px;display:flex;align-items:center;gap:4px}}

/* ── Enhanced Dashboard ── */
.dash-section{{padding:20px 32px}}
.dash-hero{{margin-bottom:20px}}
.dash-hero h2{{font-size:22px;font-weight:700;color:#f0f6fc;margin-bottom:4px}}
.dash-hero p{{font-size:13px;color:#64748b}}
.kpi-row{{display:grid;grid-template-columns:repeat(5,1fr);gap:14px;margin-bottom:16px}}
.kpi-card{{background:#111827;border:1px solid #1e293b;border-radius:12px;padding:18px 20px;position:relative;overflow:hidden;transition:transform .15s,border-color .15s}}
.kpi-card:hover{{transform:translateY(-2px);border-color:#334155}}
.kpi-card::before{{content:'';position:absolute;left:0;top:0;bottom:0;width:4px;border-radius:12px 0 0 12px}}
.kpi-card:nth-child(1)::before{{background:linear-gradient(180deg,#3b82f6,#6366f1)}}
.kpi-card:nth-child(2)::before{{background:linear-gradient(180deg,#34d399,#059669)}}
.kpi-card:nth-child(3)::before{{background:linear-gradient(180deg,#fbbf24,#d97706)}}
.kpi-card:nth-child(4)::before{{background:linear-gradient(180deg,#f87171,#dc2626)}}
.kpi-card:nth-child(5)::before{{background:linear-gradient(180deg,#a78bfa,#7c3aed)}}
.kpi-icon{{width:40px;height:40px;border-radius:10px;display:flex;align-items:center;justify-content:center;font-size:18px;margin-bottom:10px}}
.kpi-card:nth-child(1) .kpi-icon{{background:#3b82f618;color:#60a5fa}}
.kpi-card:nth-child(2) .kpi-icon{{background:#34d39918;color:#34d399}}
.kpi-card:nth-child(3) .kpi-icon{{background:#fbbf2418;color:#fbbf24}}
.kpi-card:nth-child(4) .kpi-icon{{background:#f8717118;color:#f87171}}
.kpi-card:nth-child(5) .kpi-icon{{background:#a78bfa18;color:#a78bfa}}
.kpi-label{{font-size:10px;color:#64748b;text-transform:uppercase;letter-spacing:1px;margin-bottom:6px;font-weight:600}}
.kpi-value{{font-size:28px;font-weight:800;color:#f0f6fc;line-height:1.1}}
.kpi-sub{{font-size:11px;color:#475569;margin-top:5px;display:flex;align-items:center;gap:4px}}
.kpi-sub .up{{color:#34d399}}
.kpi-sub .tag{{background:#1e293b;padding:1px 6px;border-radius:3px;font-size:9px;font-weight:700;color:#94a3b8}}
.dash-grid2{{display:grid;grid-template-columns:1fr 1fr;gap:14px;margin-bottom:16px}}
.dash-card{{background:#111827;border:1px solid #1e293b;border-radius:12px;padding:20px;overflow:hidden}}
.dash-card h3{{font-size:12px;font-weight:600;color:#94a3b8;margin-bottom:14px;text-transform:uppercase;letter-spacing:.5px;display:flex;align-items:center;gap:8px}}
.dash-card h3 .hdr-badge{{background:#3b82f618;color:#60a5fa;padding:2px 8px;border-radius:4px;font-size:10px;letter-spacing:0;text-transform:none;font-weight:700}}
.county-grid{{display:grid;grid-template-columns:1fr 1fr;gap:24px}}
.county-col h4{{font-size:15px;font-weight:700;margin-bottom:14px;display:flex;align-items:center;gap:8px}}
.county-col.la h4{{color:#60a5fa}}
.county-col.rv h4{{color:#34d399}}
.county-col .c-dot{{width:10px;height:10px;border-radius:50%;display:inline-block}}
.county-col.la .c-dot{{background:#3b82f6}}
.county-col.rv .c-dot{{background:#34d399}}
.c-row{{display:flex;justify-content:space-between;align-items:center;padding:8px 0;border-bottom:1px solid #1e293b33}}
.c-row .c-label{{font-size:12px;color:#64748b}}
.c-row .c-val{{font-size:14px;font-weight:700;color:#f0f6fc}}
.c-bar{{height:5px;background:#1e293b;border-radius:3px;margin-top:6px;overflow:hidden}}
.c-bar div{{height:100%;border-radius:3px}}
.c-bar .la-fill{{background:linear-gradient(90deg,#3b82f6,#60a5fa)}}
.c-bar .rv-fill{{background:linear-gradient(90deg,#059669,#34d399)}}
.mini-table{{width:100%;border-collapse:collapse}}
.mini-table th{{text-align:left;font-size:10px;color:#475569;text-transform:uppercase;letter-spacing:.5px;padding:8px;border-bottom:1px solid #1e293b;font-weight:600}}
.mini-table td{{padding:8px;font-size:12px;border-bottom:1px solid #1e293b22}}
.dash-full{{grid-column:1/-1}}
</style>
</head>
<body>

<!-- Sidebar -->
<div class="sidebar">
<div class="sidebar-brand">
<div class="brand-icon">WI</div>
<div class="brand-text"><h2>Warehouse Intel</h2><p>LA &amp; Riverside Counties</p></div>
</div>
<div class="nav" id="nav">
<a data-page="dashboard" class="active"><span class="icon">&#9632;</span> Dashboard</a>
<a data-page="properties"><span class="icon">&#9881;</span> Properties</a>
<a data-page="zipcodes"><span class="icon">&#9737;</span> Zip Codes</a>
<a data-page="bulkzips"><span class="icon">&#9776;</span> Bulk ZIPs</a>
<a data-page="tenants"><span class="icon">&#9733;</span> Tenants</a>
<a data-page="map"><span class="icon">&#9673;</span> Map</a>
<a data-page="saved"><span class="icon">&#9734;</span> Saved</a>
</div>
</div>

<!-- Main Content -->
<div class="main">
<div class="page-header">
<h1 id="pageTitle">Dashboard</h1>
</div>

<!-- ═══════ DASHBOARD PAGE ═══════ -->
<div class="page active" id="pg-dashboard">
<div class="dash-section">

<div class="dash-hero">
<h2>Industrial &amp; Warehouse Overview</h2>
<p>Real-time intelligence across LA County &amp; Riverside County industrial parcels</p>
</div>

<div class="kpi-row">
<div class="kpi-card">
<div class="kpi-icon">&#9632;</div>
<div class="kpi-label">Total Parcels</div>
<div class="kpi-value">{total_parcels:,}</div>
<div class="kpi-sub"><span class="tag">LA {la_count:,}</span> <span class="tag">RV {rv_count:,}</span></div>
</div>
<div class="kpi-card">
<div class="kpi-icon">&#9650;</div>
<div class="kpi-label">Average Sq Ft</div>
<div class="kpi-value">{avg_sqft:,}</div>
<div class="kpi-sub">Median: {median_sqft:,} SF</div>
</div>
<div class="kpi-card">
<div class="kpi-icon">&#9733;</div>
<div class="kpi-label">Max Property SF</div>
<div class="kpi-value">{max_sqft:,}</div>
<div class="kpi-sub"><span class="up">&#9650;</span> Largest in dataset</div>
</div>
<div class="kpi-card">
<div class="kpi-icon">&#9737;</div>
<div class="kpi-label">Zip Codes</div>
<div class="kpi-value">{len(all_zips)}</div>
<div class="kpi-sub">{len(city_counts)} cities covered</div>
</div>
<div class="kpi-card">
<div class="kpi-icon">&#9881;</div>
<div class="kpi-label">Known Tenants</div>
<div class="kpi-value">{tenant_count}</div>
<div class="kpi-sub"><span class="tag">BLDG {bldg_count:,}</span> <span class="tag">LAND {land_count:,}</span></div>
</div>
</div>

<div class="dash-grid2">
<div class="dash-card">
<h3>County Comparison <span class="hdr-badge">2 Counties</span></h3>
<div class="county-grid">
<div class="county-col la">
<h4><span class="c-dot"></span> Los Angeles</h4>
<div class="c-row"><span class="c-label">Parcels</span><span class="c-val">{la_count:,}</span></div>
<div class="c-bar"><div class="la-fill" style="width:{la_pct}%"></div></div>
<div class="c-row"><span class="c-label">Avg SF</span><span class="c-val">{la_avg:,}</span></div>
<div class="c-row"><span class="c-label">Median SF</span><span class="c-val">{la_median:,}</span></div>
<div class="c-row"><span class="c-label">Max SF</span><span class="c-val">{la_max:,}</span></div>
</div>
<div class="county-col rv">
<h4><span class="c-dot"></span> Riverside</h4>
<div class="c-row"><span class="c-label">Parcels</span><span class="c-val">{rv_count:,}</span></div>
<div class="c-bar"><div class="rv-fill" style="width:{rv_pct}%"></div></div>
<div class="c-row"><span class="c-label">Avg SF</span><span class="c-val">{rv_avg:,}</span></div>
<div class="c-row"><span class="c-label">Median SF</span><span class="c-val">{rv_median:,}</span></div>
<div class="c-row"><span class="c-label">Max SF</span><span class="c-val">{rv_max:,}</span></div>
</div>
</div>
</div>
<div class="dash-card">
<h3>Size Distribution <span class="hdr-badge">By SF Range</span></h3>
<div class="chart-container pie"><canvas id="sqftChart"></canvas></div>
</div>
</div>

<div class="dash-grid2">
<div class="dash-card">
<h3>Parcels by Use Type <span class="hdr-badge">Top 10</span></h3>
<div class="chart-container bar"><canvas id="useChart"></canvas></div>
</div>
<div class="dash-card">
<h3>Top 20 Cities <span class="hdr-badge">By Count</span></h3>
<div class="chart-container bar"><canvas id="cityChart"></canvas></div>
</div>
</div>

<div class="dash-grid2">
<div class="dash-card">
<h3>Top Zip Codes <span class="hdr-badge">By Parcel Count</span></h3>
<table class="mini-table">
<tr><th>ZIP</th><th>Cities</th><th style="text-align:right">Parcels</th><th style="text-align:right">Total SF</th><th></th></tr>
{top_zips_html}
</table>
</div>
<div class="dash-card">
<h3>Largest Properties <span class="hdr-badge">Top 10</span></h3>
{top_props_html}
</div>
</div>

<div class="dash-grid2">
<div class="dash-card dash-full">
<h3>Use Type by Total Sq Ft <span class="hdr-badge">Volume Analysis</span></h3>
<div class="chart-container bar"><canvas id="useBarChart"></canvas></div>
</div>
</div>

</div>
</div>

<!-- ═══════ PROPERTIES PAGE ═══════ -->
<div class="page" id="pg-properties">
<div class="toolbar">
<input type="text" class="search-input" id="propSearch" placeholder="Search properties by address, city, parcel ID, or tenant..."/>
<button class="btn btn-filter" id="filterToggle" onclick="toggleFilters()">&#9776; Filters</button>
<button class="btn btn-secondary" onclick="exportCSV()">&#8681; Export CSV</button>
</div>
<div class="filter-panel" id="filterPanel">
<div class="filter-group"><label>County</label><select id="fCounty"><option value="">All</option><option value="Los Angeles">Los Angeles</option><option value="Riverside">Riverside</option></select></div>
<div class="filter-group"><label>Use Type</label><select id="fUse"><option value="">All</option></select></div>
<div class="filter-group"><label>City</label><select id="fCity"><option value="">All</option></select></div>
<div class="filter-group"><label>Size Type</label><select id="fSizeType"><option value="">All</option><option value="Building">Building (BLDG)</option><option value="Parcel Land">Parcel Land (LAND)</option></select></div>
<div class="filter-group"><label>Min Sq Ft</label><input type="number" id="fMinSF" placeholder="50,000"/></div>
<div class="filter-group"><label>Max Sq Ft</label><input type="number" id="fMaxSF" placeholder="5,000,000"/></div>
<div class="filter-group"><label>Min Value</label><input type="number" id="fMinVal" placeholder="$0"/></div>
<div class="filter-group"><label>Max Value</label><input type="number" id="fMaxVal" placeholder="$100M"/></div>
</div>
<div class="results-info" id="propResultsInfo"><span></span><span></span></div>
<div class="prop-list" id="propList"></div>
<div class="pagination" id="propPagination"></div>
</div>

<!-- ═══════ ZIP CODES PAGE ═══════ -->
<div class="page" id="pg-zipcodes">
<div class="toolbar">
<input type="text" class="search-input" id="zipSearch" placeholder="Search by ZIP or city (comma-separate for multiple)..."/>
<select id="zipMarket" style="background:#111827;border:1px solid #1e293b;color:#e2e8f0;padding:9px 12px;border-radius:8px;font-size:13px"><option value="">All Counties</option><option value="Los Angeles">Los Angeles</option><option value="Riverside">Riverside</option></select>
<button class="btn btn-secondary" onclick="exportZipCSV()">&#8681; Export CSV</button>
</div>
<div class="sort-chips" id="zipSortChips">
<span class="sort-chip active" data-sort="count">Parcels</span>
<span class="sort-chip" data-sort="sqft">Total Sq Ft</span>
<span class="sort-chip" data-sort="avg">Avg Sq Ft</span>
<span class="sort-chip" data-sort="val">Total Value</span>
<span class="sort-chip" data-sort="zip">ZIP</span>
</div>
<div class="results-info" id="zipResultsInfo"><span></span></div>
<div class="prop-list" id="zipList"></div>
</div>

<!-- ═══════ BULK ZIPS PAGE ═══════ -->
<div class="page" id="pg-bulkzips">
<div class="bulk-area">
<div class="card">
<h3>Bulk ZIP Code Search</h3>
<p class="help">Paste or type ZIP codes (comma, space, or newline separated)</p>
<textarea id="bulkInput" placeholder="90058, 90023, 91761&#10;92507&#10;91752 92880"></textarea>
<div style="margin-top:12px"><button class="btn btn-primary" onclick="searchBulkZips()">&#128269; Search ZIPs</button> <button class="btn btn-secondary" onclick="exportBulkCSV()">&#8681; Export CSV</button></div>
</div>
</div>
<div class="results-info" id="bulkResultsInfo" style="display:none"><span></span></div>
<div class="prop-list" id="bulkList"></div>
</div>

<!-- ═══════ TENANTS PAGE ═══════ -->
<div class="page" id="pg-tenants">
<div class="toolbar">
<input type="text" class="search-input" id="tenantSearch" placeholder="Search tenant / business names..."/>
<button class="btn btn-secondary" onclick="exportTenantCSV()">&#8681; Export CSV</button>
</div>
<div class="results-info" id="tenantResultsInfo"><span></span></div>
<div class="prop-list" id="tenantList"></div>
</div>

<!-- ═══════ MAP PAGE ═══════ -->
<div class="page" id="pg-map">
<div class="legend-row">
<div class="legend-item"><div class="legend-dot" style="background:#f87171"></div> Warehousing</div>
<div class="legend-item"><div class="legend-dot" style="background:#34d399"></div> Light Industrial/Mfg</div>
<div class="legend-item"><div class="legend-dot" style="background:#fbbf24"></div> Heavy Mfg</div>
<div class="legend-item"><div class="legend-dot" style="background:#a78bfa"></div> Food Processing</div>
<div class="legend-item"><div class="legend-dot" style="background:#f472b6"></div> Other Industrial</div>
</div>
<div id="mapFull"></div>
</div>

<!-- ═══════ SAVED PAGE ═══════ -->
<div class="page" id="pg-saved">
<div class="toolbar">
<span class="results-info" id="savedCount" style="padding:0;border:none">0 saved properties</span>
<button class="btn btn-secondary" onclick="exportSavedCSV()">&#8681; Export CSV</button>
</div>
<div class="prop-list" id="savedList"></div>
</div>

</div><!-- /main -->

<script>
var P=""" + parcels_json + """;
var ZD=""" + zip_data_json + """;
var CITIES=""" + cities_json + """;
var USES=""" + uses_json + """;

// ── State ──
var saved=JSON.parse(localStorage.getItem('wi_saved')||'{}');
var propPage=0,propPerPage=50,propFiltered=P;
var mapObj=null,mapLayer=null,mapReady=false;

// ── Populate filter dropdowns ──
(function(){
var uSel=document.getElementById('fUse');
USES.forEach(function(u){var o=document.createElement('option');o.value=u;o.textContent=u;uSel.appendChild(o);});
var cSel=document.getElementById('fCity');
CITIES.forEach(function(c){var o=document.createElement('option');o.value=c;o.textContent=c;cSel.appendChild(o);});
})();

// ── Navigation ──
var pages={dashboard:'Dashboard',properties:'Properties',zipcodes:'Zip Codes',bulkzips:'Bulk ZIP Codes',tenants:'Tenants',map:'Map',saved:'Saved Properties'};
function navigate(pg){
document.querySelectorAll('.page').forEach(function(el){el.classList.remove('active');});
document.querySelectorAll('.nav a').forEach(function(el){el.classList.remove('active');});
document.getElementById('pg-'+pg).classList.add('active');
document.querySelector('.nav a[data-page="'+pg+'"]').classList.add('active');
document.getElementById('pageTitle').textContent=pages[pg]||pg;
if(pg==='properties')renderProperties();
if(pg==='zipcodes')renderZipCodes();
if(pg==='tenants')renderTenants();
if(pg==='saved')renderSaved();
if(pg==='map')initMap();
}
document.querySelectorAll('.nav a').forEach(function(a){
a.addEventListener('click',function(){navigate(this.dataset.page);});
});

// ── Properties ──
function getFilteredProps(){
var q=document.getElementById('propSearch').value.toLowerCase().trim();
var fc=document.getElementById('fCounty').value;
var fu=document.getElementById('fUse').value;
var fci=document.getElementById('fCity').value;
var fst=document.getElementById('fSizeType').value;
var minSF=parseInt(document.getElementById('fMinSF').value)||0;
var maxSF=parseInt(document.getElementById('fMaxSF').value)||Infinity;
var minVal=parseInt(document.getElementById('fMinVal').value)||0;
var maxVal=parseInt(document.getElementById('fMaxVal').value)||Infinity;
return P.filter(function(p){
if(q&&!(p[0].toLowerCase().indexOf(q)>=0||p[1].toLowerCase().indexOf(q)>=0||p[2].toLowerCase().indexOf(q)>=0||p[3].indexOf(q)>=0||(p[12]&&p[12].toLowerCase().indexOf(q)>=0)||p[4].toLowerCase().indexOf(q)>=0))return false;
if(fc&&p[10]!==fc)return false;
if(fu&&p[4]!==fu)return false;
if(fci&&p[2]!==fci)return false;
if(fst&&p[11]!==fst)return false;
if(p[5]<minSF||p[5]>maxSF)return false;
if(p[7]<minVal||p[7]>maxVal)return false;
return true;
});
}
function renderProperties(){
propFiltered=getFilteredProps();
propFiltered.sort(function(a,b){return b[5]-a[5];});
var total=propFiltered.length;
var totalPages=Math.ceil(total/propPerPage);
if(propPage>=totalPages)propPage=Math.max(0,totalPages-1);
var start=propPage*propPerPage;
var slice=propFiltered.slice(start,start+propPerPage);
var info=document.getElementById('propResultsInfo');
info.innerHTML='<span>'+total.toLocaleString()+' properties found</span><span>'+(propPage+1)+' / '+Math.max(1,totalPages)+'</span>';
var h='';
slice.forEach(function(p){
var isSaved=saved[p[0]]?true:false;
var sizeB=p[11]==='Parcel Land'?'<span class="badge badge-land">LAND</span>':'<span class="badge badge-bldg">BLDG</span>';
var tenant=p[12]?'<span class="badge badge-tenant">'+p[12]+'</span>':'';
h+='<div class="prop-card">';
h+='<div><div class="prop-name">'+p[1]+' '+tenant+'</div>';
h+='<div class="prop-addr">'+p[2]+', '+p[3]+' &bull; Parcel: '+p[0]+'</div>';
h+='<div class="prop-stats">'+sizeB+' <span>'+p[5].toLocaleString()+' SF</span><span>'+p[4]+'</span><span>$'+(p[7]?p[7].toLocaleString():'-')+'</span><span>'+(p[6]||'—')+'</span><span class="badge badge-county">'+p[10]+'</span></div>';
h+='</div>';
h+='<div class="prop-right"><button class="star-btn'+(isSaved?' saved':'')+'" onclick="toggleSave(\\x27'+p[0]+'\\x27,this)">&#9733;</button></div>';
h+='</div>';
});
if(!slice.length)h='<div class="empty-state"><div class="icon">&#128269;</div><h3>No properties match</h3><p>Try adjusting your search or filters</p></div>';
document.getElementById('propList').innerHTML=h;
renderPropPagination(totalPages);
}
function renderPropPagination(totalPages){
var pg=document.getElementById('propPagination');
if(totalPages<=1){pg.innerHTML='';return;}
var h='<button '+(propPage<=0?'disabled':'')+' onclick="propPage=0;renderProperties()">&#171;</button>';
h+='<button '+(propPage<=0?'disabled':'')+' onclick="propPage--;renderProperties()">&#8249;</button>';
var start=Math.max(0,propPage-2),end=Math.min(totalPages,start+5);
for(var i=start;i<end;i++){
h+='<button class="'+(i===propPage?'active':'')+'" onclick="propPage='+i+';renderProperties()">'+(i+1)+'</button>';
}
h+='<button '+(propPage>=totalPages-1?'disabled':'')+' onclick="propPage++;renderProperties()">&#8250;</button>';
h+='<button '+(propPage>=totalPages-1?'disabled':'')+' onclick="propPage=totalPages-1;renderProperties()">&#187;</button>';
pg.innerHTML=h;
}
function toggleFilters(){
var p=document.getElementById('filterPanel');
var b=document.getElementById('filterToggle');
p.classList.toggle('open');b.classList.toggle('open');
}
// Live search & filter triggers
['propSearch'].forEach(function(id){document.getElementById(id).addEventListener('input',function(){propPage=0;renderProperties();});});
['fCounty','fUse','fCity','fSizeType'].forEach(function(id){document.getElementById(id).addEventListener('change',function(){propPage=0;renderProperties();});});
['fMinSF','fMaxSF','fMinVal','fMaxVal'].forEach(function(id){document.getElementById(id).addEventListener('input',function(){propPage=0;renderProperties();});});

// ── Export CSV ──
function exportCSV(){
var data=getFilteredProps();
var csv='Parcel ID,Address,City,Zip,Use Type,Sq Ft,Year Built,Total Value,County,Size Type,Tenant\\n';
data.forEach(function(p){
csv+='"'+p[0]+'","'+p[1]+'","'+p[2]+'","'+p[3]+'","'+p[4]+'",'+p[5]+','+(p[6]||'')+','+(p[7]||'')+',"'+p[10]+'","'+p[11]+'","'+(p[12]||'')+'"\\n';
});
var blob=new Blob([csv],{type:'text/csv'});
var a=document.createElement('a');a.href=URL.createObjectURL(blob);a.download='warehouse_intel_export.csv';a.click();
}
function exportSavedCSV(){
var ids=Object.keys(saved);
var data=P.filter(function(p){return saved[p[0]];});
var csv='Parcel ID,Address,City,Zip,Use Type,Sq Ft,Year Built,Total Value,County,Size Type,Tenant\\n';
data.forEach(function(p){
csv+='"'+p[0]+'","'+p[1]+'","'+p[2]+'","'+p[3]+'","'+p[4]+'",'+p[5]+','+(p[6]||'')+','+(p[7]||'')+',"'+p[10]+'","'+p[11]+'","'+(p[12]||'')+'"\\n';
});
var blob=new Blob([csv],{type:'text/csv'});
var a=document.createElement('a');a.href=URL.createObjectURL(blob);a.download='warehouse_intel_saved.csv';a.click();
}

// ── Export Tenants CSV ──
function exportTenantCSV(){
var q=document.getElementById('tenantSearch').value.toLowerCase().trim();
var tenants=P.filter(function(p){return p[12]&&p[12].length>0;});
if(q)tenants=tenants.filter(function(p){return p[12].toLowerCase().indexOf(q)>=0||p[1].toLowerCase().indexOf(q)>=0||p[2].toLowerCase().indexOf(q)>=0;});
var csv='Tenant,Parcel ID,Address,City,Zip,Use Type,Sq Ft,Year Built,Total Value,County,Size Type\\n';
tenants.forEach(function(p){csv+='"'+p[12]+'","'+p[0]+'","'+p[1]+'","'+p[2]+'","'+p[3]+'","'+p[4]+'",'+p[5]+','+(p[6]||'')+','+(p[7]||'')+',"'+p[10]+'","'+p[11]+'"\\n';});
var blob=new Blob([csv],{type:'text/csv'});
var a=document.createElement('a');a.href=URL.createObjectURL(blob);a.download='warehouse_intel_tenants.csv';a.click();
}
// ── Export Zip Codes CSV ──
function exportZipCSV(){
var q=document.getElementById('zipSearch').value.toLowerCase().trim();
var mc=document.getElementById('zipMarket').value;
var terms=q?q.split(/[,]+/).map(function(s){return s.trim();}).filter(Boolean):[];
var filtered=ZD.filter(function(z){
if(mc&&z[6]!==mc)return false;
if(terms.length){return terms.some(function(t){return z[0].indexOf(t)>=0||z[1].some(function(c){return c.toLowerCase().indexOf(t)>=0;});});}
return true;
});
var csv='ZIP,Cities,Parcel Count,Total Sq Ft,Avg Sq Ft,Total Value,County\\n';
filtered.forEach(function(z){csv+='"'+z[0]+'","'+z[1].join('; ')+'",'+z[2]+','+z[3]+','+z[4]+','+z[5]+',"'+z[6]+'"\\n';});
var blob=new Blob([csv],{type:'text/csv'});
var a=document.createElement('a');a.href=URL.createObjectURL(blob);a.download='warehouse_intel_zipcodes.csv';a.click();
}
// ── Export Bulk ZIPs CSV ──
function exportBulkCSV(){
var raw=document.getElementById('bulkInput').value;
var zips=raw.split(/[,\\s\\n]+/).map(function(s){return s.trim();}).filter(function(s){return /^\\d{5}$/.test(s);});
var zipSet={};zips.forEach(function(z){zipSet[z]=1;});
var data=P.filter(function(p){return zipSet[p[3]];});
data.sort(function(a,b){return b[5]-a[5];});
var csv='Parcel ID,Address,City,Zip,Use Type,Sq Ft,Year Built,Total Value,County,Size Type,Tenant\\n';
data.forEach(function(p){csv+='"'+p[0]+'","'+p[1]+'","'+p[2]+'","'+p[3]+'","'+p[4]+'",'+p[5]+','+(p[6]||'')+','+(p[7]||'')+',"'+p[10]+'","'+p[11]+'","'+(p[12]||'')+'"\\n';});
var blob=new Blob([csv],{type:'text/csv'});
var a=document.createElement('a');a.href=URL.createObjectURL(blob);a.download='warehouse_intel_bulk.csv';a.click();
}

// ── Save / Star ──
function toggleSave(pid,btn){
if(saved[pid]){delete saved[pid];btn.classList.remove('saved');}
else{saved[pid]=1;btn.classList.add('saved');}
localStorage.setItem('wi_saved',JSON.stringify(saved));
}
function renderSaved(){
var ids=Object.keys(saved);
document.getElementById('savedCount').textContent=ids.length+' saved properties';
var data=P.filter(function(p){return saved[p[0]];});
data.sort(function(a,b){return b[5]-a[5];});
var h='';
data.forEach(function(p){
var sizeB=p[11]==='Parcel Land'?'<span class="badge badge-land">LAND</span>':'<span class="badge badge-bldg">BLDG</span>';
var tenant=p[12]?'<span class="badge badge-tenant">'+p[12]+'</span>':'';
h+='<div class="prop-card">';
h+='<div><div class="prop-name">'+p[1]+' '+tenant+'</div>';
h+='<div class="prop-addr">'+p[2]+', '+p[3]+' &bull; Parcel: '+p[0]+'</div>';
h+='<div class="prop-stats">'+sizeB+' <span>'+p[5].toLocaleString()+' SF</span><span>'+p[4]+'</span><span>$'+(p[7]?p[7].toLocaleString():'-')+'</span><span class="badge badge-county">'+p[10]+'</span></div>';
h+='</div>';
h+='<div class="prop-right"><button class="star-btn saved" onclick="toggleSave(\\x27'+p[0]+'\\x27,this);renderSaved()">&#9733;</button></div>';
h+='</div>';
});
if(!data.length)h='<div class="empty-state"><div class="icon">&#9734;</div><h3>No saved properties yet</h3><p>Click the star icon on any property to save it</p></div>';
document.getElementById('savedList').innerHTML=h;
}

// ── Zip Codes ──
var zipSort='count';
function renderZipCodes(){
var q=document.getElementById('zipSearch').value.toLowerCase().trim();
var mc=document.getElementById('zipMarket').value;
var terms=q?q.split(/[,]+/).map(function(s){return s.trim();}).filter(Boolean):[];
var filtered=ZD.filter(function(z){
if(mc&&z[6]!==mc)return false;
if(terms.length){
return terms.some(function(t){return z[0].indexOf(t)>=0||z[1].some(function(c){return c.toLowerCase().indexOf(t)>=0;});});
}
return true;
});
var sortMap={count:2,sqft:3,avg:4,val:5,zip:0};
var si=sortMap[zipSort]||2;
filtered.sort(function(a,b){return si===0?a[0].localeCompare(b[0]):b[si]-a[si];});
document.getElementById('zipResultsInfo').innerHTML='<span>'+filtered.length+' zip codes</span>';
var h='';
filtered.forEach(function(z){
h+='<div class="zip-card" onclick="this.classList.toggle(\\x27expanded\\x27)">';
h+='<div class="zip-top"><div class="zip-icon">&#9737;</div><div><span class="zip-code">'+z[0]+'</span><span class="zip-city">'+z[1].join(', ')+'</span> <span class="badge badge-county">'+z[6]+'</span></div><span class="zip-expand" style="margin-left:auto">&#9660;</span></div>';
h+='<div class="zip-stats"><span>'+z[2]+' parcels</span><span>'+z[3].toLocaleString()+' total SF</span><span>'+z[4].toLocaleString()+' avg SF</span><span>$'+z[5].toLocaleString()+' total value</span></div>';
h+='<div class="zip-detail"><div style="font-size:12px;color:#94a3b8;margin-bottom:8px">Properties in '+z[0]+':</div>';
h+='<div id="zipdet-'+z[0]+'"></div></div>';
h+='</div>';
});
document.getElementById('zipList').innerHTML=h;
// Lazy load details
filtered.forEach(function(z){
var det=document.getElementById('zipdet-'+z[0]);
if(!det)return;
var props=P.filter(function(p){return p[3]===z[0];}).slice(0,10);
var dh='';
props.forEach(function(p){
var sizeB=p[11]==='Parcel Land'?'<span class="badge badge-land">LAND</span>':'<span class="badge badge-bldg">BLDG</span>';
dh+='<div style="padding:6px 0;border-bottom:1px solid #1e293b;font-size:12px">'+sizeB+' '+p[1]+' &mdash; '+p[5].toLocaleString()+' SF'+(p[12]?' &bull; <span style="color:#818cf8">'+p[12]+'</span>':'')+'</div>';
});
if(P.filter(function(p){return p[3]===z[0];}).length>10)dh+='<div style="padding:6px 0;font-size:11px;color:#64748b">...and more</div>';
det.innerHTML=dh;
});
}
document.getElementById('zipSearch').addEventListener('input',renderZipCodes);
document.getElementById('zipMarket').addEventListener('change',renderZipCodes);
document.querySelectorAll('#zipSortChips .sort-chip').forEach(function(c){
c.addEventListener('click',function(){
document.querySelectorAll('#zipSortChips .sort-chip').forEach(function(x){x.classList.remove('active');});
this.classList.add('active');
zipSort=this.dataset.sort;
renderZipCodes();
});
});

// ── Bulk ZIPs ──
function searchBulkZips(){
var raw=document.getElementById('bulkInput').value;
var zips=raw.split(/[,\\s\\n]+/).map(function(s){return s.trim();}).filter(function(s){return /^\\d{5}$/.test(s);});
if(!zips.length){document.getElementById('bulkResultsInfo').style.display='none';document.getElementById('bulkList').innerHTML='<div class="empty-state"><div class="icon">&#9888;</div><h3>No valid ZIP codes found</h3><p>Enter 5-digit ZIP codes separated by commas, spaces, or newlines</p></div>';return;}
var zipSet={};zips.forEach(function(z){zipSet[z]=1;});
var filtered=P.filter(function(p){return zipSet[p[3]];});
filtered.sort(function(a,b){return b[5]-a[5];});
document.getElementById('bulkResultsInfo').style.display='flex';
document.getElementById('bulkResultsInfo').innerHTML='<span>'+filtered.length+' properties across '+Object.keys(zipSet).length+' ZIP codes</span>';
var h='';
filtered.slice(0,200).forEach(function(p){
var sizeB=p[11]==='Parcel Land'?'<span class="badge badge-land">LAND</span>':'<span class="badge badge-bldg">BLDG</span>';
var tenant=p[12]?'<span class="badge badge-tenant">'+p[12]+'</span>':'';
h+='<div class="prop-card">';
h+='<div><div class="prop-name">'+p[1]+' '+tenant+'</div>';
h+='<div class="prop-addr">'+p[2]+', '+p[3]+' &bull; '+p[0]+'</div>';
h+='<div class="prop-stats">'+sizeB+' <span>'+p[5].toLocaleString()+' SF</span><span>'+p[4]+'</span><span class="badge badge-county">'+p[10]+'</span></div>';
h+='</div>';
h+='<div class="prop-right"><button class="star-btn'+(saved[p[0]]?' saved':'')+'" onclick="toggleSave(\\x27'+p[0]+'\\x27,this)">&#9733;</button></div>';
h+='</div>';
});
if(filtered.length>200)h+='<div style="padding:12px 0;text-align:center;color:#64748b;font-size:12px">Showing first 200 of '+filtered.length+'</div>';
document.getElementById('bulkList').innerHTML=h;
}

// ── Tenants ──
function renderTenants(){
var q=document.getElementById('tenantSearch').value.toLowerCase().trim();
var tenants=P.filter(function(p){return p[12]&&p[12].length>0;});
if(q)tenants=tenants.filter(function(p){return p[12].toLowerCase().indexOf(q)>=0||p[1].toLowerCase().indexOf(q)>=0||p[2].toLowerCase().indexOf(q)>=0;});
tenants.sort(function(a,b){return b[5]-a[5];});
document.getElementById('tenantResultsInfo').innerHTML='<span>'+tenants.length+' identified tenants</span>';
var h='';
tenants.forEach(function(p){
var sizeB=p[11]==='Parcel Land'?'<span class="badge badge-land">LAND</span>':'<span class="badge badge-bldg">BLDG</span>';
h+='<div class="prop-card">';
h+='<div><div class="prop-name" style="color:#818cf8">'+p[12]+'</div>';
h+='<div class="prop-addr">'+p[1]+', '+p[2]+' '+p[3]+'</div>';
h+='<div class="prop-stats">'+sizeB+' <span>'+p[5].toLocaleString()+' SF</span><span>'+p[4]+'</span><span>$'+(p[7]?p[7].toLocaleString():'-')+'</span><span class="badge badge-county">'+p[10]+'</span></div>';
h+='</div>';
h+='<div class="prop-right"><button class="star-btn'+(saved[p[0]]?' saved':'')+'" onclick="toggleSave(\\x27'+p[0]+'\\x27,this)">&#9733;</button></div>';
h+='</div>';
});
if(!tenants.length)h='<div class="empty-state"><div class="icon">&#128269;</div><h3>No tenants match</h3><p>Try a different search term</p></div>';
document.getElementById('tenantList').innerHTML=h;
}
document.getElementById('tenantSearch').addEventListener('input',renderTenants);

// ── Map ──
function initMap(){
if(mapReady)return;
mapReady=true;
setTimeout(function(){
mapObj=L.map('mapFull',{scrollWheelZoom:true}).setView([33.85,-117.5],9);
L.tileLayer('https://{s}.basemaps.cartocdn.com/dark_all/{z}/{x}/{y}{r}.png',{attribution:'CARTO',maxZoom:18}).addTo(mapObj);
mapLayer=L.layerGroup().addTo(mapObj);
var colorMap={'Ware':'#f87171','Ligh':'#34d399','Heav':'#fbbf24','Food':'#a78bfa'};
var pts=P.filter(function(p){return p[8]&&p[9];});
var limit=Math.min(pts.length,4000);
for(var i=0;i<limit;i++){
var p=pts[i];
var c=colorMap[p[4].substring(0,4)]||'#f472b6';
var r=Math.min(3+p[5]/150000,12);
L.circleMarker([p[8],p[9]],{radius:r,fillColor:c,color:c,weight:0.5,fillOpacity:0.7}).addTo(mapLayer)
.bindPopup((p[12]?'<b style="color:#818cf8">'+p[12]+'</b><br>':'')+p[4]+'<br>'+p[1]+'<br>'+(p[11]==='Parcel Land'?'<span style="color:#fbbf24">Parcel Land: ':'<span style="color:#60a5fa">Building: ')+p[5].toLocaleString()+' SF</span><br>'+p[2]+' '+p[3]+'<br><i>'+p[10]+' County</i>');
}
mapObj.invalidateSize();
},100);
}

// ── Charts ──
Chart.defaults.color='#64748b';
Chart.defaults.borderColor='#1e293b';
var palette=['#60a5fa','#34d399','#fbbf24','#f87171','#a78bfa','#f472b6','#38bdf8','#4ade80','#facc15','#fb923c'];

new Chart(document.getElementById('useChart'),{type:'bar',data:{labels:""" + use_labels_json + """,datasets:[{data:""" + use_values_json + """,backgroundColor:palette,borderRadius:5,barThickness:20}]},options:{indexAxis:'y',responsive:true,maintainAspectRatio:false,plugins:{legend:{display:false}},scales:{x:{grid:{color:'#1e293b'},ticks:{callback:function(v){return v>=1000?(v/1000)+'k':v}}},y:{grid:{display:false}}}}});

new Chart(document.getElementById('sqftChart'),{type:'doughnut',data:{labels:""" + bucket_labels_json + """,datasets:[{data:""" + bucket_values_json + """,backgroundColor:['#60a5fa','#34d399','#fbbf24','#f87171','#a78bfa'],borderColor:'#111827',borderWidth:3}]},options:{responsive:true,maintainAspectRatio:false,cutout:'55%',plugins:{legend:{position:'right',labels:{padding:14,usePointStyle:true,pointStyle:'circle'}}}}});

new Chart(document.getElementById('cityChart'),{type:'bar',data:{labels:""" + city_labels_json + """,datasets:[{data:""" + city_values_json + """,backgroundColor:'#60a5fa88',borderColor:'#60a5fa',borderWidth:1,borderRadius:4,barThickness:14}]},options:{indexAxis:'y',responsive:true,maintainAspectRatio:false,plugins:{legend:{display:false}},scales:{x:{grid:{color:'#1e293b'},ticks:{callback:function(v){return v>=1000?(v/1000)+'k':v}}},y:{grid:{display:false},ticks:{font:{size:11}}}}}});

// Use type by sqft chart
var useSqft={};P.forEach(function(p){useSqft[p[4]]=(useSqft[p[4]]||0)+p[5];});
var usSorted=Object.entries(useSqft).sort(function(a,b){return b[1]-a[1];}).slice(0,10);
new Chart(document.getElementById('useBarChart'),{type:'bar',data:{labels:usSorted.map(function(x){return x[0];}),datasets:[{data:usSorted.map(function(x){return x[1];}),backgroundColor:palette,borderRadius:5,barThickness:20}]},options:{indexAxis:'y',responsive:true,maintainAspectRatio:false,plugins:{legend:{display:false}},scales:{x:{grid:{color:'#1e293b'},ticks:{callback:function(v){return v>=1e6?(v/1e6).toFixed(0)+'M':v>=1000?(v/1000)+'k':v}}},y:{grid:{display:false}}}}});

// ── Init ──
navigate('dashboard');
</script>
</body>
</html>"""

outpath = r"C:\Users\albea\WAREHOUSE\Industrial_Warehouse_Dashboard.html"
with open(outpath, "w", encoding="utf-8") as f:
    f.write(html)

print(f"\nDashboard saved: {outpath}")
print(f"Size: {len(html):,} bytes ({len(html)/1024/1024:.1f} MB)")
