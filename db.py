import sqlite3
DB_FILE = "travel_planner.db"
SAMPLE_DESTINATIONS = [
    ("Paris", "France", "Europe", 4, 120, "culture,romance,art",
     "Iconic city: Eiffel Tower, Louvre, Seine, cafes."),
    ("Tokyo", "Japan", "Asia", 4, 100, "culture,food,shopping,tech",
     "Vibrant city: temples, sushi, neon districts."),
    ("Jaipur", "India", "Asia", 2, 40, "history,architecture,heritage",
     "Pink City: forts, palaces, bazaars."),
    ("Bangkok", "Thailand", "Asia", 2, 35, "food,temples,shopping,nightlife",
     "Street food, temples, river markets."),
    ("Dubai", "UAE", "Middle East", 4, 150, "luxury,shopping,architecture",
     "Modern skyline, desert safaris, malls."),
    ("Banff", "Canada", "North America", 3, 90, "nature,mountains,hiking",
     "Mountain lakes, trails, alpine scenery."),
    ("Bali", "Indonesia", "Asia", 2, 50, "beach,relax,spiritual",
     "Beaches, rice terraces, temples.")
    ]

SAMPLE_ATTRACTIONS = [
    ("Paris", "Eiffel Tower", "landmark", 90, "evening"),
    ("Paris", "Louvre Museum", "museum", 180, "morning"),
    ("Tokyo", "Senso-ji Temple", "temple", 60, "morning"),
    ("Tokyo", "Shibuya Crossing", "sight", 30, "evening"),
    ("Jaipur", "Amber Fort", "fort", 120, "morning"),
    ("Bangkok", "Grand Palace", "temple", 120, "morning"),
    ("Banff", "Lake Louise", "nature", 120, "morning"),
    ("Bali", "Uluwatu Temple", "temple", 90, "sunset"),
    ("Dubai", "Burj Khalifa", "landmark", 90, "evening"),
    ]

def get_conn():
    conn = sqlite3.connect(DB_FILE)
    conn.row_factory = sqlite3.Row
    return conn

def create_tables():
    conn = get_conn()
    cur = conn.cursor()

    cur.execute("""
        CREATE TABLE IF NOT EXISTS destinations (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            name TEXT UNIQUE,
            country TEXT,
            region TEXT,
            avg_cost_level INTEGER,
            avg_price_per_day INTEGER,
            vibe_tags TEXT,
            description TEXT)
    """)

    cur.execute("""
        CREATE TABLE IF NOT EXISTS attractions (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            destination_id INTEGER,
            name TEXT,
            type TEXT,
            duration_minutes INTEGER,
            best_time TEXT,
            FOREIGN KEY(destination_id) REFERENCES destinations(id))""")

    cur.execute("""
        CREATE TABLE IF NOT EXISTS trips (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            name TEXT,
            start_date TEXT,
            end_date TEXT,
            notes TEXT
        )
    """)

    cur.execute("""
        CREATE TABLE IF NOT EXISTS trip_items (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            trip_id INTEGER,
            destination_id INTEGER,
            date TEXT,
            activity_text TEXT,
            seq INTEGER,
            FOREIGN KEY(trip_id) REFERENCES trips(id),
            FOREIGN KEY(destination_id) REFERENCES destinations(id)
        )
    """)

    cur.execute("""
        CREATE TABLE IF NOT EXISTS packages (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            destination_id INTEGER,
            title TEXT,
            price_text TEXT,
            highlights TEXT,
            itinerary TEXT,
            source TEXT,
            FOREIGN KEY(destination_id) REFERENCES destinations(id)
        )
    """)

    conn.commit()
    conn.close()

def seed_sample_data():
    conn = get_conn()
    cur = conn.cursor()
    for name, country, region, cost, price, tags, desc in SAMPLE_DESTINATIONS:
        cur.execute("""
            INSERT OR IGNORE INTO destinations
            (name, country, region, avg_cost_level, avg_price_per_day, vibe_tags, description)
            VALUES (?, ?, ?, ?, ?, ?, ?)
        """, (name, country, region, cost, price, tags, desc))
    conn.commit()

    for dname, aname, atype, dur, best in SAMPLE_ATTRACTIONS:
        cur.execute("SELECT id FROM destinations WHERE name=?", (dname,))
        row = cur.fetchone()
        if row:
            dest_id = row["id"]
            cur.execute("SELECT id FROM attractions WHERE destination_id=? AND name=?", (dest_id, aname))
            if cur.fetchone() is None:
                cur.execute("""
                    INSERT INTO attractions (destination_id, name, type, duration_minutes, best_time)
                    VALUES (?, ?, ?, ?, ?)
                """, (dest_id, aname, atype, dur, best))
    conn.commit()
    conn.close()

# Helper functions used by the UI
def search_destinations(query=None, tags=None, max_cost=None):
    conn = get_conn()
    cur = conn.cursor()
    sql = "SELECT * FROM destinations WHERE 1=1"
    params = []
    if query:
        sql += " AND (name LIKE ? OR country LIKE ? OR description LIKE ?)"
        q = f"%{query}%"
        params += [q, q, q]
    if tags:
        tag_clauses = []
        for t in tags:
            tag_clauses.append("vibe_tags LIKE ?")
            params.append(f"%{t}%")
        if tag_clauses:
            sql += " AND (" + " OR ".join(tag_clauses) + ")"
    if max_cost is not None:
        sql += " AND avg_cost_level <= ?"
        params.append(max_cost)
    cur.execute(sql, params)
    rows = cur.fetchall()
    conn.close()
    return rows

def get_attractions_for_destination(dest_id):
    conn = get_conn()
    cur = conn.cursor()
    cur.execute("SELECT * FROM attractions WHERE destination_id=? ORDER BY id", (dest_id,))
    rows = cur.fetchall()
    conn.close()
    return rows

def create_trip(name, start_date, end_date, notes=""):
    conn = get_conn()
    cur = conn.cursor()
    cur.execute("INSERT INTO trips (name,start_date,end_date,notes) VALUES (?,?,?,?)",
                (name, start_date, end_date, notes))
    trip_id = cur.lastrowid
    conn.commit()
    conn.close()
    return trip_id

def add_trip_item(trip_id, destination_id, date, activity_text, seq):
    conn = get_conn()
    cur = conn.cursor()
    cur.execute("INSERT INTO trip_items (trip_id,destination_id,date,activity_text,seq) VALUES (?,?,?,?,?)",
                (trip_id, destination_id, date, activity_text, seq))
    conn.commit()
    conn.close()

def get_trip(trip_id):
    conn = get_conn()
    cur = conn.cursor()
    cur.execute("SELECT * FROM trips WHERE id=?", (trip_id,))
    trip = cur.fetchone()
    cur.execute("""
        SELECT ti.*, d.name as destination_name
        FROM trip_items ti
        JOIN destinations d ON ti.destination_id = d.id
        WHERE ti.trip_id=?
        ORDER BY ti.date, ti.seq
    """, (trip_id,))
    items = cur.fetchall()
    conn.close()
    return trip, items

def get_destination_by_name(name):
    conn = get_conn()
    cur = conn.cursor()
    cur.execute("SELECT * FROM destinations WHERE name=?", (name,))
    r = cur.fetchone()
    conn.close()
    return r

def get_packages_for_destination(dest_id):
    conn = get_conn()
    cur = conn.cursor()
    cur.execute("SELECT * FROM packages WHERE destination_id=? ORDER BY id", (dest_id,))
    rows = cur.fetchall()
    conn.close()
    return rows

if __name__ == "__main__":
    create_tables()
    seed_sample_data()
    print("Database and sample data ready (file: {}).".format(DB_FILE))
