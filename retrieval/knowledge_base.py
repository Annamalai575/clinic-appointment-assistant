import json
from pathlib import Path
from database.db import get_connection

HOSPITAL_PATH = Path(__file__).resolve().parents[1] / "data" / "hospital.json"

def load_hospital():
    return json.loads(HOSPITAL_PATH.read_text(encoding="utf-8"))

def retrieve_hospital_info(topic):
    data = load_hospital()
    pharmacy = data["pharmacy"]
    topic = topic.lower()
    if topic in ("hospital_location","hospital_directions"):
        return {"name":data["hospital_name"],"address":data["address"],
                "landmarks":data["landmarks"],"directions":data["directions"],
                "parking":data["parking"]}
    if topic == "hospital_hours":
        return {"working_hours":data["working_hours"]}
    if topic == "pharmacy_availability":
        return {"available":pharmacy["available"],"location":pharmacy["location"]}
    if topic == "pharmacy_hours":
        return {"hours":pharmacy["hours"]}
    if topic == "pharmacy_sunday_hours":
        return {"sunday_open":pharmacy["sunday_open"],"hours":pharmacy["hours"]}
    if topic == "appointment_requirements":
        return {"requirements":data["appointment_requirements"]}
    return None

def doctor_schedule(doctor_id, db_path=None):
    with get_connection(db_path) as conn:
        rows = conn.execute("""
            SELECT d.name,s.name AS specialty,a.weekday,a.start_time,a.end_time
            FROM doctors d JOIN specialties s ON s.id=d.specialty_id
            JOIN doctor_availability a ON a.doctor_id=d.id WHERE d.id=?
            ORDER BY CASE a.weekday WHEN 'Monday' THEN 1 WHEN 'Tuesday' THEN 2
            WHEN 'Wednesday' THEN 3 WHEN 'Thursday' THEN 4 WHEN 'Friday' THEN 5
            WHEN 'Saturday' THEN 6 ELSE 7 END
        """, (doctor_id,)).fetchall()
        return [dict(r) for r in rows]
