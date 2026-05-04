# seed_packages.py
"""
Insert sample 4N/5D packages into the `packages` table.
Run once: python seed_packages.py
"""

from db import get_conn

PACKAGES = [
    ("Paris", "Paris + Versailles & Giverny (4N/5D)", "USD 1400-1900",
     "Louvre;Eiffel;Versailles;Seine cruise;Giverny",
     "Day1:Arrive and Seine stroll;Day2:Louvre & Eiffel;Day3:Versailles full day;Day4:Giverny day trip;Day5:Checkout",
     "sample-tour-listings"),
    ("Tokyo", "Tokyo, Hakone & Kamakura (4N/5D)", "USD 900-1600",
     "Asakusa;Shibuya;Hakone;Kamakura",
     "Day1:Arrive Tokyo;Day2:Asakusa + Shibuya;Day3:Hakone day trip;Day4:Kamakura & Harajuku;Day5:Checkout",
     "sample-tour-listings"),
    ("Jaipur", "Heritage Rajasthan: Jaipur & Pushkar (4N/5D)", "INR 20000-45000",
     "Amber Fort;City Palace;Pushkar;Rajasthani show",
     "Day1:Arrive Jaipur & bazaars;Day2:Amber Fort + City Palace;Day3:Pushkar day trip;Day4:Local markets + show;Day5:Checkout",
     "indian-package-samples"),
    ("Bangkok", "Bangkok & Pattaya (4N/5D)", "USD 300-550",
     "Grand Palace;Wat Pho;Pattaya/Coral Island;Street food",
     "Day1:Arrive & night market;Day2:Grand Palace + Wat Pho;Day3:Pattaya/Coral Island;Day4:Shopping or show;Day5:Checkout",
     "thai-package-samples"),
    ("Dubai", "Dubai Highlights + Abu Dhabi (4N/5D)", "USD 450-900",
     "Burj Khalifa;Desert Safari;Abu Dhabi day trip",
     "Day1:Arrive Dubai & Dubai Mall;Day2:City tour + Jumeirah;Day3:Abu Dhabi day trip;Day4:Desert safari;Day5:Checkout",
     "dubai-package-samples"),
    ("Banff", "Rockies Explorer: Banff & Lake Louise (4N/5D)", "USD 600-1400",
     "Lake Louise;Icefields Parkway;Gondola;Yoho",
     "Day1:Arrive Calgary -> Banff;Day2:Lake Louise & Moraine Lake;Day3:Icefields Parkway;Day4:Yoho or Gondola;Day5:Checkout",
     "canada-rockies-samples"),
    ("Bali", "Bali: Ubud, Beaches & Nusa Penida (4N/5D)", "USD 250-650",
     "Ubud;Kintamani;Nusa Penida;Tanah Lot;Uluwatu",
     "Day1:Arrive & beach time;Day2:Ubud & rice terraces;Day3:Nusa Penida day trip;Day4:Tanah Lot & Uluwatu;Day5:Checkout",
     "balinese-package-samples"),
]

def seed():
    conn = get_conn()
    cur = conn.cursor()
    inserted = 0
    for dest_name, title, price_text, highlights, itinerary, source in PACKAGES:
        # find destination id
        cur.execute("SELECT id FROM destinations WHERE name=?", (dest_name,))
        r = cur.fetchone()
        if not r:
            print(f"[WARN] Destination not found in DB: {dest_name} -- skipping")
            continue
        dest_id = r["id"]
        # avoid duplicates by checking title+destination
        cur.execute("SELECT id FROM packages WHERE destination_id=? AND title=?", (dest_id, title))
        if cur.fetchone():
            continue
        cur.execute("""
            INSERT INTO packages (destination_id,title,price_text,highlights,itinerary,source)
            VALUES (?,?,?,?,?,?)
        """, (dest_id, title, price_text, highlights, itinerary, source))
        inserted += 1
    conn.commit()
    conn.close()
    print(f"Seed complete. {inserted} package(s) inserted.")

if __name__ == "__main__":
    seed()
