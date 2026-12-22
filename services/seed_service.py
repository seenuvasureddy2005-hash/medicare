"""Idempotent fictional demo data seeder for MediCare.

All accounts, names, phone numbers, and clinical records are strictly fictional.
Users should change initial passwords immediately for any shared environment.
"""

from datetime import date, timedelta
from decimal import Decimal

from models import (
    Appointment,
    Bill,
    ContactMessage,
    Department,
    Doctor,
    MedicalRecord,
    Medicine,
    Patient,
    Payment,
    Prescription,
    PrescriptionItem,
    Receptionist,
    User,
    db,
    utcnow,
)
from models.appointment import make_slot_key


def _next_weekday(base: date, offset_days: int) -> date:
    """Return a Mon-Fri date at least `offset_days` from base."""
    d = base + timedelta(days=offset_days)
    while d.weekday() >= 5:  # Skip Saturday/Sunday
        d += timedelta(days=1)
    return d


def seed_demo_data() -> dict:
    """Populate database with realistic fictional demo records if empty."""
    if User.query.filter_by(email="admin@medicare.local").first():
        return {"seeded": False, "message": "Demo data already exists."}

    today = date.today()

    # 1. Admin User
    admin = User(
        email="admin@medicare.local",
        role="admin",
        full_name="Dr. Rajesh Kulkarni",
        phone="+91 98450 10001",
        is_active=True,
    )
    admin.set_password("Admin@123")
    db.session.add(admin)

    # 2. Departments (6 featured departments)
    dept_defs = [
        ("Cardiology", "CARD", "Comprehensive heart care including diagnostics, ECG, echocardiography, and preventive cardiology.", "2nd Floor, Block A", "heart"),
        ("Neurology", "NEUR", "Specialized evaluation and treatment for brain, spine, migraine, and nerve disorders.", "3rd Floor, Block A", "brain"),
        ("Orthopedics", "ORTH", "Joint care, sports injuries, fracture rehabilitation, and spine consultations.", "2nd Floor, Block B", "bone"),
        ("Pediatrics", "PEDI", "Compassionate healthcare for infants, children, and adolescents including immunizations.", "1st Floor, Block C", "baby"),
        ("Dermatology", "DERM", "Clinical skin, hair, and allergy diagnostics with evidence-based treatments.", "1st Floor, Block B", "sparkle"),
        ("General Medicine", "GENM", "Primary consultations, preventive health checkups, diabetes, and internal medicine care.", "Ground Floor, Block A", "stethoscope"),
    ]
    departments = {}
    for name, code, desc, floor, icon in dept_defs:
        dept = Department(name=name, code=code, description=desc, floor_location=floor, icon_name=icon, is_active=True)
        db.session.add(dept)
        departments[code] = dept
    db.session.flush()

    # 3. Doctors (4 doctors across departments)
    doctor_defs = [
        (
            "dr.ananya@medicare.local", "Doctor@123", "Dr. Ananya Sharma", "+91 98450 20001",
            "CARD", "MC-CARD-1024", "Senior Interventional Cardiologist",
            "MBBS, MD (Medicine), DM (Cardiology)", 14, Decimal("900.00"),
            "Mon,Tue,Wed,Thu,Fri", "09:00", "17:00", 30, "A-204",
            "Specialist in preventive cardiology, heart rhythm disorders, and non-invasive cardiac diagnostics.",
        ),
        (
            "dr.vikram@medicare.local", "Doctor@123", "Dr. Vikram Nair", "+91 98450 20002",
            "NEUR", "MC-NEUR-2048", "Consultant Neurologist",
            "MBBS, MD, DM (Neurology)", 11, Decimal("850.00"),
            "Mon,Tue,Wed,Thu,Fri", "09:30", "16:30", 30, "A-312",
            "Experienced in treating chronic migraines, stroke rehabilitation, epilepsy, and movement disorders.",
        ),
        (
            "dr.meera@medicare.local", "Doctor@123", "Dr. Meera Iyer", "+91 98450 20003",
            "PEDI", "MC-PEDI-3091", "Lead Pediatrician",
            "MBBS, MD (Pediatrics)", 9, Decimal("650.00"),
            "Mon,Tue,Wed,Thu,Fri,Sat", "09:00", "16:00", 30, "C-108",
            "Dedicated to child growth monitoring, respiratory care, nutrition guidance, and vaccination schedules.",
        ),
        (
            "dr.rohan@medicare.local", "Doctor@123", "Dr. Rohan Deshmukh", "+91 98450 20004",
            "ORTH", "MC-ORTH-4120", "Orthopedic Surgeon",
            "MBBS, MS (Orthopedics)", 12, Decimal("800.00"),
            "Mon,Tue,Wed,Thu,Fri", "10:00", "17:00", 30, "B-215",
            "Focuses on sports injury management, arthroscopy, knee preservation, and ergonomic spine care.",
        ),
    ]
    doctors = {}
    for (
        email, pwd, name, phone, dcode, lic, spec, qual, exp, fee,
        days, start_t, end_t, dur, room, bio,
    ) in doctor_defs:
        u = User(email=email, role="doctor", full_name=name, phone=phone, is_active=True)
        u.set_password(pwd)
        db.session.add(u)
        db.session.flush()
        doc = Doctor(
            user_id=u.id,
            department_id=departments[dcode].id,
            license_number=lic,
            specialization=spec,
            qualification=qual,
            experience_years=exp,
            consultation_fee=fee,
            available_days=days,
            start_time=start_t,
            end_time=end_t,
            slot_duration_minutes=dur,
            room_number=room,
            bio=bio,
            is_active=True,
        )
        db.session.add(doc)
        doctors[dcode] = doc
    db.session.flush()

    # 4. Receptionist
    rec_user = User(
        email="reception@medicare.local",
        role="receptionist",
        full_name="Priya Menon",
        phone="+91 98450 30001",
        is_active=True,
    )
    rec_user.set_password("Staff@123")
    db.session.add(rec_user)
    db.session.flush()
    receptionist = Receptionist(
        user_id=rec_user.id,
        employee_code="EMP-REC-001",
        shift="Morning (8 AM – 4 PM)",
        desk_location="Main Lobby Desk 1",
        hire_date=today - timedelta(days=420),
        is_active=True,
    )
    db.session.add(receptionist)

    # 5. Sample Patients (5 fictional patients)
    patient_defs = [
        ("aarav.patel@medicare.local", "Patient@123", "Aarav Patel", "+91 98450 40001", date(1990, 5, 14), "Male", "O+", "14 MG Road, Bengaluru", "Kavita Patel", "+91 98450 40091", "Penicillin", "Mild Hypertension"),
        ("sneha.reddy@medicare.local", "Patient@123", "Sneha Reddy", "+91 98450 40002", date(1995, 11, 22), "Female", "A+", "88 Koramangala 4th Block, Bengaluru", "Suresh Reddy", "+91 98450 40092", "None", "Seasonal Migraine"),
        ("karthik.verma@medicare.local", "Patient@123", "Karthik Verma", "+91 98450 40003", date(1984, 3, 8), "Male", "B+", "27 Jayanagar 3rd Block, Bengaluru", "Neha Verma", "+91 98450 40093", "Dust", "None"),
        ("divya.joshi@medicare.local", "Patient@123", "Divya Joshi", "+91 98450 40004", date(2016, 7, 19), "Female", "AB+", "52 Whitefield Main Road, Bengaluru", "Manoj Joshi", "+91 98450 40094", "Peanuts", "Mild Asthma"),
        ("arjun.rao@medicare.local", "Patient@123", "Arjun Rao", "+91 98450 40005", date(1978, 9, 30), "Male", "O-", "19 HSR Layout Sector 2, Bengaluru", "Lakshmi Rao", "+91 98450 40095", "Sulfa drugs", "Knee Osteoarthritis"),
    ]
    patients = []
    for idx, (email, pwd, name, phone, dob, gender, bg, addr, ec_name, ec_phone, alg, cond) in enumerate(patient_defs, start=1):
        u = User(email=email, role="patient", full_name=name, phone=phone, is_active=True)
        u.set_password(pwd)
        db.session.add(u)
        db.session.flush()
        p = Patient(
            user_id=u.id,
            patient_code=f"PAT-{today.year}-{idx:04d}",
            date_of_birth=dob,
            gender=gender,
            blood_group=bg,
            address=addr,
            emergency_contact_name=ec_name,
            emergency_contact_phone=ec_phone,
            allergies=alg,
            chronic_conditions=cond,
        )
        db.session.add(p)
        patients.append(p)
    db.session.flush()

    # 6. Medicine Catalog
    med_defs = [
        ("Paracetamol", "Acetaminophen", "Analgesic", "Tablet", "500mg", Decimal("3.50"), 800),
        ("Amlodipine", "Amlodipine Besylate", "Antihypertensive", "Tablet", "5mg", Decimal("8.00"), 450),
        ("Atorvastatin", "Atorvastatin Calcium", "Lipid Lowering", "Tablet", "10mg", Decimal("12.00"), 380),
        ("Sumatriptan", "Sumatriptan Succinate", "Anti-Migraine", "Tablet", "50mg", Decimal("28.00"), 200),
        ("Pantoprazole", "Pantoprazole Sodium", "Antacid", "Tablet", "40mg", Decimal("11.00"), 600),
        ("Azithromycin", "Azithromycin", "Antibiotic", "Tablet", "500mg", Decimal("24.00"), 260),
        ("Ibuprofen", "Ibuprofen", "Anti-Inflammatory", "Tablet", "400mg", Decimal("5.00"), 520),
        ("Cetirizine", "Cetirizine HCl", "Antihistamine", "Tablet", "10mg", Decimal("4.00"), 700),
        ("Salbutamol Syrup", "Albuterol Sulfate", "Bronchodilator", "Syrup", "2mg/5ml", Decimal("65.00"), 120),
        ("Vitamin D3", "Cholecalciferol", "Supplement", "Capsule", "60000 IU", Decimal("32.00"), 350),
    ]
    meds = {}
    for name, gen, cat, form, strength, price, stock in med_defs:
        m = Medicine(
            name=name, generic_name=gen, category=cat, form=form,
            strength=strength, unit_price=price, stock_quantity=stock, is_active=True,
        )
        db.session.add(m)
        meds[name] = m
    db.session.flush()

    # 7. Appointments (past completed, today confirmed, upcoming pending/confirmed, 1 cancelled)
    d_past_1 = today - timedelta(days=6)
    d_past_2 = today - timedelta(days=3)
    d_next_1 = _next_weekday(today, 1)
    d_next_2 = _next_weekday(today, 2)
    d_next_3 = _next_weekday(today, 3)

    apt_defs = [
        (patients[0], doctors["CARD"], d_past_1, "10:00", "Completed", "Routine blood pressure check and ECG review", "Patient arrived on time."),
        (patients[1], doctors["NEUR"], d_past_2, "11:00", "Completed", "Recurring throbbing headaches for two weeks", "Follow-up recommended in 4 weeks."),
        (patients[0], doctors["CARD"], today, "10:30", "Confirmed", "Follow-up on hypertension medication response", "Morning slot confirmed."),
        (patients[2], doctors["ORTH"], today, "11:30", "Confirmed", "Lower back stiffness after jogging", "Walk-in confirmed via desk."),
        (patients[3], doctors["PEDI"], d_next_1, "10:00", "Pending", "Seasonal cough and routine wellness checkup", ""),
        (patients[4], doctors["ORTH"], d_next_2, "14:00", "Confirmed", "Right knee pain assessment", "Bring previous X-ray report."),
        (patients[1], doctors["CARD"], d_next_3, "15:00", "Pending", "Preventive heart screening consultation", ""),
        (patients[2], doctors["NEUR"], d_next_1, "14:30", "Cancelled", "Mild neck tension consultation", "Rescheduled by patient."),
    ]
    appointments = []
    for idx, (pat, doc, adate, atime, status, reason, note) in enumerate(apt_defs, start=1):
        slot_key = make_slot_key(doc.id, adate.isoformat(), atime) if status in ("Pending", "Confirmed", "Completed") else None
        apt = Appointment(
            appointment_code=f"APT-{today.year}-{idx:05d}",
            patient_id=pat.id,
            doctor_id=doc.id,
            department_id=doc.department_id,
            appointment_date=adate,
            appointment_time=atime,
            active_slot_key=slot_key,
            status=status,
            reason=reason,
            staff_notes=note or None,
            booked_by_user_id=pat.user_id,
        )
        db.session.add(apt)
        appointments.append(apt)
    db.session.flush()

    # 8. Medical Records (for completed appointments)
    rec1 = MedicalRecord(
        patient_id=patients[0].id,
        doctor_id=doctors["CARD"].id,
        appointment_id=appointments[0].id,
        visit_date=d_past_1,
        symptoms="Occasional morning fatigue and borderline elevated BP readings at home.",
        diagnosis="Stage 1 Essential Hypertension (Controlled)",
        consultation_notes="ECG normal sinus rhythm. Advised DASH diet, 30-min daily brisk walk, and reduced sodium intake.",
        vitals="BP: 136/86 mmHg, HR: 74 bpm, Temp: 98.4°F, SpO2: 99%",
        follow_up_date=today,
    )
    rec2 = MedicalRecord(
        patient_id=patients[1].id,
        doctor_id=doctors["NEUR"].id,
        appointment_id=appointments[1].id,
        visit_date=d_past_2,
        symptoms="Unilateral pulsating headache with mild photophobia lasting 6-8 hours.",
        diagnosis="Migraine without Aura",
        consultation_notes="Neurological exam normal. Maintain headache diary, ensure hydration and regular sleep cycle.",
        vitals="BP: 118/76 mmHg, HR: 70 bpm, Temp: 98.2°F, SpO2: 99%",
        follow_up_date=today + timedelta(days=28),
    )
    db.session.add_all([rec1, rec2])
    db.session.flush()

    # 9. Prescriptions & Items
    rx1 = Prescription(
        prescription_code=f"RX-{today.year}-0001",
        patient_id=patients[0].id,
        doctor_id=doctors["CARD"].id,
        appointment_id=appointments[0].id,
        medical_record_id=rec1.id,
        issued_date=d_past_1,
        instructions="Monitor blood pressure twice weekly and keep a log for your next visit.",
    )
    rx1.items = [
        PrescriptionItem(medicine_id=meds["Amlodipine"].id, medicine_name="Amlodipine 5mg", dosage="1 Tablet", frequency="Once daily (morning)", duration="30 days", notes="Take after breakfast"),
        PrescriptionItem(medicine_id=meds["Atorvastatin"].id, medicine_name="Atorvastatin 10mg", dosage="1 Tablet", frequency="Once daily (night)", duration="30 days", notes="Take after dinner"),
    ]
    rx2 = Prescription(
        prescription_code=f"RX-{today.year}-0002",
        patient_id=patients[1].id,
        doctor_id=doctors["NEUR"].id,
        appointment_id=appointments[1].id,
        medical_record_id=rec2.id,
        issued_date=d_past_2,
        instructions="Avoid prolonged screen strain and skip triggers such as skipped meals.",
    )
    rx2.items = [
        PrescriptionItem(medicine_id=meds["Sumatriptan"].id, medicine_name="Sumatriptan 50mg", dosage="1 Tablet", frequency="At headache onset (SOS)", duration="10 days", notes="Max 2 tablets in 24 hours"),
        PrescriptionItem(medicine_id=meds["Pantoprazole"].id, medicine_name="Pantoprazole 40mg", dosage="1 Tablet", frequency="Once daily before breakfast", duration="10 days", notes="Empty stomach"),
    ]
    db.session.add_all([rx1, rx2])
    db.session.flush()

    # 10. Bills & Payments
    bill1 = Bill(
        bill_number=f"INV-{today.year}-00001",
        patient_id=patients[0].id,
        appointment_id=appointments[0].id,
        consultation_fee=Decimal("900.00"),
        medicine_charges=Decimal("600.00"),
        lab_charges=Decimal("450.00"),
        other_charges=Decimal("0.00"),
        discount=Decimal("100.00"),
        tax_amount=Decimal("0.00"),
        total_amount=Decimal("1850.00"),
        paid_amount=Decimal("1850.00"),
        status="Paid",
        notes="Cardiology consultation, ECG panel, and 30-day prescription.",
        generated_by_user_id=rec_user.id,
        issued_date=d_past_1,
        due_date=d_past_1 + timedelta(days=15),
    )
    bill2 = Bill(
        bill_number=f"INV-{today.year}-00002",
        patient_id=patients[1].id,
        appointment_id=appointments[1].id,
        consultation_fee=Decimal("850.00"),
        medicine_charges=Decimal("390.00"),
        lab_charges=Decimal("0.00"),
        other_charges=Decimal("0.00"),
        discount=Decimal("0.00"),
        tax_amount=Decimal("0.00"),
        total_amount=Decimal("1240.00"),
        paid_amount=Decimal("500.00"),
        status="Partially Paid",
        notes="Neurology consultation and initial pharmacy dispense.",
        generated_by_user_id=rec_user.id,
        issued_date=d_past_2,
        due_date=d_past_2 + timedelta(days=15),
    )
    bill3 = Bill(
        bill_number=f"INV-{today.year}-00003",
        patient_id=patients[4].id,
        appointment_id=appointments[5].id,
        consultation_fee=Decimal("800.00"),
        medicine_charges=Decimal("0.00"),
        lab_charges=Decimal("700.00"),
        other_charges=Decimal("0.00"),
        discount=Decimal("0.00"),
        tax_amount=Decimal("0.00"),
        total_amount=Decimal("1500.00"),
        paid_amount=Decimal("0.00"),
        status="Unpaid",
        notes="Orthopedic consultation and pre-visit knee X-ray booking.",
        generated_by_user_id=rec_user.id,
        issued_date=today,
        due_date=today + timedelta(days=15),
    )
    db.session.add_all([bill1, bill2, bill3])
    db.session.flush()

    pay1 = Payment(
        receipt_number=f"RCP-{today.year}-00001",
        bill_id=bill1.id,
        amount=Decimal("1850.00"),
        payment_method="UPI",
        transaction_reference="UPI-MC-20260001",
        payment_status="Completed",
        notes="Paid in full at reception.",
        recorded_by_user_id=rec_user.id,
        payment_date=utcnow() - timedelta(days=6),
    )
    pay2 = Payment(
        receipt_number=f"RCP-{today.year}-00002",
        bill_id=bill2.id,
        amount=Decimal("500.00"),
        payment_method="Card",
        transaction_reference="CARD-MC-20260002",
        payment_status="Completed",
        notes="Initial partial payment.",
        recorded_by_user_id=rec_user.id,
        payment_date=utcnow() - timedelta(days=3),
    )
    db.session.add_all([pay1, pay2])

    # 11. Sample contact message
    db.session.add(
        ContactMessage(
            full_name="Ritu Kapoor",
            email="ritu.kapoor@example.local",
            phone="+91 98450 55512",
            subject="Corporate Annual Health Checkup",
            message="Hello, please share available executive health checkup packages for a team of 25.",
            is_read=False,
        )
    )

    db.session.commit()
    return {
        "seeded": True,
        "message": "Demo data created successfully.",
        "counts": {
            "departments": Department.query.count(),
            "doctors": Doctor.query.count(),
            "patients": Patient.query.count(),
            "appointments": Appointment.query.count(),
            "bills": Bill.query.count(),
        },
    }
