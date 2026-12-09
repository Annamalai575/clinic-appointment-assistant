PRAGMA foreign_keys = ON;
CREATE TABLE IF NOT EXISTS specialties (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    name TEXT NOT NULL UNIQUE
);
CREATE TABLE IF NOT EXISTS doctors (
    id INTEGER PRIMARY KEY,
    name TEXT NOT NULL,
    specialty_id INTEGER NOT NULL REFERENCES specialties(id),
    active INTEGER NOT NULL DEFAULT 1
);
CREATE TABLE IF NOT EXISTS doctor_availability (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    doctor_id INTEGER NOT NULL REFERENCES doctors(id),
    weekday TEXT NOT NULL,
    start_time TEXT NOT NULL,
    end_time TEXT NOT NULL,
    slot_minutes INTEGER NOT NULL DEFAULT 30,
    UNIQUE(doctor_id, weekday, start_time, end_time)
);
CREATE TABLE IF NOT EXISTS appointments (
    appointment_id TEXT PRIMARY KEY,
    patient_name TEXT NOT NULL,
    patient_contact TEXT NOT NULL,
    specialty_id INTEGER NOT NULL REFERENCES specialties(id),
    doctor_id INTEGER NOT NULL REFERENCES doctors(id),
    appointment_date TEXT NOT NULL,
    appointment_time TEXT NOT NULL,
    status TEXT NOT NULL CHECK(status IN ('Confirmed','Cancelled')),
    created_at TEXT NOT NULL,
    updated_at TEXT NOT NULL,
    UNIQUE(doctor_id, appointment_date, appointment_time, status)
);
CREATE INDEX IF NOT EXISTS idx_appointments_date_doctor
ON appointments(doctor_id, appointment_date);
CREATE TABLE IF NOT EXISTS hospital_information (
    key TEXT PRIMARY KEY,
    value TEXT NOT NULL
);
CREATE TABLE IF NOT EXISTS pharmacy_information (
    key TEXT PRIMARY KEY,
    value TEXT NOT NULL
);
