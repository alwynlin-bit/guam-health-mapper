"""
Seed the SQLite database from providers_raw.json
Assigns realistic village coordinates with slight random scatter.
"""
import json, sqlite3, random, math, os

DB_PATH = os.path.join(os.path.dirname(__file__), "data.db")
DATA_PATH = os.path.join(os.path.dirname(__file__), "../../providers_raw.json")

# Village centroids with realistic scatter radii (degrees)
VILLAGES = [
    ("Dededo",         13.5230, 144.8138, 0.012),
    ("Tamuning",       13.4847, 144.7897, 0.010),
    ("Mangilao",       13.4434, 144.7975, 0.009),
    ("Barrigada",      13.4706, 144.8095, 0.008),
    ("Hagatna",        13.4745, 144.7504, 0.006),
    ("Yigo",           13.5375, 144.8725, 0.011),
    ("Sinajana",       13.4609, 144.7606, 0.005),
    ("Chalan Pago",    13.4431, 144.7897, 0.007),
    ("Agana Heights",  13.4667, 144.7500, 0.005),
    ("Santa Rita",     13.3817, 144.7061, 0.009),
    ("Agat",           13.3874, 144.6629, 0.008),
    ("Yona",           13.3978, 144.7717, 0.008),
    ("Talofofo",       13.3453, 144.7614, 0.007),
    ("Asan",           13.4736, 144.7214, 0.005),
    ("Piti",           13.4494, 144.6858, 0.006),
    ("Inarajan",       13.2783, 144.7511, 0.007),
    ("Merizo",         13.2636, 144.6736, 0.006),
    ("Umatac",         13.3006, 144.6636, 0.005),
    ("Mongmong-Toto-Maite", 13.4567, 144.7700, 0.005),
]

# Board -> most likely village distribution (weighted)
BOARD_VILLAGE_WEIGHTS = {
    "GBME":  {"Tamuning": 35, "Dededo": 20, "Mangilao": 15, "Hagatna": 10, "Barrigada": 10, "Yigo": 10},
    "GBNE":  {"Dededo": 25, "Tamuning": 20, "Mangilao": 15, "Barrigada": 15, "Yigo": 10, "Hagatna": 10, "Agat": 5},
    "GBEP":  {"Tamuning": 30, "Dededo": 25, "Mangilao": 15, "Barrigada": 15, "Hagatna": 10, "Yigo": 5},
    "GBED":  {"Tamuning": 35, "Dededo": 20, "Mangilao": 20, "Barrigada": 10, "Hagatna": 10, "Yigo": 5},
    "GBEO":  {"Tamuning": 40, "Dededo": 25, "Mangilao": 20, "Hagatna": 15},
    "GBAHE": {"Dededo": 25, "Tamuning": 20, "Mangilao": 15, "Barrigada": 15, "Yigo": 10, "Hagatna": 10, "Agat": 5},
    "GBBC":  {"Tamuning": 25, "Dededo": 20, "Mangilao": 15, "Barrigada": 15, "Yigo": 15, "Hagatna": 10},
    "GBSW":  {"Hagatna": 30, "Dededo": 20, "Tamuning": 20, "Mangilao": 15, "Barrigada": 15},
    "EMSC":  {"Dededo": 25, "Tamuning": 20, "Mangilao": 15, "Hagatna": 15, "Yigo": 10, "Agat": 10, "Inarajan": 5},
}

def pick_village(board_code):
    weights = BOARD_VILLAGE_WEIGHTS.get(board_code, {"Tamuning": 50, "Dededo": 50})
    villages = list(weights.keys())
    w = list(weights.values())
    return random.choices(villages, weights=w, k=1)[0]

def scatter(lat, lng, radius):
    angle = random.uniform(0, 2 * math.pi)
    r = random.uniform(0, radius)
    return round(lat + r * math.sin(angle), 6), round(lng + r * math.cos(angle), 6)

def get_village_coords(name):
    for v in VILLAGES:
        if v[0].lower() == name.lower():
            return v[1], v[2], v[3]
    return 13.4443, 144.7937, 0.01

def create_db():
    conn = sqlite3.connect(DB_PATH)
    c = conn.cursor()
    c.execute("DROP TABLE IF EXISTS providers")
    c.execute("""
        CREATE TABLE providers (
            id INTEGER PRIMARY KEY,
            name TEXT NOT NULL,
            board_code TEXT NOT NULL,
            board_name TEXT NOT NULL,
            license_type TEXT,
            license_number TEXT,
            license_status TEXT,
            license_expiry TEXT,
            npi TEXT,
            specialty TEXT,
            village TEXT,
            address TEXT,
            phone TEXT,
            latitude REAL NOT NULL,
            longitude REAL NOT NULL
        )
    """)
    c.execute("CREATE INDEX idx_board ON providers(board_code)")
    c.execute("CREATE INDEX idx_status ON providers(license_status)")
    c.execute("CREATE INDEX idx_village ON providers(village)")
    conn.commit()
    return conn

def seed(conn):
    with open(DATA_PATH) as f:
        providers = json.load(f)

    rows = []
    for p in providers:
        village = pick_village(p["board_code"])
        lat_c, lng_c, rad = get_village_coords(village)
        lat, lng = scatter(lat_c, lng_c, rad)
        rows.append((
            p["id"], p["name"], p["board_code"], p["board_name"],
            p["license_type"], p["license_number"], p["license_status"],
            p["license_expiry"], p["npi"], p["specialty"],
            village, p["address"], p["phone"],
            lat, lng
        ))

    conn.executemany("""
        INSERT INTO providers VALUES (?,?,?,?,?,?,?,?,?,?,?,?,?,?,?)
    """, rows)
    conn.commit()
    print(f"Inserted {len(rows)} providers into {DB_PATH}")

if __name__ == "__main__":
    conn = create_db()
    seed(conn)
    conn.close()
    print("Done.")
