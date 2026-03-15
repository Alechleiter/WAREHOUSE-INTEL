import csv

file1 = r"C:\Users\albea\WAREHOUSE\LA_County_Industrial_Warehouse_50k_sqft.csv"
file2 = r"C:\Users\albea\Downloads\LA_County_Industrial_Warehouse_50k_sqft_2006_2021.csv"
output = r"C:\Users\albea\WAREHOUSE\LA_County_Industrial_Warehouse_MASTER.csv"

out_cols = [
    "AIN", "Assessor ID", "Roll Year", "Property Location", "Property Use Type",
    "Property Use Code", "Use Code 1st Digit", "Use Code 2nd Digit",
    "Use Code 3rd Digit", "Use Code 4th Digit",
    "Number of Buildings", "Year Built", "Effective Year", "Square Footage",
    "Land Value", "Improvement Value", "Total Value Land Improvement",
    "Total Value", "Taxable Value",
    "City", "Zip Code",
    "Location Latitude", "Location Longitude"
]

# Dictionary keyed by AIN -> (roll_year, row_dict)
best = {}

# Load File 1 (2021 single-year, no Roll Year column -> assign 2021)
count1 = 0
with open(file1, 'r', encoding='utf-8-sig') as f:
    reader = csv.DictReader(f)
    reader.fieldnames = [h.strip() for h in reader.fieldnames]
    for row in reader:
        count1 += 1
        ain = row.get("AIN", "").strip()
        if not ain:
            continue
        clean = {k: row.get(k, "").strip() for k in out_cols if k != "Roll Year"}
        clean["Roll Year"] = "2021"
        yr = 2021
        if ain not in best or yr > best[ain][0]:
            best[ain] = (yr, clean)

print(f"File 1 (2021): {count1:,} rows loaded")

# Load File 2 (2006-2021 multi-year, has Roll Year)
count2 = 0
with open(file2, 'r', encoding='utf-8-sig') as f:
    reader = csv.DictReader(f)
    reader.fieldnames = [h.strip() for h in reader.fieldnames]
    for row in reader:
        count2 += 1
        ain = row.get("AIN", "").strip()
        if not ain:
            continue
        clean = {k: row.get(k, "").strip() for k in out_cols}
        try:
            yr = int(clean.get("Roll Year", "0"))
        except ValueError:
            yr = 0
        if ain not in best or yr > best[ain][0]:
            best[ain] = (yr, clean)

print(f"File 2 (2006-2021): {count2:,} rows loaded")
print(f"\nTotal input rows: {count1 + count2:,}")
print(f"Unique AINs (deduplicated, newest year kept): {len(best):,}")

# Count how many came from which roll year
from collections import Counter
yr_counts = Counter()
for ain, (yr, row) in best.items():
    yr_counts[yr] += 1

print("\nRoll Year distribution in master file:")
for yr in sorted(yr_counts.keys()):
    print(f"  {yr}: {yr_counts[yr]:,}")

# Write output
with open(output, 'w', newline='', encoding='utf-8') as f:
    writer = csv.DictWriter(f, fieldnames=out_cols)
    writer.writeheader()
    # Sort by AIN for clean output
    for ain in sorted(best.keys()):
        writer.writerow(best[ain][1])

print(f"\nMaster file written: {output}")
print(f"Total unique parcels: {len(best):,}")
