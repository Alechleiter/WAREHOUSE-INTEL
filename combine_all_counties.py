"""
Combine LA County and Riverside County industrial/warehouse data
into a single master file with unified columns.
"""
import csv
from collections import Counter

la_file = r"C:\Users\albea\WAREHOUSE\LA_County_Industrial_Warehouse_MASTER.csv"
rv_file = r"C:\Users\albea\WAREHOUSE\Riverside_Industrial_Warehouse_BldgSF.csv"
output = r"C:\Users\albea\WAREHOUSE\Industrial_Warehouse_MASTER_ALL.csv"

out_cols = [
    "Parcel ID", "Property Location", "Property Use Type", "Use Detail",
    "Square Footage", "Acreage", "Number of Buildings", "Year Built",
    "Land Value", "Improvement Value", "Total Value",
    "City", "Zip Code", "County",
    "Location Latitude", "Location Longitude",
    "Size Type",
]

rows_out = []

# ── Load LA County ──
count_la = 0
with open(la_file, "r", encoding="utf-8") as f:
    reader = csv.DictReader(f)
    for row in reader:
        count_la += 1
        sqft_raw = row.get("Square Footage", "").strip().replace(",", "")
        try:
            sqft = int(float(sqft_raw))
        except:
            sqft = 0
        try:
            acreage = round(sqft / 43560, 2) if sqft else 0
        except:
            acreage = 0

        rows_out.append({
            "Parcel ID": row.get("AIN", "").strip(),
            "Property Location": row.get("Property Location", "").strip(),
            "Property Use Type": row.get("Use Code 2nd Digit", "").strip(),
            "Use Detail": row.get("Property Use Code", "").strip(),
            "Square Footage": sqft,
            "Acreage": acreage,
            "Number of Buildings": row.get("Number of Buildings", "").strip(),
            "Year Built": row.get("Year Built", "").strip(),
            "Land Value": row.get("Land Value", "").strip(),
            "Improvement Value": row.get("Improvement Value", "").strip(),
            "Total Value": row.get("Total Value", "").strip(),
            "City": row.get("City", "").strip(),
            "Zip Code": row.get("Zip Code", "").strip(),
            "County": "Los Angeles",
            "Location Latitude": row.get("Location Latitude", "").strip(),
            "Location Longitude": row.get("Location Longitude", "").strip(),
            "Size Type": "Building",
        })

print(f"LA County: {count_la:,} parcels loaded")

# ── Load Riverside County ──
count_rv = 0
with open(rv_file, "r", encoding="utf-8") as f:
    reader = csv.DictReader(f)
    for row in reader:
        count_rv += 1
        # Prefer real building sqft from MS Building Footprints
        bldg_sqft_raw = row.get("Building SqFt", "").strip()
        parcel_sqft_raw = row.get("Parcel SqFt", "").strip()
        try:
            bldg_sqft = int(float(bldg_sqft_raw))
        except:
            bldg_sqft = 0
        try:
            parcel_sqft = int(float(parcel_sqft_raw))
        except:
            parcel_sqft = 0
        try:
            acreage = float(row.get("Acreage", "0"))
        except:
            acreage = 0

        # Use building sqft if available and meaningful, otherwise parcel sqft
        if bldg_sqft >= 1000:
            sqft = bldg_sqft
            size_type = "Building"
        else:
            sqft = parcel_sqft
            size_type = "Parcel Land"

        bldg_count_raw = row.get("Building Count", "").strip()
        orig_bldg_count = row.get("Number of Buildings", "").strip()

        rows_out.append({
            "Parcel ID": row.get("APN", "").strip(),
            "Property Location": row.get("Property Location", "").strip(),
            "Property Use Type": row.get("Property Use Type", "").strip(),
            "Use Detail": row.get("Business Use Code", "").strip(),
            "Square Footage": sqft,
            "Acreage": acreage,
            "Number of Buildings": bldg_count_raw if int(bldg_count_raw or 0) > 0 else orig_bldg_count,
            "Year Built": row.get("Year Built", "").strip(),
            "Land Value": row.get("Land Value", "").strip(),
            "Improvement Value": row.get("Improvement Value", "").strip(),
            "Total Value": row.get("Total Value", "").strip(),
            "City": row.get("City", "").strip(),
            "Zip Code": row.get("Zip Code", "").strip(),
            "County": "Riverside",
            "Location Latitude": row.get("Location Latitude", "").strip(),
            "Location Longitude": row.get("Location Longitude", "").strip(),
            "Size Type": size_type,
        })

print(f"Riverside County: {count_rv:,} parcels loaded")
print(f"Combined total: {len(rows_out):,} parcels")

# Sort by county then square footage descending
rows_out.sort(key=lambda r: (-r["Square Footage"],))

# Write
with open(output, "w", newline="", encoding="utf-8") as f:
    writer = csv.DictWriter(f, fieldnames=out_cols)
    writer.writeheader()
    writer.writerows(rows_out)

print(f"\nMaster file written: {output}")
print(f"Total parcels: {len(rows_out):,}")

# Stats
county_counts = Counter(r["County"] for r in rows_out)
print(f"\nBy County:")
for c, n in county_counts.most_common():
    print(f"  {c}: {n:,}")

city_counts = Counter(r["City"] for r in rows_out if r["City"])
print(f"\nTop 15 Cities:")
for c, n in city_counts.most_common(15):
    print(f"  {c}: {n:,}")

zip_counts = Counter(r["Zip Code"] for r in rows_out if r["Zip Code"])
print(f"\nTotal unique zip codes: {len(zip_counts)}")
print(f"Total unique cities: {len(city_counts)}")

size_type_counts = Counter(r["Size Type"] for r in rows_out)
print(f"\nBy Size Type:")
for t, n in size_type_counts.most_common():
    print(f"  {t}: {n:,}")
