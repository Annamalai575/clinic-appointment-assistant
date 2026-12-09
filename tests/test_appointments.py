from datetime import date, timedelta
import pytest
from services.appointment_service import (
    book_appointment, available_slots, get_appointment, reschedule_appointment,
    cancel_appointment, AppointmentError
)

def next_weekday(target_weekday):
    d = date.today() + timedelta(days=1)
    while d.strftime("%A") != target_weekday:
        d += timedelta(days=1)
    return d.isoformat()

def test_successful_booking(db_path):
    day = next_weekday("Monday")
    slots = available_slots(1, day, db_path)
    record = book_appointment("Test Patient","9876543210",1,day,slots[0],db_path)
    assert record["status"] == "Confirmed"
    assert get_appointment(record["appointment_id"],db_path)["patient_name"] == "Test Patient"

def test_duplicate_slot_prevented(db_path):
    day = next_weekday("Monday")
    slot = available_slots(1,day,db_path)[0]
    book_appointment("Patient One","9876543210",1,day,slot,db_path)
    with pytest.raises(AppointmentError):
        book_appointment("Patient Two","9876543211",1,day,slot,db_path)

def test_unavailable_slot(db_path):
    with pytest.raises(AppointmentError):
        book_appointment("Patient","9876543210",1,next_weekday("Monday"),"23:30",db_path)

def test_reschedule_success(db_path):
    day1 = next_weekday("Monday")
    slot1 = available_slots(1,day1,db_path)[0]
    record = book_appointment("Patient","9876543210",1,day1,slot1,db_path)
    day2 = next_weekday("Tuesday")
    slot2 = available_slots(1,day2,db_path)[0]
    changed = reschedule_appointment(record["appointment_id"],day2,slot2,db_path)
    assert changed["appointment_id"] == record["appointment_id"]
    assert changed["appointment_date"] == day2

def test_reschedule_unavailable_keeps_original(db_path):
    day = next_weekday("Monday")
    slot = available_slots(1,day,db_path)[0]
    record = book_appointment("Patient","9876543210",1,day,slot,db_path)
    with pytest.raises(AppointmentError):
        reschedule_appointment(record["appointment_id"],day,"23:30",db_path)
    assert get_appointment(record["appointment_id"],db_path)["appointment_date"] == day

def test_cancel_and_status(db_path):
    day = next_weekday("Monday")
    slot = available_slots(1,day,db_path)[0]
    record = book_appointment("Patient","9876543210",1,day,slot,db_path)
    cancelled = cancel_appointment(record["appointment_id"],db_path)
    assert cancelled["status"] == "Cancelled"
    assert get_appointment(record["appointment_id"],db_path)["status"] == "Cancelled"

def test_invalid_contact(db_path):
    day = next_weekday("Monday")
    slot = available_slots(1,day,db_path)[0]
    with pytest.raises(AppointmentError):
        book_appointment("Patient","123",1,day,slot,db_path)
