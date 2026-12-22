"""Doctor authorization, profile, and clinical record API tests."""

from models import Patient
from tests.conftest import login_as


def test_doctor_can_only_access_assigned_patients(app, client):
    with app.app_context():
        # Aarav Patel is assigned to Dr. Ananya (Cardiology)
        aarav = Patient.query.join(Patient.user).filter_by(email="aarav.patel@medicare.local").first()
        # Arjun Rao is ONLY assigned to Dr. Rohan (Orthopedics)
        arjun = Patient.query.join(Patient.user).filter_by(email="arjun.rao@medicare.local").first()
        aarav_id, arjun_id = aarav.id, arjun.id

    login_as(client, "dr.ananya@medicare.local", "Doctor@123")

    assert client.get(f"/api/doctor/patients/{aarav_id}").status_code == 200
    assert client.get(f"/api/doctor/patients/{arjun_id}").status_code == 403


def test_doctor_public_search_and_filter(client):
    res = client.get("/api/public/doctors?search=Cardiology")
    assert res.status_code == 200
    docs = res.get_json()["doctors"]
    assert len(docs) >= 1
    # Ensure private fields are not exposed publicly
    assert "license_number" not in docs[0]
    assert "email" not in docs[0]


def test_admin_can_create_and_deactivate_doctor(client):
    login_as(client, "admin@medicare.local", "Admin@123")
    depts = client.get("/api/admin/departments").get_json()["items"]
    create_res = client.post("/api/admin/doctors", json={
        "full_name": "Dr. Kavya Rao",
        "email": "dr.kavya@medicare.local",
        "department_id": depts[0]["id"],
        "license_number": "MC-TEST-9901",
        "specialization": "Consultant Physician",
        "qualification": "MBBS, MD",
        "experience_years": 7,
        "consultation_fee": 750,
    })
    assert create_res.status_code == 201
    doc_id = create_res.get_json()["doctor"]["id"]

    del_res = client.delete(f"/api/admin/doctors/{doc_id}")
    assert del_res.status_code == 200
