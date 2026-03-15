"""
Filter Riverside County GDB data to industrial/warehouse parcels.
Note: Riverside data has PARCEL acreage, not building sqft.
We use parcel acreage converted to sqft as our best proxy.
"""
import fiona
import csv
import json
from collections import Counter
from shapely.geometry import shape

gdb_parcels = r"C:\Users\albea\WAREHOUSE\ParcelAttributed0225\ParcelAttributed.gdb"
gdb_tables = r"C:\Users\albea\WAREHOUSE\Assessor_Tables0225\CREST_Tables.gdb"
output_csv = r"C:\Users\albea\WAREHOUSE\Riverside_Industrial_Warehouse.csv"

# Industrial/Warehouse class codes to include
INDUSTRIAL_CODES = {
    "Light Industrial", "Heavy Industrial",
    "Warehouse/Dry Storage", "Warehouse/Mega", "Warehouse/Cold Storage",
    "Manufacturing", "Industrial Condominium",
    "CT-Light Industrial", "CT-Warehouse/Dry Storage", "CT-Warehouse/Cold Storage",
    "PI-Light Industrial", "PI-CT-Light Industrial",
    "PI-Warehouse/Dry Storage", "PI-CT-Warehouse/Dry Storage",
}

MIN_PARCEL_SQFT = 50000  # parcel acreage in sqft

# ── Step 1: Load year built and building count from CREST_PROPERTY_CHAR ──
print("Step 1: Loading CREST_PROPERTY_CHAR (year built)...")
pin_propchar = {}  # PIN -> {year_built, building_count}
with fiona.open(gdb_tables, layer="CREST_PROPERTY_CHAR") as src:
    for rec in src:
        p = rec["properties"]
        pin = (p.get("PIN") or "").strip()
        if not pin:
            continue
        yb = p.get("YEAR_BUILT")
        bid = p.get("BUILDING_ID")
        if pin not in pin_propchar:
            pin_propchar[pin] = {"year_built": yb, "building_count": 1}
        else:
            pin_propchar[pin]["building_count"] += 1
            # Keep the earliest year built
            if yb and (not pin_propchar[pin]["year_built"] or yb < pin_propchar[pin]["year_built"]):
                pin_propchar[pin]["year_built"] = yb
print(f"  Loaded {len(pin_propchar):,} PINs with property char data")

# ── Step 2: Load tax year values from CREST_TAXYEAR (latest year per PIN) ──
print("Step 2: Loading CREST_TAXYEAR (assessed values)...")
pin_tax = {}  # PIN -> {tax_year, land, structures}
with fiona.open(gdb_tables, layer="CREST_TAXYEAR") as src:
    for rec in src:
        p = rec["properties"]
        pin = (p.get("PIN") or "").strip()
        if not pin:
            continue
        ty = p.get("TAX_YEAR") or 0
        if pin not in pin_tax or ty > pin_tax[pin]["tax_year"]:
            pin_tax[pin] = {
                "tax_year": ty,
                "land": p.get("LAND") or 0,
                "structures": p.get("STRUCTURES") or 0,
            }
print(f"  Loaded {len(pin_tax):,} PINs with tax data")

# ── Step 3: Load CREST_GENERAL for BUSINESS_USE_CODE ──
print("Step 3: Loading CREST_GENERAL (business use code)...")
pin_general = {}
with fiona.open(gdb_tables, layer="CREST_GENERAL") as src:
    for rec in src:
        p = rec["properties"]
        pin = (p.get("PIN") or "").strip()
        if not pin:
            continue
        pin_general[pin] = {
            "business_use": (p.get("BUSINESS_USE_CODE") or "").strip(),
        }
print(f"  Loaded {len(pin_general):,} PINs with general data")

# ── Step 4: Process PARCELS_CREST (main extraction with geometry) ──
print("Step 4: Processing PARCELS_CREST (filtering industrial parcels)...")
results = []
class_counts = Counter()
skip_no_class = 0
skip_small = 0
total = 0

with fiona.open(gdb_parcels, layer="PARCELS_CREST") as src:
    crs = src.crs
    for rec in src:
        total += 1
        if total % 100000 == 0:
            print(f"  Processed {total:,} parcels...")

        p = rec["properties"]
        cc = (p.get("CLASS_CODE") or "").strip()
        if cc not in INDUSTRIAL_CODES:
            skip_no_class += 1
            continue

        acreage = p.get("ACREAGE") or 0
        parcel_sqft = round(acreage * 43560)
        shape_area = p.get("SHAPE_Area") or 0

        if parcel_sqft < MIN_PARCEL_SQFT:
            skip_small += 1
            continue

        class_counts[cc] += 1

        apn = (p.get("APN") or "").strip()
        # Build address
        street_num = p.get("STREET_NUMBER") or ""
        street_pre = (p.get("STREET_PREDIRECTION") or "").strip()
        street_name = (p.get("STREET_NAME") or "").strip()
        street_type = (p.get("STREET_TYPE") or "").strip()
        street_sfx = (p.get("STREET_SUFFIX") or "").strip()
        unit = (p.get("UNIT_NUMBER") or "").strip()

        addr_parts = []
        if street_num:
            addr_parts.append(str(street_num))
        if street_pre:
            addr_parts.append(street_pre)
        if street_name:
            addr_parts.append(street_name)
        if street_type:
            addr_parts.append(street_type)
        if street_sfx:
            addr_parts.append(street_sfx)
        if unit:
            addr_parts.append(f"#{unit}")
        address = " ".join(addr_parts)

        city = (p.get("CITY") or "").strip()
        zipcode = (p.get("ZIP_CODE") or "").strip()
        land_val = p.get("LAND") or 0
        struct_val = p.get("STRUCTURES") or 0
        owner = (p.get("PRIMARY_OWNER") or "").strip()

        # Get centroid for lat/lon (geometry is in EPSG:2230 - CA State Plane Zone 6, US Survey Feet)
        lat, lon = 0, 0
        geom = rec.get("geometry")
        if geom:
            try:
                from pyproj import Transformer
                centroid = shape(geom).centroid
                transformer = Transformer.from_crs("EPSG:2230", "EPSG:4326", always_xy=True)
                lon, lat = transformer.transform(centroid.x, centroid.y)
                lat = round(lat, 5)
                lon = round(lon, 5)
            except Exception:
                pass

        # Get year built from property char (PIN format may differ from APN)
        # Try both APN and padded versions
        yb = None
        bldg_count = None
        for try_pin in [apn, apn.lstrip("0")]:
            if try_pin in pin_propchar:
                yb = pin_propchar[try_pin].get("year_built")
                bldg_count = pin_propchar[try_pin].get("building_count")
                break

        # Get tax info
        tax_info = None
        for try_pin in [apn, apn.lstrip("0")]:
            if try_pin in pin_tax:
                tax_info = pin_tax[try_pin]
                break
        if tax_info:
            land_val = tax_info["land"] or land_val
            struct_val = tax_info["structures"] or struct_val

        # Get business use code
        buc = ""
        for try_pin in [apn, apn.lstrip("0")]:
            if try_pin in pin_general:
                buc = pin_general[try_pin].get("business_use", "")
                break

        total_val = (land_val or 0) + (struct_val or 0)

        results.append({
            "APN": apn,
            "Property Location": address,
            "Property Use Type": cc,
            "Business Use Code": buc,
            "Acreage": round(acreage, 2),
            "Parcel SqFt": parcel_sqft,
            "Number of Buildings": bldg_count or "",
            "Year Built": yb or "",
            "Land Value": int(land_val) if land_val else "",
            "Improvement Value": int(struct_val) if struct_val else "",
            "Total Value": int(total_val) if total_val else "",
            "Owner": owner,
            "City": city,
            "Zip Code": zipcode,
            "County": "Riverside",
            "Location Latitude": lat,
            "Location Longitude": lon,
        })

print(f"\n=== Results ===")
print(f"Total parcels scanned: {total:,}")
print(f"Skipped (not industrial): {skip_no_class:,}")
print(f"Skipped (< 50k sqft parcel): {skip_small:,}")
print(f"Industrial parcels >= 50k sqft: {len(results):,}")
print(f"\nBy CLASS_CODE:")
for cc, cnt in class_counts.most_common():
    print(f"  {cc}: {cnt:,}")

# ── Step 5: Write CSV ──
print(f"\nWriting CSV to {output_csv}...")
fieldnames = list(results[0].keys()) if results else []
# Sort by Parcel SqFt descending
results.sort(key=lambda r: -(r.get("Parcel SqFt") or 0))

with open(output_csv, "w", newline="", encoding="utf-8") as f:
    writer = csv.DictWriter(f, fieldnames=fieldnames)
    writer.writeheader()
    writer.writerows(results)

print(f"Done! {len(results):,} parcels written to CSV")

# Quick stats
if results:
    sqfts = [r["Parcel SqFt"] for r in results]
    print(f"\nParcel size stats:")
    print(f"  Avg: {sum(sqfts)//len(sqfts):,} sqft")
    print(f"  Max: {max(sqfts):,} sqft")
    print(f"  Median: {sorted(sqfts)[len(sqfts)//2]:,} sqft")

    cities = Counter(r["City"] for r in results if r["City"])
    print(f"\nTop 10 cities:")
    for c, n in cities.most_common(10):
        print(f"  {c}: {n:,}")

    zips = Counter(r["Zip Code"] for r in results if r["Zip Code"])
    print(f"\nTop 10 zip codes:")
    for z, n in zips.most_common(10):
        print(f"  {z}: {n:,}")
