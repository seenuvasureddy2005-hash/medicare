"""Patient profile isolation and self-service API tests."""

from models import Bill, Patient
from tests.conftest import login_as


def test_patient_cannot_access_other_patient_bill(app, client):
    with app.app_context():
        sneha = Patient.query.join(Patient.user).filter_by(email="sneha.reddy@medicare.local").first()
        sneha_bill = Bill.query.filter_by(patient_id=sneha.id).first()
        assert sneha_bill is not None
        sneha_bill_id = sneha_bill.id

    login_as(client, "aarav.patel@medicare.local", "Patient@123")
    res = client.get(f"/api/bills/{sneha_bill_id}")
    assert res.status_code == 403


def test_patient_profile_update_and_dashboard(client):
    login_as(client, "aarav.patel@medicare.local", "Patient@123")

    dash = client.get("/api/patient/dashboard")
    assert dash.status_code == 200
    assert dash.get_json()["success"] is True

    upd = client.patch("/api/patient/profile", json={
        "phone": "+91 98450 44444",
        "allergies": "Penicillin, Pollen",
    })
    assert upd.status_code == 200
    assert upd.get_json()["patient"]["allergies"] == "Penicillin, Pollen"
