import uuid
from datetime import date, datetime, time, timedelta
from database.db import get_connection

class AppointmentError(Exception):
    pass

def _doctor(conn, doctor_id):
    row = conn.execute("""
        SELECT d.id,d.name,s.id AS specialty_id,s.name AS specialty
        FROM doctors d JOIN specialties s ON s.id=d.specialty_id
        WHERE d.id=? AND d.active=1
    """, (doctor_id,)).fetchone()
    if not row:
        raise AppointmentError("The selected doctor could not be found.")
    return row

def list_specialties(db_path=None):
    with get_connection(db_path) as conn:
        return [r["name"] for r in conn.execute("SELECT name FROM specialties ORDER BY name")]

def list_doctors(specialty=None, db_path=None):
    with get_connection(db_path) as conn:
        sql = """SELECT d.id,d.name,s.name AS specialty FROM doctors d
                 JOIN specialties s ON s.id=d.specialty_id WHERE d.active=1"""
        params = ()
        if specialty:
            sql += " AND lower(s.name)=lower(?)"
            params = (specialty,)
        sql += " ORDER BY d.name"
        return [dict(r) for r in conn.execute(sql, params)]

def _slots(conn, doctor_id, date_text):
    try:
        day = date.fromisoformat(date_text)
    except ValueError:
        raise AppointmentError("Please provide a valid date in YYYY-MM-DD format.")
    if day < date.today():
        raise AppointmentError("Appointments cannot be booked for a past date.")
    weekday = day.strftime("%A")
    schedules = conn.execute("""
        SELECT start_time,end_time,slot_minutes FROM doctor_availability
        WHERE doctor_id=? AND weekday=?
    """, (doctor_id, weekday)).fetchall()
    slots = []
    now = datetime.now()
    for schedule in schedules:
        start = datetime.combine(day, time.fromisoformat(schedule["start_time"]))
        end = datetime.combine(day, time.fromisoformat(schedule["end_time"]))
        step = timedelta(minutes=schedule["slot_minutes"])
        current = start
        while current + step <= end:
            slot = current.strftime("%H:%M")
            if current > now:
                occupied = conn.execute("""
                    SELECT 1 FROM appointments
                    WHERE doctor_id=? AND appointment_date=? AND appointment_time=?
                    AND status='Confirmed'
                """, (doctor_id, date_text, slot)).fetchone()
                if not occupied:
                    slots.append(slot)
            current += step
    return slots

def available_slots(doctor_id, date_text, db_path=None):
    with get_connection(db_path) as conn:
        _doctor(conn, doctor_id)
        return _slots(conn, doctor_id, date_text)

def book_appointment(patient_name, patient_contact, doctor_id, date_text, time_text, db_path=None):
    patient_name = (patient_name or "").strip()
    contact = "".join(ch for ch in (patient_contact or "") if ch.isdigit())
    if len(contact) != 10 or not contact[0] in "6789":
        raise AppointmentError("Enter a valid 10-digit Indian mobile number.")
    if not patient_name:
        raise AppointmentError("Patient name is required.")
    try:
        selected_time = time.fromisoformat(time_text).strftime("%H:%M")
    except ValueError:
        raise AppointmentError("Please provide a valid time in HH:MM format.")
    with get_connection(db_path) as conn:
        try:
            conn.execute("BEGIN IMMEDIATE")
            doctor = _doctor(conn, doctor_id)
            slots = _slots(conn, doctor_id, date_text)
            if selected_time not in slots:
                raise AppointmentError("That slot is unavailable. Please choose one of the available slots.")
            appointment_id = str(uuid.uuid4()).upper()
            now = datetime.now().isoformat(timespec="seconds")
            conn.execute("""
                INSERT INTO appointments
                (appointment_id,patient_name,patient_contact,specialty_id,doctor_id,
                 appointment_date,appointment_time,status,created_at,updated_at)
                VALUES (?,?,?,?,?,?,?,'Confirmed',?,?)
            """, (appointment_id, patient_name, contact, doctor["specialty_id"],
                  doctor_id, date_text, selected_time, now, now))
            conn.commit()
            return {"appointment_id":appointment_id,"patient_name":patient_name,
                    "contact":contact,"doctor":doctor["name"],"specialty":doctor["specialty"],
                    "date":date_text,"time":selected_time,"status":"Confirmed"}
        except Exception:
            conn.rollback()
            raise

def get_appointment(appointment_id, db_path=None):
    with get_connection(db_path) as conn:
        row = conn.execute("""
            SELECT a.*,d.name AS doctor,s.name AS specialty
            FROM appointments a JOIN doctors d ON d.id=a.doctor_id
            JOIN specialties s ON s.id=a.specialty_id WHERE upper(a.appointment_id)=upper(?)
        """, (appointment_id.strip(),)).fetchone()
        return dict(row) if row else None

def reschedule_appointment(appointment_id, new_date, new_time, db_path=None):
    with get_connection(db_path) as conn:
        try:
            conn.execute("BEGIN IMMEDIATE")
            row = conn.execute("""
                SELECT * FROM appointments WHERE upper(appointment_id)=upper(?) AND status='Confirmed'
            """, (appointment_id.strip(),)).fetchone()
            if not row:
                raise AppointmentError("No active appointment was found with that ID.")
            slots = _slots(conn, row["doctor_id"], new_date)
            normalized = time.fromisoformat(new_time).strftime("%H:%M")
            if normalized not in slots:
                raise AppointmentError("The requested new slot is unavailable. Your existing booking is unchanged.")
            conn.execute("""
                UPDATE appointments SET appointment_date=?,appointment_time=?,updated_at=?
                WHERE appointment_id=?
            """, (new_date, normalized, datetime.now().isoformat(timespec="seconds"), row["appointment_id"]))
            conn.commit()
            return get_appointment(appointment_id, db_path)
        except Exception:
            conn.rollback()
            raise

def cancel_appointment(appointment_id, db_path=None):
    with get_connection(db_path) as conn:
        cur = conn.execute("""
            UPDATE appointments SET status='Cancelled',updated_at=?
            WHERE upper(appointment_id)=upper(?) AND status='Confirmed'
        """, (datetime.now().isoformat(timespec="seconds"), appointment_id.strip()))
        conn.commit()
        if cur.rowcount == 0:
            raise AppointmentError("No active appointment was found with that ID.")
        return get_appointment(appointment_id, db_path)
