"""
Enrich the master industrial/warehouse file with OpenStreetMap data:
- Business name (tenant/occupant)
- Building height
- Building levels
"""
import csv, re

OSM_CSV = r"C:\Users\albea\Downloads\california_warehouses_osm.csv"
MASTER_CSV = r"C:\Users\albea\WAREHOUSE\Industrial_Warehouse_MASTER_ALL.csv"
OUTPUT_CSV = r"C:\Users\albea\WAREHOUSE\Industrial_Warehouse_MASTER_ALL.csv"  # overwrite

# ── Load OSM ────────────────────────────────────────────────────────
with open(OSM_CSV, "r", encoding="utf-8") as f:
    osm = list(csv.DictReader(f))

# Build lookups
osm_by_numzip = {}
osm_by_numstreet = {}
for r in osm:
    num = r.get("addr:housenumber", "").strip().split(";")[0].strip()
    street = r.get("addr:street", "").strip().upper()
    zc = r.get("addr:postcode", "").strip()[:5]
    info = {
        "name": r.get("name", "").strip(),
        "height": r.get("height", "").strip(),
        "levels": r.get("building:levels", "").strip(),
    }
    if num and zc:
        osm_by_numzip[(num, zc)] = info
    if num and street:
        osm_by_numstreet[(num, street)] = info

print(f"OSM records: {len(osm):,}")
print(f"Lookup keys: {len(osm_by_numzip)} by num+zip, {len(osm_by_numstreet)} by num+street")

# ── Load and enrich master ──────────────────────────────────────────
with open(MASTER_CSV, "r", encoding="utf-8") as f:
    reader = csv.DictReader(f)
    orig_cols = list(reader.fieldnames)
    master = list(reader)

print(f"\nMaster parcels: {len(master):,}")

# Add new columns
new_cols = orig_cols + ["Business Name", "Building Height (m)", "Building Levels"]
matched = 0
named = 0

for r in master:
    r["Business Name"] = ""
    r["Building Height (m)"] = ""
    r["Building Levels"] = ""

    addr = r.get("Property Location", "").strip().upper()
    zc = r.get("Zip Code", "").strip()[:5]

    m = re.match(r"(\d+)\s+", addr)
    if not m:
        continue
    num = m.group(1)

    osm_match = osm_by_numzip.get((num, zc))
    if not osm_match:
        for key, val in osm_by_numstreet.items():
            if key[0] == num and key[1] in addr:
                osm_match = val
                break

    if osm_match:
        matched += 1
        if osm_match["name"]:
            r["Business Name"] = osm_match["name"]
            named += 1
        if osm_match["height"]:
            r["Building Height (m)"] = osm_match["height"]
        if osm_match["levels"]:
            r["Building Levels"] = osm_match["levels"]

print(f"Matched to OSM: {matched}")
print(f"  With business name: {named}")

# ── Write enriched master ──────────────────────────────────────────
with open(OUTPUT_CSV, "w", newline="", encoding="utf-8") as f:
    writer = csv.DictWriter(f, fieldnames=new_cols)
    writer.writeheader()
    writer.writerows(master)

print(f"\nUpdated master saved: {OUTPUT_CSV}")

# Show some named sites
named_rows = [r for r in master if r["Business Name"]]
print(f"\nSample matched businesses:")
for r in named_rows[:15]:
    print(f"  {r['Business Name']:40s} | {r['Property Location'][:35]:35s} | {r['City']:20s} | {r['County']}")
