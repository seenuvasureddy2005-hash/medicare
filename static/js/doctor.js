/* ============================================================================
   MediCare – Doctor Portal JavaScript
   ============================================================================ */

const DoctorUI = (() => {
  const esc = MediCare.escapeHtml;

  async function loadDashboard() {
    try {
      const data = await MediCare.api('/api/doctor/dashboard');
      const s = data.stats;
      document.getElementById('doc-stat-today').textContent = s.today_count;
      document.getElementById('doc-stat-upcoming').textContent = s.upcoming_count;
      document.getElementById('doc-stat-pending').textContent = `${s.pending_count} pending approval`;
      document.getElementById('doc-stat-patients').textContent = s.total_patients;
      document.getElementById('doc-stat-completed').textContent = s.completed_count;
      document.getElementById('doc-stat-rx').textContent = `${s.prescription_count} prescriptions issued`;

      const todayBody = document.getElementById('doc-today-tbody');
      todayBody.innerHTML = data.today_appointments.length ? data.today_appointments.map((a) => `
        <tr>
          <td><strong>${esc(a.appointment_time)}</strong></td>
          <td>${esc(a.appointment_code)}</td>
          <td>${esc(a.patient_name)}</td>
          <td><small>${esc(a.reason || '—')}</small></td>
          <td>${MediCare.statusBadge(a.status)}</td>
          <td><a href="/doctor/appointments" class="btn btn-outline btn-sm">Open</a></td>
        </tr>
      `).join('') : `<tr><td colspan="6" class="empty-state">No appointments scheduled for today.</td></tr>`;

      const upBody = document.getElementById('doc-upcoming-tbody');
      upBody.innerHTML = data.upcoming_appointments.length ? data.upcoming_appointments.map((a) => `
        <tr>
          <td>${MediCare.formatDate(a.appointment_date)} · ${esc(a.appointment_time)}</td>
          <td><strong>${esc(a.appointment_code)}</strong></td>
          <td>${esc(a.patient_name)}</td>
          <td><small>${esc(a.reason || '—')}</small></td>
          <td>${MediCare.statusBadge(a.status)}</td>
        </tr>
      `).join('') : `<tr><td colspan="5" class="empty-state">No upcoming appointments yet.</td></tr>`;
    } catch (err) { MediCare.toast(err.message, 'error'); }
  }

  async function initAppointmentsPage() {
    const tbody = document.getElementById('doc-apts-tbody');
    const searchEl = document.getElementById('doc-apt-search');
    const statusEl = document.getElementById('doc-apt-status');
    const dateEl = document.getElementById('doc-apt-date');

    const load = async () => {
      const params = new URLSearchParams({ per_page: 50 });
      if (searchEl.value.trim()) params.set('search', searchEl.value.trim());
      if (statusEl.value) params.set('status', statusEl.value);
      if (dateEl.value) params.set('date', dateEl.value);
      const data = await MediCare.api(`/api/appointments?${params}`);
      const items = data.items || [];
      tbody.innerHTML = items.length ? items.map((a) => `
        <tr>
          <td><strong>${esc(a.appointment_code)}</strong></td>
          <td>${esc(a.patient_name)}<br><small style="color:var(--text-muted)">${esc(a.patient_code)}</small></td>
          <td>${MediCare.formatDate(a.appointment_date)}<br><small>${esc(a.appointment_time)}</small></td>
          <td><small>${esc(a.reason || '—')}</small></td>
          <td>${MediCare.statusBadge(a.status)}</td>
          <td><div class="action-group">
            ${a.status === 'Pending' ? `<button class="btn btn-success btn-sm" data-st="Confirmed" data-id="${a.id}">Confirm</button><button class="btn btn-danger btn-sm" data-st="Rejected" data-id="${a.id}">Reject</button>` : ''}
            ${['Pending', 'Confirmed'].includes(a.status) ? `<button class="btn btn-primary btn-sm" data-consult='${esc(JSON.stringify(a))}'>Consult &amp; Note</button>` : ''}
          </div></td>
        </tr>
      `).join('') : `<tr><td colspan="6" class="empty-state">No appointments found.</td></tr>`;

      tbody.querySelectorAll('[data-st]').forEach((btn) => btn.addEventListener('click', async () => {
        try {
          await MediCare.api(`/api/appointments/${btn.dataset.id}/status`, { method: 'PATCH', body: { status: btn.dataset.st } });
          MediCare.toast(`Appointment ${btn.dataset.st}.`, 'success');
          load();
        } catch (err) { MediCare.toast(err.message, 'error'); }
      }));

      tbody.querySelectorAll('[data-consult]').forEach((btn) => btn.addEventListener('click', () => {
        const a = JSON.parse(btn.dataset.consult);
        document.getElementById('consult-form').reset();
        document.getElementById('consult-title').textContent = `Consultation: ${a.patient_name} (${a.appointment_code})`;
        document.getElementById('c-patient-id').value = a.patient_id;
        document.getElementById('c-appt-id').value = a.id;
        document.getElementById('c-symptoms').value = a.reason || '';
        document.getElementById('c-complete').checked = true;
        MediCare.openModal('consult-modal');
      }));
    };

    document.getElementById('consult-form').addEventListener('submit', async (e) => {
      e.preventDefault();
      try {
        await MediCare.api('/api/doctor/records', {
          method: 'POST',
          body: {
            patient_id: Number(document.getElementById('c-patient-id').value),
            appointment_id: Number(document.getElementById('c-appt-id').value),
            vitals: document.getElementById('c-vitals').value.trim(),
            symptoms: document.getElementById('c-symptoms').value.trim(),
            diagnosis: document.getElementById('c-diagnosis').value.trim(),
            consultation_notes: document.getElementById('c-notes').value.trim(),
            follow_up_date: document.getElementById('c-followup').value || null,
            mark_completed: document.getElementById('c-complete').checked,
          },
        });
        MediCare.toast('Consultation record saved!', 'success');
        MediCare.closeModal('consult-modal');
        load();
      } catch (err) { MediCare.toast(err.message, 'error'); }
    });

    let t;
    searchEl.addEventListener('input', () => { clearTimeout(t); t = setTimeout(load, 260); });
    statusEl.addEventListener('change', load);
    dateEl.addEventListener('change', load);
    load();
  }

  async function initPatientsPage() {
    const tbody = document.getElementById('doc-pats-tbody');
    const searchEl = document.getElementById('doc-pat-search');

    const load = async () => {
      const q = searchEl.value.trim();
      const data = await MediCare.api(`/api/doctor/patients${q ? `?search=${encodeURIComponent(q)}` : ''}`);
      const items = data.items || [];
      tbody.innerHTML = items.length ? items.map((p) => `
        <tr>
          <td><strong>${esc(p.patient_code)}</strong></td>
          <td>${esc(p.full_name)}</td>
          <td>${esc(p.gender || '—')} / ${esc(p.blood_group || '—')}</td>
          <td>${esc(p.phone || '—')}</td>
          <td>${esc(p.allergies || 'None')}</td>
          <td><button class="btn btn-outline btn-sm" data-view="${p.id}">View History</button></td>
        </tr>
      `).join('') : `<tr><td colspan="6" class="empty-state">No assigned patients found.</td></tr>`;

      tbody.querySelectorAll('[data-view]').forEach((btn) => btn.addEventListener('click', async () => {
        try {
          const res = await MediCare.api(`/api/doctor/patients/${btn.dataset.view}`);
          const p = res.patient;
          document.getElementById('pd-title').textContent = `${p.full_name} (${p.patient_code})`;
          const recHtml = res.medical_records.length ? res.medical_records.map((r) => `
            <div style="border:1px solid var(--border);border-radius:10px;padding:0.85rem;margin-bottom:0.65rem;">
              <div style="display:flex;justify-content:space-between;font-size:0.84rem;color:var(--text-muted);">
                <span>${MediCare.formatDate(r.visit_date)} · ${esc(r.doctor_name)}</span>
                <span>${esc(r.vitals)}</span>
              </div>
              <strong style="display:block;margin:0.3rem 0;">Diagnosis: ${esc(r.diagnosis)}</strong>
              <div style="font-size:0.88rem;color:var(--text-secondary);">${esc(r.consultation_notes)}</div>
            </div>
          `).join('') : '<p style="color:var(--text-muted)">No medical records yet.</p>';

          const rxHtml = res.prescriptions.length ? res.prescriptions.map((rx) => `
            <div style="border:1px solid var(--border);border-radius:10px;padding:0.85rem;margin-bottom:0.65rem;">
              <strong>${esc(rx.prescription_code)}</strong> <small style="color:var(--text-muted)">(${MediCare.formatDate(rx.issued_date)})</small>
              <ul style="margin:0.4rem 0 0;padding-left:1.2rem;font-size:0.86rem;">
                ${rx.items.map((it) => `<li>${esc(it.medicine_name)} — ${esc(it.dosage)}, ${esc(it.frequency)} for ${esc(it.duration)}</li>`).join('')}
              </ul>
            </div>
          `).join('') : '<p style="color:var(--text-muted)">No prescriptions yet.</p>';

          document.getElementById('pd-body').innerHTML = `
            <div class="alert alert-info">
              <strong>Blood Group:</strong> ${esc(p.blood_group || '—')} &nbsp;|&nbsp;
              <strong>Allergies:</strong> ${esc(p.allergies || 'None')} &nbsp;|&nbsp;
              <strong>Chronic Conditions:</strong> ${esc(p.chronic_conditions || 'None')}
            </div>
            <h4>Medical Records</h4>${recHtml}
            <h4 style="margin-top:1.1rem;">Prescriptions</h4>${rxHtml}
          `;
          MediCare.openModal('patient-detail-modal');
        } catch (err) { MediCare.toast(err.message, 'error'); }
      }));
    };

    let t;
    searchEl.addEventListener('input', () => { clearTimeout(t); t = setTimeout(load, 260); });
    load();
  }

  async function initPrescriptionsPage() {
    let medicines = [];
    const tbody = document.getElementById('rx-tbody');
    const itemsBox = document.getElementById('rx-items-container');

    const addRow = () => {
      const medOpts = medicines.map((m) => `<option value="${esc(m.name)} ${esc(m.strength)}" data-id="${m.id}"></option>`).join('');
      const div = document.createElement('div');
      div.className = 'form-row rx-row';
      div.style.cssText = 'grid-template-columns:1.5fr 1fr 1.2fr 0.9fr auto;gap:0.5rem;margin-bottom:0.55rem;align-items:center;';
      div.innerHTML = `
        <input class="form-control rx-name" list="med-datalist" placeholder="Medicine name" required>
        <input class="form-control rx-dosage" placeholder="Dosage (1 tab)" required>
        <input class="form-control rx-freq" placeholder="Frequency (2x/day)" value="Twice daily">
        <input class="form-control rx-dur" placeholder="Duration (5 days)" required>
        <button type="button" class="btn btn-danger btn-sm rx-del">&times;</button>
      `;
      div.querySelector('.rx-del').addEventListener('click', () => div.remove());
      itemsBox.appendChild(div);
      if (!document.getElementById('med-datalist')) {
        const dl = document.createElement('datalist');
        dl.id = 'med-datalist';
        dl.innerHTML = medOpts;
        document.body.appendChild(dl);
      }
    };

    const load = async () => {
      const data = await MediCare.api('/api/prescriptions');
      const items = data.items || [];
      tbody.innerHTML = items.length ? items.map((rx) => `
        <tr>
          <td><strong>${esc(rx.prescription_code)}</strong></td>
          <td>${esc(rx.patient_name)}<br><small style="color:var(--text-muted)">${esc(rx.patient_code)}</small></td>
          <td>${MediCare.formatDate(rx.issued_date)}</td>
          <td><ul style="margin:0;padding-left:1rem;font-size:0.84rem;">${rx.items.map((it) => `<li><strong>${esc(it.medicine_name)}</strong> (${esc(it.dosage)}, ${esc(it.frequency)}, ${esc(it.duration)})</li>`).join('')}</ul></td>
          <td><small>${esc(rx.instructions || '—')}</small></td>
        </tr>
      `).join('') : `<tr><td colspan="5" class="empty-state">No prescriptions issued yet.</td></tr>`;
    };

    const preload = async () => {
      const [patRes, medRes] = await Promise.all([
        MediCare.api('/api/doctor/patients', { loader: false }),
        MediCare.api('/api/medicines', { loader: false }),
      ]);
      medicines = medRes.medicines || [];
      document.getElementById('rx-patient').innerHTML = (patRes.items || []).length
        ? patRes.items.map((p) => `<option value="${p.id}">${esc(p.full_name)} (${esc(p.patient_code)})</option>`).join('')
        : `<option value="">No assigned patients</option>`;
    };

    document.getElementById('new-rx-btn').addEventListener('click', () => {
      itemsBox.innerHTML = '';
      addRow();
      document.getElementById('rx-instructions').value = '';
      MediCare.openModal('rx-modal');
    });
    document.getElementById('add-rx-row').addEventListener('click', addRow);

    document.getElementById('rx-form').addEventListener('submit', async (e) => {
      e.preventDefault();
      const rows = [...itemsBox.querySelectorAll('.rx-row')].map((r) => ({
        medicine_name: r.querySelector('.rx-name').value.trim(),
        dosage: r.querySelector('.rx-dosage').value.trim(),
        frequency: r.querySelector('.rx-freq').value.trim(),
        duration: r.querySelector('.rx-dur').value.trim(),
      }));
      try {
        await MediCare.api('/api/prescriptions', {
          method: 'POST',
          body: {
            patient_id: Number(document.getElementById('rx-patient').value),
            instructions: document.getElementById('rx-instructions').value.trim(),
            items: rows,
          },
        });
        MediCare.toast('Prescription issued!', 'success');
        MediCare.closeModal('rx-modal');
        load();
      } catch (err) { MediCare.toast(err.message, 'error'); }
    });

    await preload();
    await load();
  }

  async function initProfilePage() {
    const res = await MediCare.api('/api/doctor/profile');
    const d = res.doctor;
    document.getElementById('doc-profile-meta').innerHTML = `<strong>${esc(d.full_name)}</strong> · ${esc(d.department_name)} · License: ${esc(d.license_number)} · Consultation Fee: ₹${d.consultation_fee}`;
    document.getElementById('dp-phone').value = d.phone;
    document.getElementById('dp-room').value = d.room_number;
    document.getElementById('dp-days').value = d.available_days_str;
    document.getElementById('dp-start').value = d.start_time;
    document.getElementById('dp-end').value = d.end_time;
    document.getElementById('dp-bio').value = d.bio;

    document.getElementById('doc-profile-form').addEventListener('submit', async (e) => {
      e.preventDefault();
      try {
        await MediCare.api('/api/doctor/profile', {
          method: 'PATCH',
          body: {
            phone: document.getElementById('dp-phone').value.trim(),
            room_number: document.getElementById('dp-room').value.trim(),
            available_days: document.getElementById('dp-days').value.trim(),
            start_time: document.getElementById('dp-start').value,
            end_time: document.getElementById('dp-end').value,
            bio: document.getElementById('dp-bio').value.trim(),
          },
        });
        MediCare.toast('Profile updated!', 'success');
      } catch (err) { MediCare.toast(err.message, 'error'); }
    });
  }

  return { loadDashboard, initAppointmentsPage, initPatientsPage, initPrescriptionsPage, initProfilePage };
})();
