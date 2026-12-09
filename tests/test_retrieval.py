from retrieval.knowledge_base import retrieve_hospital_info
from services.appointment_service import list_specialties, list_doctors

def test_hospital_location():
    info = retrieve_hospital_info("hospital_location")
    assert "address" in info

def test_pharmacy_info():
    assert retrieve_hospital_info("pharmacy_availability")["available"] is True
    assert "hours" in retrieve_hospital_info("pharmacy_hours")

def test_specialties_and_doctors(db_path):
    assert "Cardiology" in list_specialties(db_path)
    assert list_doctors("Cardiology",db_path)
