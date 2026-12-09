import json
from pathlib import Path
from database.db import get_connection, initialize_database

DATA_DIR = Path(__file__).resolve().parents[1] / "data"

def seed_database(db_path=None):
    doctors = json.loads((DATA_DIR / "doctors.json").read_text(encoding="utf-8"))
    hospital = json.loads((DATA_DIR / "hospital.json").read_text(encoding="utf-8"))
    initialize_database(db_path)
    with get_connection(db_path) as conn:
        for specialty in sorted({d["specialty"] for d in doctors}):
            conn.execute("INSERT OR IGNORE INTO specialties(name) VALUES (?)", (specialty,))
        for doctor in doctors:
            specialty_id = conn.execute(
                "SELECT id FROM specialties WHERE name=?", (doctor["specialty"],)
            ).fetchone()["id"]
            conn.execute(
                "INSERT OR IGNORE INTO doctors(id,name,specialty_id,active) VALUES (?,?,?,1)",
                (doctor["id"], doctor["name"], specialty_id)
            )
            for day in doctor["days"]:
                conn.execute("""
                    INSERT OR IGNORE INTO doctor_availability
                    (doctor_id,weekday,start_time,end_time,slot_minutes)
                    VALUES (?,?,?,?,?)
                """, (doctor["id"], day, doctor["start"], doctor["end"], doctor["slot_minutes"]))
        for key, value in hospital.items():
            if isinstance(value, dict):
                if key == "pharmacy":
                    for pkey, pvalue in value.items():
                        conn.execute("INSERT OR REPLACE INTO pharmacy_information VALUES (?,?)",
                                     (pkey, json.dumps(pvalue)))
            else:
                conn.execute("INSERT OR REPLACE INTO hospital_information VALUES (?,?)",
                             (key, str(value)))
        conn.commit()
