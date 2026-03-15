"""
Match Google Places data to our Industrial Warehouse master CSV.
Enriches with: website, phone, Google categories, business name (if missing).
Matching strategy: normalize street address + city for fuzzy matching.
"""
import csv, re
from collections import defaultdict

MASTER = r"C:\Users\albea\WAREHOUSE\Industrial_Warehouse_MASTER_ALL.csv"
PLACES = r"C:\Users\albea\Downloads\GOOGLE PLACES INFO FOR WHAREHOUSES .csv"
OUTPUT = r"C:\Users\albea\WAREHOUSE\Industrial_Warehouse_MASTER_ALL.csv"

def normalize_addr(addr):
    """Normalize address for matching: lowercase, strip suite/unit, standardize abbreviations."""
    if not addr:
        return ""
    a = addr.lower().strip()
    # Remove suite/unit/apt info
    a = re.sub(r'\b(suite|ste|unit|apt|#)\s*\S*', '', a)
    # Standardize common abbreviations
    replacements = {
        r'\bstreet\b': 'st', r'\bavenue\b': 'ave', r'\bboulevard\b': 'blvd',
        r'\bdrive\b': 'dr', r'\broad\b': 'rd', r'\blane\b': 'ln',
        r'\bcourt\b': 'ct', r'\bplace\b': 'pl', r'\bcircle\b': 'cir',
        r'\bparkway\b': 'pkwy', r'\bhighway\b': 'hwy',
        r'\bnorth\b': 'n', r'\bsouth\b': 's', r'\beast\b': 'e', r'\bwest\b': 'w',
    }
    for pattern, repl in replacements.items():
        a = re.sub(pattern, repl, a)
    # Remove extra spaces, punctuation
    a = re.sub(r'[.,#\-]', ' ', a)
    a = re.sub(r'\s+', ' ', a).strip()
    return a

def normalize_city(city):
    if not city:
        return ""
    return city.lower().strip()

# ── Read Google Places data ──
print("Reading Google Places data...")
places = []
with open(PLACES, "r", encoding="utf-8") as f:
    reader = csv.DictReader(f)
    for r in reader:
        city = r.get("city", "").strip()
        street = r.get("street", "").strip()
        if not street or not city:
            continue
        # Collect categories
        cats = []
        for i in range(11):
            c = r.get(f"categories/{i}", "").strip()
            if c:
                cats.append(c)
        places.append({
            "title": r.get("title", "").strip(),
            "street": street,
            "city": city,
            "website": r.get("website", "").strip(),
            "phone": r.get("phone", "").strip(),
            "categories": "; ".join(cats),
            "google_url": r.get("url", "").strip(),
            "norm_addr": normalize_addr(street),
            "norm_city": normalize_city(city),
        })

print(f"  Loaded {len(places)} Google Places records")

# Build lookup: city -> list of places
city_places = defaultdict(list)
for p in places:
    city_places[p["norm_city"]].append(p)

# ── Read Master CSV ──
print("Reading master CSV...")
with open(MASTER, "r", encoding="utf-8") as f:
    reader = csv.DictReader(f)
    master_fields = reader.fieldnames[:]
    master_rows = list(reader)

print(f"  Loaded {len(master_rows)} master records")

# Add new columns if not present
new_cols = ["Google Business", "Website", "Phone", "Google Categories", "Google Maps URL"]
for col in new_cols:
    if col not in master_fields:
        master_fields.append(col)

# ── Match ──
print("\nMatching...")
matched = 0
new_biz = 0
new_website = 0
new_phone = 0

# Also try matching by extracting street number + street name from both
def extract_number_street(addr_norm):
    """Extract just the house number + first street word for loose matching."""
    m = re.match(r'^(\d+)\s+(.+)', addr_norm)
    if m:
        return m.group(1), m.group(2)
    return None, None

for row in master_rows:
    master_city = normalize_city(row.get("City", ""))
    master_addr = normalize_addr(row.get("Property Location", ""))

    if not master_city or not master_addr:
        continue

    # Look for places in same city
    candidates = city_places.get(master_city, [])
    if not candidates:
        continue

    best_match = None

    # Strategy 1: Exact normalized address match
    for p in candidates:
        if p["norm_addr"] == master_addr:
            best_match = p
            break

    # Strategy 2: Address starts with same street number and shares street name
    if not best_match:
        m_num, m_street = extract_number_street(master_addr)
        if m_num:
            for p in candidates:
                p_num, p_street = extract_number_street(p["norm_addr"])
                if p_num == m_num and p_street and m_street:
                    # Check if street names share significant overlap
                    m_words = set(m_street.split())
                    p_words = set(p_street.split())
                    common = m_words & p_words
                    if len(common) >= 1 and len(common) / max(len(m_words), len(p_words)) >= 0.5:
                        best_match = p
                        break

    if best_match:
        matched += 1
        # Enrich
        if best_match["title"] and not row.get("Business Name", "").strip():
            row["Business Name"] = best_match["title"]
            new_biz += 1

        row["Google Business"] = best_match["title"]

        if best_match["website"]:
            row["Website"] = best_match["website"]
            new_website += 1

        if best_match["phone"]:
            row["Phone"] = best_match["phone"]
            new_phone += 1

        if best_match["categories"]:
            row["Google Categories"] = best_match["categories"]

        if best_match["google_url"]:
            row["Google Maps URL"] = best_match["google_url"]

print(f"\n{'='*50}")
print(f"RESULTS:")
print(f"  Total matches found: {matched}")
print(f"  New business names added: {new_biz}")
print(f"  Websites added: {new_website}")
print(f"  Phone numbers added: {new_phone}")
print(f"{'='*50}")

# ── Show matches ──
print(f"\nMatched properties:")
count = 0
for row in master_rows:
    if row.get("Google Business"):
        count += 1
        if count <= 30:
            print(f"  {row.get('Property Location', '')[:35]:35s} | {row.get('City', '')[:15]:15s} | {row.get('Google Business', '')[:40]}")
if count > 30:
    print(f"  ... and {count - 30} more")

# ── Write enriched master ──
print(f"\nWriting enriched master CSV...")
with open(OUTPUT, "w", encoding="utf-8", newline="") as f:
    writer = csv.DictWriter(f, fieldnames=master_fields, extrasaction='ignore')
    writer.writeheader()
    writer.writerows(master_rows)

print(f"Saved to: {OUTPUT}")
print(f"Columns: {len(master_fields)}")
