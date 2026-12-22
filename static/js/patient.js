/* ============================================================================
   MediCare – Patient Portal JavaScript
   ============================================================================ */

const PatientUI = (() => {
  const esc = MediCare.escapeHtml;

  async function loadDashboard() {
    try {
      const data = await MediCare.api('/api/patient/dashboard');
      const s = data.stats;
      document.getElementById('pat-stat-upcoming').textContent = s.upcoming_count;
      document.getElementById('pat-stat-total').textContent = `${s.total_appointments} total visits`;
      document.getElementById('pat-stat-records').textContent = s.medical_records;
      document.getElementById('pat-stat-rx').textContent = s.prescriptions;
      document.getElementById('pat-stat-due').textContent = MediCare.formatCurrency(s.balance_due);

      const tbody = document.getElementById('pat-upcoming-tbody');
      tbody.innerHTML = data.upcoming_appointments.length ? data.upcoming_appointments.map((a) => `
        <tr>
          <td><strong>${esc(a.appointment_code)}</strong></td>
          <td>${esc(a.doctor_name)}</td>
          <td>${esc(a.department_name)}</td>
          <td>${MediCare.formatDate(a.appointment_date)} · ${esc(a.appointment_time)}</td>
          <td>${MediCare.statusBadge(a.status)}</td>
          <td><button class="btn btn-danger btn-sm" data-cancel="${a.id}">Cancel</button></td>
        </tr>
      `).join('') : `<tr><td colspan="6" class="empty-state">No upcoming appointments. <a href="/patient/book">Book one now</a>.</td></tr>`;

      tbody.querySelectorAll('[data-cancel]').forEach((btn) => btn.addEventListener('click', async () => {
        const ok = await MediCare.confirmDialog('Cancel Appointment', 'Are you sure you want to cancel this appointment?');
        if (!ok) return;
        await MediCare.api(`/api/appointments/${btn.dataset.cancel}/status`, { method: 'PATCH', body: { status: 'Cancelled' } });
        MediCare.toast('Appointment cancelled.', 'success');
        loadDashboard();
      }));

      const rxBox = document.getElementById('pat-recent-rx');
      rxBox.innerHTML = data.recent_prescriptions.length ? data.recent_prescriptions.map((rx) => `
        <div style="border:1px solid var(--border);border-radius:12px;padding:0.9rem 1rem;margin-bottom:0.7rem;">
          <div style="display:flex;justify-content:space-between;flex-wrap:wrap;gap:0.5rem;">
            <strong>${esc(rx.prescription_code)} — ${esc(rx.doctor_name)}</strong>
            <small style="color:var(--text-muted)">${MediCare.formatDate(rx.issued_date)}</small>
          </div>
          <ul style="margin:0.45rem 0 0;padding-left:1.2rem;font-size:0.86rem;">
            ${rx.items.map((i) => `<li>${esc(i.medicine_name)} — ${esc(i.dosage)}, ${esc(i.frequency)} (${esc(i.duration)})</li>`).join('')}
          </ul>
        </div>
      `).join('') : '<p style="color:var(--text-muted);margin:0;">No prescriptions issued yet.</p>';
    } catch (err) { MediCare.toast(err.message, 'error'); }
  }

  async function initDoctorsPage() {
    const grid = document.getElementById('pdoc-grid');
    const searchEl = document.getElementById('pdoc-search');
    const deptEl = document.getElementById('pdoc-dept');

    const deptRes = await MediCare.api('/api/public/departments', { loader: false });
    deptEl.innerHTML = `<option value="">All Departments</option>` +
      (deptRes.departments || []).map((d) => `<option value="${d.id}">${esc(d.name)}</option>`).join('');

    const load = async () => {
      const params = new URLSearchParams();
      if (searchEl.value.trim()) params.set('search', searchEl.value.trim());
      if (deptEl.value) params.set('department_id', deptEl.value);
      const data = await MediCare.api(`/api/public/doctors?${params}`);
      const docs = data.doctors || [];
      grid.innerHTML = docs.length ? docs.map((d) => `
        <div class="card doctor-card">
          <div class="doctor-avatar">${esc(MediCare.initials(d.full_name))}</div>
          <span class="doctor-dept-pill">${esc(d.department_name)}</span>
          <h3>${esc(d.full_name)}</h3>
          <p style="font-size:0.86rem;margin-bottom:0.4rem;">${esc(d.specialization)}</p>
          <ul class="doctor-info-list">
            <li><strong>Experience:</strong> ${d.experience_years} years</li>
            <li><strong>Fee:</strong> ₹${Number(d.consultation_fee).toFixed(0)}</li>
            <li><strong>Days:</strong> ${esc(d.available_days_str)}</li>
            <li><strong>Hours:</strong> ${esc(d.start_time)}–${esc(d.end_time)}</li>
          </ul>
          <a href="/patient/book?doctor_id=${d.id}" class="btn btn-primary btn-sm">Book Slot</a>
        </div>
      `).join('') : `<div class="empty-state" style="grid-column:1/-1;"><h3>No doctors match your search</h3></div>`;
    };

    let t;
    searchEl.addEventListener('input', () => { clearTimeout(t); t = setTimeout(load, 260); });
    deptEl.addEventListener('change', load);
    load();
  }

  async function initBookPage() {
    const deptEl = document.getElementById('book-dept');
    const docEl = document.getElementById('book-doctor');
    const dateEl = document.getElementById('book-date');
    const timeEl = document.getElementById('book-time');
    const slotsBox = document.getElementById('book-slots-container');
    const docCard = document.getElementById('book-doctor-card');
    const alertBox = document.getElementById('book-alert');

    const todayIso = new Date().toISOString().split('T')[0];
    dateEl.min = todayIso;
    // Default to tomorrow if weekday else next Monday
    const nextD = new Date();
    nextD.setDate(nextD.getDate() + 1);
    if (nextD.getDay() === 0) nextD.setDate(nextD.getDate() + 1);
    if (nextD.getDay() === 6) nextD.setDate(nextD.getDate() + 2);
    dateEl.value = nextD.toISOString().split('T')[0];

    const [deptRes, docRes] = await Promise.all([
      MediCare.api('/api/public/departments', { loader: false }),
      MediCare.api('/api/public/doctors', { loader: false }),
    ]);
    const allDepts = deptRes.departments || [];
    const allDocs = docRes.doctors || [];

    deptEl.innerHTML = `<option value="">Choose department...</option>` +
      allDepts.map((d) => `<option value="${d.id}">${esc(d.name)}</option>`).join('');

    const renderDocs = (deptId, preselectId = null) => {
      const filtered = deptId ? allDocs.filter((d) => String(d.department_id) === String(deptId)) : allDocs;
      docEl.innerHTML = `<option value="">Choose doctor...</option>` +
        filtered.map((d) => `<option value="${d.id}">${esc(d.full_name)} — ${esc(d.specialization)} (₹${d.consultation_fee})</option>`).join('');
      if (preselectId) docEl.value = String(preselectId);
      updateDoctorCard();
    };

    const updateDoctorCard = () => {
      const d = allDocs.find((x) => String(x.id) === String(docEl.value));
      if (!d) { docCard.style.display = 'none'; return; }
      docCard.style.display = 'block';
      docCard.innerHTML = `<strong>${esc(d.full_name)}</strong> (${esc(d.department_name)}) · Fee: <strong>₹${d.consultation_fee}</strong> · Available: ${esc(d.available_days_str)} (${esc(d.start_time)}–${esc(d.end_time)}) · Room: ${esc(d.room_number || 'OPD')}`;
    };

    const loadSlots = async () => {
      timeEl.value = '';
      if (!docEl.value || !dateEl.value) {
        slotsBox.innerHTML = 'Select a doctor and date to view available slots.';
        return;
      }
      slotsBox.innerHTML = 'Checking live availability...';
      try {
        const res = await MediCare.api(`/api/appointments/slots?doctor_id=${docEl.value}&date=${dateEl.value}`, { loader: false });
        if (!res.available_day) {
          slotsBox.innerHTML = `<div class="alert alert-error" style="margin:0;">${esc(res.reason)}</div>`;
          return;
        }
        const slots = res.slots || [];
        if (!slots.length) {
          slotsBox.innerHTML = 'No slots configured for this day.';
          return;
        }
        slotsBox.innerHTML = `<div class="slot-grid">` + slots.map((s) => `
          <button type="button" class="slot-btn" data-time="${esc(s.time)}" ${s.available ? '' : 'disabled'}>${esc(s.label)}</button>
        `).join('') + `</div>`;
        slotsBox.querySelectorAll('.slot-btn:not(:disabled)').forEach((btn) => {
          btn.addEventListener('click', () => {
            slotsBox.querySelectorAll('.slot-btn').forEach((b) => b.classList.remove('selected'));
            btn.classList.add('selected');
            timeEl.value = btn.dataset.time;
          });
        });
      } catch (err) {
        slotsBox.innerHTML = `<div class="alert alert-error" style="margin:0;">${esc(err.message)}</div>`;
      }
    };

    deptEl.addEventListener('change', () => { renderDocs(deptEl.value); loadSlots(); });
    docEl.addEventListener('change', () => { updateDoctorCard(); loadSlots(); });
    dateEl.addEventListener('change', loadSlots);

    // Preselect doctor from URL query string if coming from landing page
    const params = new URLSearchParams(window.location.search);
    const preDocId = params.get('doctor_id');
    if (preDocId) {
      const targetDoc = allDocs.find((d) => String(d.id) === String(preDocId));
      if (targetDoc) {
        deptEl.value = String(targetDoc.department_id);
        renderDocs(targetDoc.department_id, targetDoc.id);
        await loadSlots();
      } else {
        renderDocs('');
      }
    } else {
      renderDocs('');
    }

    document.getElementById('book-form').addEventListener('submit', async (e) => {
      e.preventDefault();
      alertBox.innerHTML = '';
      if (!timeEl.value) {
        alertBox.innerHTML = `<div class="alert alert-error">Please select an available time slot.</div>`;
        return;
      }
      try {
        const res = await MediCare.api('/api/appointments', {
          method: 'POST',
          body: {
            doctor_id: Number(docEl.value),
            appointment_date: dateEl.value,
            appointment_time: timeEl.value,
            reason: document.getElementById('book-reason').value.trim(),
          },
        });
        MediCare.toast(res.message, 'success');
        setTimeout(() => { window.location.href = '/patient/appointments'; }, 600);
      } catch (err) {
        alertBox.innerHTML = `<div class="alert alert-error">${esc(err.message)}</div>`;
        loadSlots();
      }
    });
  }

  async function initAppointmentsPage() {
    const tbody = document.getElementById('papt-tbody');
    const statusEl = document.getElementById('papt-status');

    const load = async () => {
      const st = statusEl.value;
      const data = await MediCare.api(`/api/appointments?per_page=50${st ? `&status=${encodeURIComponent(st)}` : ''}`);
      const items = data.items || [];
      tbody.innerHTML = items.length ? items.map((a) => `
        <tr>
          <td><strong>${esc(a.appointment_code)}</strong></td>
          <td>${esc(a.doctor_name)}<br><small style="color:var(--text-muted)">${esc(a.department_name)}</small></td>
          <td>${MediCare.formatDate(a.appointment_date)}<br><small>${esc(a.appointment_time)}</small></td>
          <td><small>${esc(a.reason || '—')}</small></td>
          <td>₹${Number(a.consultation_fee).toFixed(0)}</td>
          <td>${MediCare.statusBadge(a.status)}</td>
          <td>${['Pending', 'Confirmed'].includes(a.status) ? `<button class="btn btn-danger btn-sm" data-cancel="${a.id}">Cancel</button>` : '—'}</td>
        </tr>
      `).join('') : `<tr><td colspan="7" class="empty-state">No appointments found.</td></tr>`;

      tbody.querySelectorAll('[data-cancel]').forEach((btn) => btn.addEventListener('click', async () => {
        const ok = await MediCare.confirmDialog('Cancel Appointment', 'This will free up the doctor\'s time slot. Proceed?');
        if (!ok) return;
        try {
          await MediCare.api(`/api/appointments/${btn.dataset.cancel}/status`, { method: 'PATCH', body: { status: 'Cancelled' } });
          MediCare.toast('Appointment cancelled.', 'success');
          load();
        } catch (err) { MediCare.toast(err.message, 'error'); }
      }));
    };

    statusEl.addEventListener('change', load);
    load();
  }

  async function initRecordsPage() {
    const data = await MediCare.api('/api/patient/records');
    const recBox = document.getElementById('pat-records-list');
    recBox.innerHTML = data.records.length ? data.records.map((r) => `
      <div style="border:1px solid var(--border);border-radius:12px;padding:1rem;margin-bottom:0.8rem;">
        <div style="display:flex;justify-content:space-between;flex-wrap:wrap;gap:0.5rem;font-size:0.85rem;color:var(--text-muted);">
          <span><strong>${esc(r.doctor_name)}</strong> (${esc(r.department_name)})</span>
          <span>${MediCare.formatDate(r.visit_date)}</span>
        </div>
        <h4 style="margin:0.4rem 0;color:var(--brand-navy);">Diagnosis: ${esc(r.diagnosis)}</h4>
        ${r.vitals ? `<p style="font-size:0.84rem;margin:0.2rem 0;"><strong>Vitals:</strong> ${esc(r.vitals)}</p>` : ''}
        ${r.symptoms ? `<p style="font-size:0.88rem;margin:0.2rem 0;"><strong>Symptoms:</strong> ${esc(r.symptoms)}</p>` : ''}
        ${r.consultation_notes ? `<p style="font-size:0.88rem;margin:0.2rem 0;"><strong>Notes:</strong> ${esc(r.consultation_notes)}</p>` : ''}
        ${r.follow_up_date ? `<p style="font-size:0.84rem;margin:0.35rem 0 0;color:var(--brand);"><strong>Follow-up:</strong> ${MediCare.formatDate(r.follow_up_date)}</p>` : ''}
      </div>
    `).join('') : '<div class="empty-state"><p>No medical records available yet.</p></div>';

    const rxBox = document.getElementById('pat-rx-list');
    rxBox.innerHTML = data.prescriptions.length ? data.prescriptions.map((rx) => `
      <div style="border:1px solid var(--border);border-radius:12px;padding:1rem;margin-bottom:0.8rem;">
        <div style="display:flex;justify-content:space-between;flex-wrap:wrap;gap:0.5rem;">
          <strong>${esc(rx.prescription_code)} — ${esc(rx.doctor_name)}</strong>
          <small style="color:var(--text-muted)">Issued ${MediCare.formatDate(rx.issued_date)}</small>
        </div>
        <ul style="margin:0.55rem 0;padding-left:1.25rem;font-size:0.89rem;">
          ${rx.items.map((it) => `<li><strong>${esc(it.medicine_name)}</strong> — ${esc(it.dosage)}, ${esc(it.frequency)} for <strong>${esc(it.duration)}</strong> ${it.notes ? `(${esc(it.notes)})` : ''}</li>`).join('')}
        </ul>
        ${rx.instructions ? `<p style="font-size:0.85rem;color:var(--text-secondary);margin:0;"><em>Advice: ${esc(rx.instructions)}</em></p>` : ''}
      </div>
    `).join('') : '<div class="empty-state"><p>No prescriptions issued yet.</p></div>';
  }

  async function initBillsPage() {
    const [bRes, pRes] = await Promise.all([
      MediCare.api('/api/bills?per_page=50'),
      MediCare.api('/api/patient/payments', { loader: false }),
    ]);
    const bBody = document.getElementById('pbill-tbody');
    bBody.innerHTML = bRes.items.length ? bRes.items.map((b) => `
      <tr>
        <td><strong>${esc(b.bill_number)}</strong></td>
        <td>${MediCare.formatDate(b.issued_date)}</td>
        <td>${MediCare.formatCurrency(b.consultation_fee)}</td>
        <td>${MediCare.formatCurrency(b.medicine_charges + b.lab_charges + b.other_charges)}</td>
        <td>${MediCare.formatCurrency(b.total_amount)}</td>
        <td>${MediCare.formatCurrency(b.paid_amount)}</td>
        <td><strong>${MediCare.formatCurrency(b.balance_due)}</strong></td>
        <td>${MediCare.statusBadge(b.status)}</td>
      </tr>
    `).join('') : `<tr><td colspan="8" class="empty-state">No bills found.</td></tr>`;

    const pBody = document.getElementById('ppay-tbody');
    pBody.innerHTML = pRes.items.length ? pRes.items.map((p) => `
      <tr>
        <td><strong>${esc(p.receipt_number)}</strong></td>
        <td>${esc(p.bill_number)}</td>
        <td><span class="badge badge-role">${esc(p.payment_method)}</span></td>
        <td><strong>${MediCare.formatCurrency(p.amount)}</strong></td>
        <td>${MediCare.formatDate(p.payment_date)}</td>
      </tr>
    `).join('') : `<tr><td colspan="5" class="empty-state">No payments recorded yet.</td></tr>`;
  }

  async function initProfilePage() {
    const res = await MediCare.api('/api/patient/profile');
    const p = res.patient;
    document.getElementById('pat-profile-meta').innerHTML = `Patient ID: <strong>${esc(p.patient_code)}</strong> · Email: <strong>${esc(p.email)}</strong>`;
    document.getElementById('pp-name').value = p.full_name;
    document.getElementById('pp-phone').value = p.phone;
    document.getElementById('pp-dob').value = p.date_of_birth || '';
    document.getElementById('pp-gender').value = p.gender;
    document.getElementById('pp-blood').value = p.blood_group;
    document.getElementById('pp-ec-name').value = p.emergency_contact_name;
    document.getElementById('pp-ec-phone').value = p.emergency_contact_phone;
    document.getElementById('pp-allergies').value = p.allergies;
    document.getElementById('pp-conditions').value = p.chronic_conditions;
    document.getElementById('pp-address').value = p.address;

    document.getElementById('pat-profile-form').addEventListener('submit', async (e) => {
      e.preventDefault();
      try {
        await MediCare.api('/api/patient/profile', {
          method: 'PATCH',
          body: {
            full_name: document.getElementById('pp-name').value.trim(),
            phone: document.getElementById('pp-phone').value.trim(),
            date_of_birth: document.getElementById('pp-dob').value || null,
            gender: document.getElementById('pp-gender').value,
            blood_group: document.getElementById('pp-blood').value,
            emergency_contact_name: document.getElementById('pp-ec-name').value.trim(),
            emergency_contact_phone: document.getElementById('pp-ec-phone').value.trim(),
            allergies: document.getElementById('pp-allergies').value.trim(),
            chronic_conditions: document.getElementById('pp-conditions').value.trim(),
            address: document.getElementById('pp-address').value.trim(),
          },
        });
        MediCare.toast('Profile saved!', 'success');
      } catch (err) { MediCare.toast(err.message, 'error'); }
    });
  }

  return {
    loadDashboard,
    initDoctorsPage,
    initBookPage,
    initAppointmentsPage,
    initRecordsPage,
    initBillsPage,
    initProfilePage,
  };
})();
