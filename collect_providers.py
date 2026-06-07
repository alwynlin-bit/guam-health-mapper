"""
Collect provider data from web.guamhplo.org for all 9 boards.
Fetches first 5 pages per board (50 providers each = up to 450 real records).
"""

import requests
from bs4 import BeautifulSoup
import json
import time
import re

BOARDS = [
    {"code": "gbme", "name": "Guam Board of Medical Examiners", "specialty_field": "specialty"},
    {"code": "gbne", "name": "Guam Board of Nurse Examiners", "specialty_field": "type"},
    {"code": "gbep", "name": "Guam Board of Examiners for Pharmacy", "specialty_field": "type"},
    {"code": "gbed", "name": "Guam Board of Examiners for Dentistry", "specialty_field": "type"},
    {"code": "gbeo", "name": "Guam Board of Examiners for Optometry", "specialty_field": "type"},
    {"code": "gbahe", "name": "Guam Board of Allied Health Examiners", "specialty_field": "type"},
    {"code": "gbbc", "name": "Guam Board of Barbering and Cosmetology", "specialty_field": "type"},
    {"code": "gbsw", "name": "Guam Board of Social Work", "specialty_field": "type"},
    {"code": "emsc", "name": "Emergency Medical Services", "specialty_field": "type"},
]

# Guam village centroids
VILLAGE_COORDS = {
    "agana heights": (13.4667, 144.7500),
    "hagatna": (13.4745, 144.7504),
    "hagåtña": (13.4745, 144.7504),
    "agat": (13.3874, 144.6629),
    "asan": (13.4736, 144.7214),
    "barrigada": (13.4706, 144.8095),
    "chalan pago": (13.4431, 144.7897),
    "dededo": (13.5230, 144.8138),
    "inarajan": (13.2783, 144.7511),
    "mangilao": (13.4434, 144.7975),
    "merizo": (13.2636, 144.6736),
    "mongmong-toto-maite": (13.4567, 144.7700),
    "piti": (13.4494, 144.6858),
    "santa rita": (13.3817, 144.7061),
    "sinajana": (13.4609, 144.7606),
    "talofofo": (13.3453, 144.7614),
    "tamuning": (13.4847, 144.7897),
    "tumon": (13.5069, 144.7983),
    "umatac": (13.3006, 144.6636),
    "yigo": (13.5375, 144.8725),
    "yona": (13.3978, 144.7717),
    "harmon": (13.5000, 144.8100),
    "tiyan": (13.4831, 144.7992),
    "ordot": (13.4431, 144.7700),
}

def get_village_coords(village_text):
    if not village_text:
        return (13.4443, 144.7937)
    key = village_text.lower().strip()
    for k, v in VILLAGE_COORDS.items():
        if k in key or key in k:
            return v
    return (13.4443, 144.7937)

def parse_li_value(li):
    """Extract the span value from a <li>Label: <span>Value</span></li>"""
    span = li.find("span")
    return span.get_text(strip=True) if span else ""

def parse_provider_card(card, board):
    """Parse a div.row.row1 card into a provider dict."""
    h5 = card.find("h5")
    name = h5.get_text(strip=True) if h5 else ""
    # Remove icon text artifacts
    name = re.sub(r'\s+', ' ', name).strip()

    items = card.find_all("li")
    data = {}
    for li in items:
        text = li.get_text(separator=":", strip=True)
        label_span = li.find("span")
        if not label_span:
            continue
        full_text = li.get_text(strip=True)
        # Get label by stripping span value from full text
        val = label_span.get_text(strip=True)
        label = full_text.replace(val, "").strip().rstrip(":").strip().lower()
        data[label] = val

    # Determine specialty: for GBME it's in a separate field, for others use type of provider
    specialty = data.get("specialty", data.get("type of provider", ""))

    status = data.get("license status", "Unknown")
    # Normalize status
    status_class = ""
    status_span = card.find("span", class_=True)
    if status_span:
        classes = status_span.get("class", [])
        for c in classes:
            if c in ["V", "E", "S", "I"]:
                status_class = c

    # Map status to readable
    status_map = {"V": "Valid", "E": "Expired", "S": "Suspended", "I": "Inactive"}
    if status_class in status_map:
        status = status_map[status_class]

    lat, lng = get_village_coords("")  # default center; village not in this data

    return {
        "name": name,
        "board_code": board["code"].upper(),
        "board_name": board["name"],
        "license_type": data.get("type of provider", ""),
        "license_number": data.get("license number", ""),
        "license_status": status,
        "license_expiry": data.get("license expiration date", ""),
        "npi": data.get("npi#", ""),
        "specialty": specialty,
        "village": "",
        "address": "",
        "phone": "",
        "latitude": lat,
        "longitude": lng,
    }

def fetch_board(board, max_pages=5):
    base_url = f"https://web.guamhplo.org/directory/{board['code']}"
    headers = {"User-Agent": "Mozilla/5.0 (compatible; GuamHealthMapper/1.0 research)"}
    all_providers = []

    for page in range(1, max_pages + 1):
        url = base_url if page == 1 else f"{base_url}/page:{page}"
        try:
            resp = requests.get(url, headers=headers, timeout=15)
            if resp.status_code != 200:
                print(f"  [{board['code']}] Page {page}: HTTP {resp.status_code}, stopping")
                break
            soup = BeautifulSoup(resp.text, "html.parser")
            cards = soup.find_all("div", class_="row1")
            if not cards:
                print(f"  [{board['code']}] Page {page}: no cards found, stopping")
                break
            for card in cards:
                p = parse_provider_card(card, board)
                if p["name"]:
                    all_providers.append(p)
            print(f"  [{board['code']}] Page {page}: {len(cards)} providers")
            time.sleep(0.7)
        except Exception as e:
            print(f"  [{board['code']}] Page {page} error: {e}")
            break

    return all_providers

def main():
    all_providers = []
    for board in BOARDS:
        print(f"Fetching {board['name']}...")
        providers = fetch_board(board, max_pages=5)
        all_providers.extend(providers)
        print(f"  -> {len(providers)} total from {board['code']}\n")
        time.sleep(1)

    print(f"Total providers collected: {len(all_providers)}")

    # Assign a unique id
    for i, p in enumerate(all_providers):
        p["id"] = i + 1

    with open("/home/user/workspace/providers_raw.json", "w") as f:
        json.dump(all_providers, f, indent=2)
    print("Saved to providers_raw.json")

    # Print sample
    print("\nSample (first 3):")
    for p in all_providers[:3]:
        print(json.dumps(p, indent=2))

if __name__ == "__main__":
    main()
