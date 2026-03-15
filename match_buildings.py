"""
Match Microsoft Building Footprints to Riverside County industrial parcels.
Streams through the 3.4 GB California GeoJSON, extracts buildings in
Riverside County's bounding box, computes building footprint sqft,
and assigns them to the nearest parcel by centroid proximity.
"""

import zipfile, json, csv, math, time
from collections import defaultdict

# ── Config ──────────────────────────────────────────────────────────
ZIP_PATH = r"C:\Users\albea\Downloads\California.geojson.zip"
PARCEL_CSV = r"C:\Users\albea\WAREHOUSE\Riverside_Industrial_Warehouse.csv"
OUTPUT_CSV = r"C:\Users\albea\WAREHOUSE\Riverside_Industrial_Warehouse_BldgSF.csv"

# Riverside County bounding box (with buffer)
MIN_LAT, MAX_LAT = 33.41, 34.06
MIN_LON, MAX_LON = -117.67, -114.53

# ── Helpers ─────────────────────────────────────────────────────────

def polygon_area_sqft(coords):
    """
    Compute polygon area in square feet from WGS84 lon/lat coordinates.
    Uses the Shoelace formula with local projection approximation.
    """
    if len(coords) < 3:
        return 0

    # Use centroid for local meter-per-degree conversion
    avg_lat = sum(c[1] for c in coords) / len(coords)
    avg_lon = sum(c[0] for c in coords) / len(coords)

    lat_rad = math.radians(avg_lat)
    # Meters per degree at this latitude
    m_per_deg_lat = 111132.92 - 559.82 * math.cos(2 * lat_rad) + 1.175 * math.cos(4 * lat_rad)
    m_per_deg_lon = 111412.84 * math.cos(lat_rad) - 93.5 * math.cos(3 * lat_rad)

    # Convert to local meters
    pts = []
    for lon, lat in coords:
        x = (lon - avg_lon) * m_per_deg_lon
        y = (lat - avg_lat) * m_per_deg_lat
        pts.append((x, y))

    # Shoelace formula
    n = len(pts)
    area = 0
    for i in range(n):
        j = (i + 1) % n
        area += pts[i][0] * pts[j][1]
        area -= pts[j][0] * pts[i][1]
    area_m2 = abs(area) / 2.0

    # Convert to sqft (1 m2 = 10.7639 sqft)
    return area_m2 * 10.7639


def centroid(coords):
    """Simple centroid of polygon coordinates."""
    n = len(coords)
    if n == 0:
        return (0, 0)
    cx = sum(c[0] for c in coords) / n
    cy = sum(c[1] for c in coords) / n
    return (cx, cy)  # (lon, lat)


def haversine_ft(lat1, lon1, lat2, lon2):
    """Distance in feet between two lat/lon points."""
    R = 20902231  # Earth radius in feet
    dlat = math.radians(lat2 - lat1)
    dlon = math.radians(lon2 - lon1)
    a = math.sin(dlat/2)**2 + math.cos(math.radians(lat1)) * math.cos(math.radians(lat2)) * math.sin(dlon/2)**2
    return R * 2 * math.asin(math.sqrt(a))


# ── Step 1: Load parcels and build spatial grid ─────────────────────
print("Loading Riverside industrial parcels...")
parcels = []
with open(PARCEL_CSV, "r", encoding="utf-8") as f:
    for r in csv.DictReader(f):
        try:
            lat = float(r["Location Latitude"])
            lon = float(r["Location Longitude"])
        except (ValueError, KeyError):
            continue
        parcels.append({
            "apn": r["APN"],
            "lat": lat,
            "lon": lon,
            "acreage": float(r.get("Acreage", 0) or 0),
            "parcel_sqft": float(r.get("Parcel SqFt", 0) or 0),
            "row": r,
            "bldg_sqft_total": 0,
            "bldg_count": 0,
        })

print(f"  Loaded {len(parcels):,} parcels")

# Build a grid index for fast parcel lookup (0.005 degree cells ≈ ~550m)
GRID_SIZE = 0.005
parcel_grid = defaultdict(list)
for i, p in enumerate(parcels):
    gx = int(p["lon"] / GRID_SIZE)
    gy = int(p["lat"] / GRID_SIZE)
    # Add to surrounding cells for edge cases
    for dx in (-1, 0, 1):
        for dy in (-1, 0, 1):
            parcel_grid[(gx+dx, gy+dy)].append(i)

print(f"  Built spatial grid: {len(parcel_grid):,} cells")

# ── Step 2: Stream through CA building footprints ───────────────────
print(f"\nStreaming California building footprints...")
print(f"  Bounding box: lat [{MIN_LAT}, {MAX_LAT}], lon [{MIN_LON}, {MAX_LON}]")

t0 = time.time()
total_features = 0
in_bbox = 0
matched = 0
unmatched = 0

# Maximum distance to match a building to a parcel (feet)
# Industrial parcels can be large, so use generous threshold
MAX_MATCH_DIST = 2000  # ~2000 feet ≈ ~600m

zf = zipfile.ZipFile(ZIP_PATH)
with zf.open("California.geojson") as f:
    # We need to stream-parse this since it's 3.4 GB
    # Strategy: read line by line, each feature is on its own line after the header

    # Skip the header lines
    f.readline()  # {"type":"FeatureCollection",
    f.readline()  # "features":

    buf = b""
    for raw_line in f:
        total_features += 1

        if total_features % 500000 == 0:
            elapsed = time.time() - t0
            print(f"  Processed {total_features:,} buildings, {in_bbox:,} in bbox, {matched:,} matched ({elapsed:.0f}s)")

        line = raw_line.decode("utf-8").strip().rstrip(",")
        if not line or line == "]" or line == "}":
            continue

        try:
            feature = json.loads(line)
        except json.JSONDecodeError:
            continue

        geom = feature.get("geometry", {})
        if geom.get("type") != "Polygon":
            continue

        coords = geom["coordinates"][0]  # exterior ring
        if not coords:
            continue

        # Quick bbox check using first coordinate
        lon0, lat0 = coords[0]
        if lat0 < MIN_LAT or lat0 > MAX_LAT or lon0 < MIN_LON or lon0 > MAX_LON:
            continue

        in_bbox += 1

        # Calculate building footprint area
        sqft = polygon_area_sqft(coords)
        if sqft < 100:  # Skip tiny structures
            continue

        # Get building centroid
        c_lon, c_lat = centroid(coords)

        # Find nearest parcel using grid
        gx = int(c_lon / GRID_SIZE)
        gy = int(c_lat / GRID_SIZE)
        candidates = parcel_grid.get((gx, gy), [])

        best_dist = float("inf")
        best_idx = -1
        for idx in candidates:
            p = parcels[idx]
            d = haversine_ft(c_lat, c_lon, p["lat"], p["lon"])
            if d < best_dist:
                best_dist = d
                best_idx = idx

        if best_idx >= 0 and best_dist <= MAX_MATCH_DIST:
            parcels[best_idx]["bldg_sqft_total"] += sqft
            parcels[best_idx]["bldg_count"] += 1
            matched += 1
        else:
            unmatched += 1

elapsed = time.time() - t0
print(f"\nDone! {elapsed:.0f}s total")
print(f"  Total buildings scanned: {total_features:,}")
print(f"  In Riverside bbox: {in_bbox:,}")
print(f"  Matched to industrial parcels: {matched:,}")
print(f"  No nearby parcel: {unmatched:,}")

# ── Step 3: Stats ───────────────────────────────────────────────────
has_bldg = [p for p in parcels if p["bldg_sqft_total"] > 0]
print(f"\nParcels with matched buildings: {len(has_bldg):,} / {len(parcels):,}")
if has_bldg:
    areas = [p["bldg_sqft_total"] for p in has_bldg]
    print(f"  Avg building sqft: {sum(areas)/len(areas):,.0f}")
    print(f"  Median: {sorted(areas)[len(areas)//2]:,.0f}")
    print(f"  Max: {max(areas):,.0f}")
    big = [p for p in has_bldg if p["bldg_sqft_total"] >= 50000]
    print(f"  Parcels with >= 50k bldg SF: {len(big):,}")

# ── Step 4: Write updated CSV ──────────────────────────────────────
print(f"\nWriting {OUTPUT_CSV}...")
fieldnames = list(parcels[0]["row"].keys()) + ["Building SqFt", "Building Count"]

with open(OUTPUT_CSV, "w", encoding="utf-8", newline="") as f:
    w = csv.DictWriter(f, fieldnames=fieldnames)
    w.writeheader()
    for p in parcels:
        row = dict(p["row"])
        row["Building SqFt"] = int(p["bldg_sqft_total"])
        row["Building Count"] = p["bldg_count"]
        w.writerow(row)

print(f"  Saved {len(parcels):,} rows")
print("DONE")
