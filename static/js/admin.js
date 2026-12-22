/* ============================================================================
   MediCare – Admin Portal JavaScript (Real REST API Integration)
   ============================================================================ */

const AdminUI = (() => {
  const esc = MediCare.escapeHtml;

  function renderPagination(elId, data, onPage) {
    const el = document.getElementById(elId);
    if (!el) return;
    const total = data.total || 0;
    const page = data.page || 1;
    const pages = data.pages || 1;
    el.innerHTML = `
      <span>Page ${page} of ${Math.max(1, pages)} (${total} records)</span>
      <div class="pagination-btns">
        <button class="btn btn-outline btn-sm" ${page <= 1 ? 'disabled' : ''} id="${elId}-prev">Previous</button>
        <button class="btn btn-outline btn-sm" ${page >= pages ? 'disabled' : ''} id="${elId}-next">Next</button>
      </div>
    `;
    const prev = document.getElementById(`${elId}-prev`);
    const next = document.getElementById(`${elId}-next`);
    if (prev && page > 1) prev.addEventListener('click', () => onPage(page - 1));
    if (next && page < pages) next.addEventListener('click', () => onPage(page + 1));
  }

  async function loadDashboard() {
    try {
      const data = await MediCare.api('/api/admin/stats');
      const s = data.stats;
      document.getElementById('stat-patients').textContent = s.total_patients;
      document.getElementById('stat-doctors').textContent = s.total_doctors;
      document.getElementById('stat-depts').textContent = `${s.total_departments} active departments`;
      document.getElementById('stat-appts').textContent = s.total_appointments;
      document.getElementById('stat-appts-sub').textContent = `${s.today_appointments} today · ${s.pending_appointments} pending`;
      document.getElementById('stat-revenue').textContent = MediCare.formatCurrency(s.total_collected);
      document.getElementById('stat-pending-rev').textContent = `Pending: ${MediCare.formatCurrency(s.pending_revenue)}`;

      const tbody = document.getElementById('recent-appts-body');
      const rows = data.recent_appointments || [];
      if (!rows.length) {
        tbody.innerHTML = `<tr><td colspan="5" class="empty-state">No appointments yet.</td></tr>`;
      } else {
        tbody.innerHTML = rows.map((a) => `
          <tr>
            <td><strong>${esc(a.appointment_code)}</strong></td>
            <td>${esc(a.patient_name)}</td>
            <td>${esc(a.doctor_name)}</td>
            <td>${MediCare.formatDate(a.appointment_date)} · ${esc(a.appointment_time)}</td>
            <td>${MediCare.statusBadge(a.status)}</td>
          </tr>
        `).join('');
      }

      const barBox = document.getElementById('admin-status-bars');
      const sc = s.status_counts || {};
      const total = Math.max(1, s.total_appointments);
      barBox.innerHTML = ['Pending', 'Confirmed', 'Completed', 'Cancelled', 'Rejected'].map((st) => {
        const count = sc[st] || 0;
        const pct = Math.round((count / total) * 100);
        return `<div class="bar-row"><div class="bar-meta"><span>${st}</span><strong>${count} (${pct}%)</strong></div><div class="bar-track"><div class="bar-fill" style="width:${pct}%"></div></div></div>`;
      }).join('');
    } catch (err) {
      MediCare.toast(err.message, 'error');
    }
  }

  async function initDoctorsPage() {
    let page = 1;
    let depts = [];
    const tbody = document.getElementById('doctors-tbody');
    const searchEl = document.getElementById('doc-search');
    const deptFilter = document.getElementById('doc-dept-filter');
    const deptSelect = document.getElementById('doc-department');

    const loadDepts = async () => {
      const res = await MediCare.api('/api/admin/departments', { loader: false });
      depts = res.items || [];
      const opts = depts.map((d) => `<option value="${d.id}">${esc(d.name)}</option>`).join('');
      deptFilter.innerHTML = `<option value="">All Departments</option>${opts}`;
      deptSelect.innerHTML = opts;
    };

    const load = async (p = 1) => {
      page = p;
      const params = new URLSearchParams({ page, per_page: 10 });
      if (searchEl.value.trim()) params.set('search', searchEl.value.trim());
      if (deptFilter.value) params.set('department_id', deptFilter.value);
      const data = await MediCare.api(`/api/admin/doctors?${params}`);
      const items = data.items || [];
      tbody.innerHTML = items.length ? items.map((d) => `
        <tr>
          <td><strong>${esc(d.full_name)}</strong><br><small style="color:var(--text-muted)">${esc(d.specialization)}</small></td>
          <td>${esc(d.department_name)}</td>
          <td>${esc(d.license_number)}</td>
          <td>${d.experience_years} yrs · ₹${d.consultation_fee}</td>
          <td><small>${esc(d.available_days_str)}<br>${esc(d.start_time)}–${esc(d.end_time)}</small></td>
          <td>${MediCare.statusBadge(d.is_active ? 'Active' : 'Inactive')}</td>
          <td><div class="action-group">
            <button class="btn btn-outline btn-sm" data-edit='${esc(JSON.stringify(d))}'>Edit</button>
            <button class="btn ${d.is_active ? 'btn-danger' : 'btn-success'} btn-sm" data-toggle="${d.id}" data-active="${d.is_active ? 1 : 0}">${d.is_active ? 'Deactivate' : 'Activate'}</button>
          </div></td>
        </tr>
      `).join('') : `<tr><td colspan="7" class="empty-state">No doctors found.</td></tr>`;

      tbody.querySelectorAll('[data-edit]').forEach((btn) => btn.addEventListener('click', () => {
        const d = JSON.parse(btn.getAttribute('data-edit'));
        document.getElementById('doctor-modal-title').textContent = 'Edit Doctor';
        document.getElementById('doc-id').value = d.id;
        document.getElementById('doc-name').value = d.full_name;
        document.getElementById('doc-email').value = d.email;
        document.getElementById('doc-email').disabled = true;
        document.getElementById('doc-password-group').style.display = 'none';
        document.getElementById('doc-phone').value = d.phone;
        document.getElementById('doc-department').value = d.department_id;
        document.getElementById('doc-license').value = d.license_number;
        document.getElementById('doc-license').disabled = true;
        document.getElementById('doc-spec').value = d.specialization;
        document.getElementById('doc-qual').value = d.qualification;
        document.getElementById('doc-exp').value = d.experience_years;
        document.getElementById('doc-fee').value = d.consultation_fee;
        document.getElementById('doc-days').value = d.available_days_str;
        document.getElementById('doc-room').value = d.room_number;
        document.getElementById('doc-start').value = d.start_time;
        document.getElementById('doc-end').value = d.end_time;
        document.getElementById('doc-bio').value = d.bio;
        MediCare.openModal('doctor-modal');
      }));

      tbody.querySelectorAll('[data-toggle]').forEach((btn) => btn.addEventListener('click', async () => {
        const isActive = btn.dataset.active === '1';
        const ok = await MediCare.confirmDialog(isActive ? 'Deactivate Doctor' : 'Activate Doctor', `Are you sure you want to ${isActive ? 'deactivate' : 'activate'} this doctor account?`);
        if (!ok) return;
        await MediCare.api(`/api/admin/doctors/${btn.dataset.toggle}`, { method: 'PATCH', body: { is_active: !isActive } });
        MediCare.toast('Doctor status updated.', 'success');
        load(page);
      }));

      renderPagination('doctors-pagination', data, load);
    };

    document.getElementById('add-doctor-btn').addEventListener('click', () => {
      document.getElementById('doctor-form').reset();
      document.getElementById('doctor-modal-title').textContent = 'Add Doctor';
      document.getElementById('doc-id').value = '';
      document.getElementById('doc-email').disabled = false;
      document.getElementById('doc-license').disabled = false;
      document.getElementById('doc-password-group').style.display = 'block';
      MediCare.openModal('doctor-modal');
    });

    document.getElementById('doctor-form').addEventListener('submit', async (e) => {
      e.preventDefault();
      const id = document.getElementById('doc-id').value;
      const body = {
        full_name: document.getElementById('doc-name').value.trim(),
        email: document.getElementById('doc-email').value.trim(),
        phone: document.getElementById('doc-phone').value.trim(),
        department_id: Number(document.getElementById('doc-department').value),
        license_number: document.getElementById('doc-license').value.trim(),
        specialization: document.getElementById('doc-spec').value.trim(),
        qualification: document.getElementById('doc-qual').value.trim(),
        experience_years: Number(document.getElementById('doc-exp').value || 0),
        consultation_fee: Number(document.getElementById('doc-fee').value || 0),
        available_days: document.getElementById('doc-days').value.trim(),
        room_number: document.getElementById('doc-room').value.trim(),
        start_time: document.getElementById('doc-start').value,
        end_time: document.getElementById('doc-end').value,
        bio: document.getElementById('doc-bio').value.trim(),
      };
      if (!id) body.password = document.getElementById('doc-password').value;
      try {
        await MediCare.api(id ? `/api/admin/doctors/${id}` : '/api/admin/doctors', { method: id ? 'PUT' : 'POST', body });
        MediCare.toast(id ? 'Doctor updated!' : 'Doctor added!', 'success');
        MediCare.closeModal('doctor-modal');
        load(id ? page : 1);
      } catch (err) { MediCare.toast(err.message, 'error'); }
    });

    let t;
    searchEl.addEventListener('input', () => { clearTimeout(t); t = setTimeout(() => load(1), 280); });
    deptFilter.addEventListener('change', () => load(1));
    await loadDepts();
    await load(1);
  }

  async function initPatientsPage() {
    let page = 1;
    const tbody = document.getElementById('patients-tbody');
    const searchEl = document.getElementById('pat-search');

    const load = async (p = 1) => {
      page = p;
      const params = new URLSearchParams({ page, per_page: 10 });
      if (searchEl.value.trim()) params.set('search', searchEl.value.trim());
      const data = await MediCare.api(`/api/admin/patients?${params}`);
      const items = data.items || [];
      tbody.innerHTML = items.length ? items.map((pt) => `
        <tr>
          <td><strong>${esc(pt.patient_code)}</strong></td>
          <td>${esc(pt.full_name)}</td>
          <td><small>${esc(pt.email)}<br>${esc(pt.phone || '—')}</small></td>
          <td>${esc(pt.gender || '—')} / ${esc(pt.blood_group || '—')}</td>
          <td>${esc(pt.allergies || 'None')}</td>
          <td>${MediCare.statusBadge(pt.is_active ? 'Active' : 'Inactive')}</td>
          <td><button class="btn btn-outline btn-sm" data-edit='${esc(JSON.stringify(pt))}'>Edit</button></td>
        </tr>
      `).join('') : `<tr><td colspan="7" class="empty-state">No patients found.</td></tr>`;

      tbody.querySelectorAll('[data-edit]').forEach((btn) => btn.addEventListener('click', () => {
        const pt = JSON.parse(btn.dataset.edit);
        document.getElementById('patient-modal-title').textContent = 'Edit Patient';
        document.getElementById('pat-id').value = pt.id;
        document.getElementById('pat-name').value = pt.full_name;
        document.getElementById('pat-email').value = pt.email;
        document.getElementById('pat-email').disabled = true;
        document.getElementById('pat-phone').value = pt.phone;
        document.getElementById('pat-dob').value = pt.date_of_birth || '';
        document.getElementById('pat-gender').value = pt.gender;
        document.getElementById('pat-blood').value = pt.blood_group;
        document.getElementById('pat-allergies').value = pt.allergies;
        document.getElementById('pat-conditions').value = pt.chronic_conditions;
        document.getElementById('pat-address').value = pt.address;
        MediCare.openModal('patient-modal');
      }));

      renderPagination('patients-pagination', data, load);
    };

    document.getElementById('add-patient-btn').addEventListener('click', () => {
      document.getElementById('patient-form').reset();
      document.getElementById('patient-modal-title').textContent = 'Register Patient';
      document.getElementById('pat-id').value = '';
      document.getElementById('pat-email').disabled = false;
      MediCare.openModal('patient-modal');
    });

    document.getElementById('patient-form').addEventListener('submit', async (e) => {
      e.preventDefault();
      const id = document.getElementById('pat-id').value;
      const body = {
        full_name: document.getElementById('pat-name').value.trim(),
        email: document.getElementById('pat-email').value.trim(),
        phone: document.getElementById('pat-phone').value.trim(),
        date_of_birth: document.getElementById('pat-dob').value || null,
        gender: document.getElementById('pat-gender').value,
        blood_group: document.getElementById('pat-blood').value,
        allergies: document.getElementById('pat-allergies').value.trim(),
        chronic_conditions: document.getElementById('pat-conditions').value.trim(),
        address: document.getElementById('pat-address').value.trim(),
      };
      try {
        await MediCare.api(id ? `/api/admin/patients/${id}` : '/api/admin/patients', { method: id ? 'PUT' : 'POST', body });
        MediCare.toast(id ? 'Patient updated.' : 'Patient registered (default pass: Patient@123).', 'success');
        MediCare.closeModal('patient-modal');
        load(id ? page : 1);
      } catch (err) { MediCare.toast(err.message, 'error'); }
    });

    let t;
    searchEl.addEventListener('input', () => { clearTimeout(t); t = setTimeout(() => load(1), 280); });
    load(1);
  }

  async function initDepartmentsPage() {
    const tbody = document.getElementById('depts-tbody');
    const searchEl = document.getElementById('dept-search');

    const load = async () => {
      const q = searchEl.value.trim();
      const data = await MediCare.api(`/api/admin/departments${q ? `?search=${encodeURIComponent(q)}` : ''}`);
      const items = data.items || [];
      tbody.innerHTML = items.length ? items.map((d) => `
        <tr>
          <td><strong>${esc(d.code)}</strong></td>
          <td>${esc(d.name)}<br><small style="color:var(--text-muted)">${esc(d.description).slice(0, 70)}</small></td>
          <td>${esc(d.floor_location || '—')}</td>
          <td>${d.doctor_count || 0}</td>
          <td>${MediCare.statusBadge(d.is_active ? 'Active' : 'Inactive')}</td>
          <td><div class="action-group">
            <button class="btn btn-outline btn-sm" data-edit='${esc(JSON.stringify(d))}'>Edit</button>
            <button class="btn ${d.is_active ? 'btn-danger' : 'btn-success'} btn-sm" data-toggle="${d.id}" data-active="${d.is_active ? 1 : 0}">${d.is_active ? 'Deactivate' : 'Activate'}</button>
          </div></td>
        </tr>
      `).join('') : `<tr><td colspan="6" class="empty-state">No departments found.</td></tr>`;

      tbody.querySelectorAll('[data-edit]').forEach((btn) => btn.addEventListener('click', () => {
        const d = JSON.parse(btn.dataset.edit);
        document.getElementById('dept-modal-title').textContent = 'Edit Department';
        document.getElementById('dept-id').value = d.id;
        document.getElementById('dept-name').value = d.name;
        document.getElementById('dept-code').value = d.code;
        document.getElementById('dept-floor').value = d.floor_location;
        document.getElementById('dept-desc').value = d.description;
        MediCare.openModal('dept-modal');
      }));

      tbody.querySelectorAll('[data-toggle]').forEach((btn) => btn.addEventListener('click', async () => {
        const active = btn.dataset.active === '1';
        await MediCare.api(`/api/admin/departments/${btn.dataset.toggle}`, { method: 'PATCH', body: { is_active: !active } });
        MediCare.toast('Department status updated.', 'success');
        load();
      }));
    };

    document.getElementById('add-dept-btn').addEventListener('click', () => {
      document.getElementById('dept-form').reset();
      document.getElementById('dept-modal-title').textContent = 'Add Department';
      document.getElementById('dept-id').value = '';
      MediCare.openModal('dept-modal');
    });

    document.getElementById('dept-form').addEventListener('submit', async (e) => {
      e.preventDefault();
      const id = document.getElementById('dept-id').value;
      const body = {
        name: document.getElementById('dept-name').value.trim(),
        code: document.getElementById('dept-code').value.trim().toUpperCase(),
        floor_location: document.getElementById('dept-floor').value.trim(),
        description: document.getElementById('dept-desc').value.trim(),
      };
      try {
        await MediCare.api(id ? `/api/admin/departments/${id}` : '/api/admin/departments', { method: id ? 'PUT' : 'POST', body });
        MediCare.toast(id ? 'Department updated.' : 'Department created.', 'success');
        MediCare.closeModal('dept-modal');
        load();
      } catch (err) { MediCare.toast(err.message, 'error'); }
    });

    let t;
    searchEl.addEventListener('input', () => { clearTimeout(t); t = setTimeout(load, 260); });
    load();
  }

  async function initReceptionistsPage() {
    const tbody = document.getElementById('recs-tbody');
    const load = async () => {
      const data = await MediCare.api('/api/admin/receptionists');
      const items = data.items || [];
      tbody.innerHTML = items.length ? items.map((r) => `
        <tr>
          <td><strong>${esc(r.employee_code)}</strong></td>
          <td>${esc(r.full_name)}</td>
          <td><small>${esc(r.email)}<br>${esc(r.phone || '—')}</small></td>
          <td>${esc(r.shift)}</td>
          <td>${esc(r.desk_location)}</td>
          <td>${MediCare.statusBadge(r.is_active ? 'Active' : 'Inactive')}</td>
          <td><div class="action-group">
            <button class="btn btn-outline btn-sm" data-edit='${esc(JSON.stringify(r))}'>Edit</button>
            <button class="btn ${r.is_active ? 'btn-danger' : 'btn-success'} btn-sm" data-toggle="${r.id}" data-active="${r.is_active ? 1 : 0}">${r.is_active ? 'Deactivate' : 'Activate'}</button>
          </div></td>
        </tr>
      `).join('') : `<tr><td colspan="7" class="empty-state">No receptionists added yet.</td></tr>`;

      tbody.querySelectorAll('[data-edit]').forEach((btn) => btn.addEventListener('click', () => {
        const r = JSON.parse(btn.dataset.edit);
        document.getElementById('rec-modal-title').textContent = 'Edit Receptionist';
        document.getElementById('rec-id').value = r.id;
        document.getElementById('rec-name').value = r.full_name;
        document.getElementById('rec-email').value = r.email;
        document.getElementById('rec-email').disabled = true;
        document.getElementById('rec-pass-group').style.display = 'none';
        document.getElementById('rec-phone').value = r.phone;
        document.getElementById('rec-shift').value = r.shift;
        document.getElementById('rec-desk').value = r.desk_location;
        MediCare.openModal('rec-modal');
      }));

      tbody.querySelectorAll('[data-toggle]').forEach((btn) => btn.addEventListener('click', async () => {
        const active = btn.dataset.active === '1';
        await MediCare.api(`/api/admin/receptionists/${btn.dataset.toggle}`, { method: 'PATCH', body: { is_active: !active } });
        MediCare.toast('Staff status updated.', 'success');
        load();
      }));
    };

    document.getElementById('add-rec-btn').addEventListener('click', () => {
      document.getElementById('rec-form').reset();
      document.getElementById('rec-modal-title').textContent = 'Add Receptionist';
      document.getElementById('rec-id').value = '';
      document.getElementById('rec-email').disabled = false;
      document.getElementById('rec-pass-group').style.display = 'block';
      MediCare.openModal('rec-modal');
    });

    document.getElementById('rec-form').addEventListener('submit', async (e) => {
      e.preventDefault();
      const id = document.getElementById('rec-id').value;
      const body = {
        full_name: document.getElementById('rec-name').value.trim(),
        email: document.getElementById('rec-email').value.trim(),
        phone: document.getElementById('rec-phone').value.trim(),
        shift: document.getElementById('rec-shift').value.trim(),
        desk_location: document.getElementById('rec-desk').value.trim(),
      };
      if (!id) body.password = document.getElementById('rec-password').value || 'Staff@123';
      try {
        await MediCare.api(id ? `/api/admin/receptionists/${id}` : '/api/admin/receptionists', { method: id ? 'PUT' : 'POST', body });
        MediCare.toast(id ? 'Receptionist updated.' : 'Receptionist added.', 'success');
        MediCare.closeModal('rec-modal');
        load();
      } catch (err) { MediCare.toast(err.message, 'error'); }
    });
    load();
  }

  async function initAppointmentsPage() {
    let page = 1;
    const tbody = document.getElementById('appts-tbody');
    const searchEl = document.getElementById('apt-search');
    const statusEl = document.getElementById('apt-status-filter');
    const dateEl = document.getElementById('apt-date-filter');

    const load = async (p = 1) => {
      page = p;
      const params = new URLSearchParams({ page, per_page: 12 });
      if (searchEl.value.trim()) params.set('search', searchEl.value.trim());
      if (statusEl.value) params.set('status', statusEl.value);
      if (dateEl.value) params.set('date', dateEl.value);
      const data = await MediCare.api(`/api/appointments?${params}`);
      const items = data.items || [];
      tbody.innerHTML = items.length ? items.map((a) => `
        <tr>
          <td><strong>${esc(a.appointment_code)}</strong></td>
          <td>${esc(a.patient_name)}<br><small style="color:var(--text-muted)">${esc(a.patient_code)}</small></td>
          <td>${esc(a.doctor_name)}<br><small style="color:var(--text-muted)">${esc(a.department_name)}</small></td>
          <td>${MediCare.formatDate(a.appointment_date)}<br><small>${esc(a.appointment_time)}</small></td>
          <td><small>${esc(a.reason || '—')}</small></td>
          <td>${MediCare.statusBadge(a.status)}</td>
          <td><div class="action-group">
            ${a.status === 'Pending' ? `<button class="btn btn-success btn-sm" data-st="Confirmed" data-id="${a.id}">Confirm</button><button class="btn btn-danger btn-sm" data-st="Rejected" data-id="${a.id}">Reject</button>` : ''}
            ${a.status === 'Confirmed' ? `<button class="btn btn-primary btn-sm" data-st="Completed" data-id="${a.id}">Complete</button><button class="btn btn-outline btn-sm" data-st="Cancelled" data-id="${a.id}">Cancel</button>` : ''}
          </div></td>
        </tr>
      `).join('') : `<tr><td colspan="7" class="empty-state">No appointments match your filter.</td></tr>`;

      tbody.querySelectorAll('[data-st]').forEach((btn) => btn.addEventListener('click', async () => {
        try {
          await MediCare.api(`/api/appointments/${btn.dataset.id}/status`, { method: 'PATCH', body: { status: btn.dataset.st } });
          MediCare.toast(`Appointment marked ${btn.dataset.st}.`, 'success');
          load(page);
        } catch (err) { MediCare.toast(err.message, 'error'); }
      }));
      renderPagination('appts-pagination', data, load);
    };

    let t;
    searchEl.addEventListener('input', () => { clearTimeout(t); t = setTimeout(() => load(1), 280); });
    statusEl.addEventListener('change', () => load(1));
    dateEl.addEventListener('change', () => load(1));
    load(1);
  }

  async function initBillingPage() {
    let page = 1;
    const billsBody = document.getElementById('bills-tbody');
    const payBody = document.getElementById('payments-tbody');
    const searchEl = document.getElementById('bill-search');
    const statusEl = document.getElementById('bill-status-filter');

    const loadPatients = async () => {
      const res = await MediCare.api('/api/admin/patients?per_page=100', { loader: false });
      document.getElementById('bill-patient').innerHTML = (res.items || [])
        .map((p) => `<option value="${p.id}">${esc(p.full_name)} (${esc(p.patient_code)})</option>`).join('');
    };

    const loadBills = async (p = 1) => {
      page = p;
      const params = new URLSearchParams({ page, per_page: 10 });
      if (searchEl.value.trim()) params.set('search', searchEl.value.trim());
      if (statusEl.value) params.set('status', statusEl.value);
      const data = await MediCare.api(`/api/bills?${params}`);
      const items = data.items || [];
      billsBody.innerHTML = items.length ? items.map((b) => `
        <tr>
          <td><strong>${esc(b.bill_number)}</strong></td>
          <td>${esc(b.patient_name)}</td>
          <td>${MediCare.formatDate(b.issued_date)}</td>
          <td>${MediCare.formatCurrency(b.total_amount)}</td>
          <td>${MediCare.formatCurrency(b.paid_amount)}</td>
          <td><strong>${MediCare.formatCurrency(b.balance_due)}</strong></td>
          <td>${MediCare.statusBadge(b.status)}</td>
          <td><div class="action-group">
            ${b.status !== 'Paid' && b.status !== 'Cancelled' ? `<button class="btn btn-success btn-sm" data-pay='${esc(JSON.stringify(b))}'>Record Payment</button>` : ''}
            ${b.status === 'Unpaid' && b.paid_amount === 0 ? `<button class="btn btn-danger btn-sm" data-cancel-bill="${b.id}">Cancel</button>` : ''}
          </div></td>
        </tr>
      `).join('') : `<tr><td colspan="8" class="empty-state">No bills found.</td></tr>`;

      billsBody.querySelectorAll('[data-pay]').forEach((btn) => btn.addEventListener('click', () => {
        const b = JSON.parse(btn.dataset.pay);
        document.getElementById('pay-bill-id').value = b.id;
        document.getElementById('pay-bill-info').textContent = `Invoice ${b.bill_number} for ${b.patient_name} — Balance Due: ${MediCare.formatCurrency(b.balance_due)}`;
        document.getElementById('pay-amount').value = b.balance_due.toFixed(2);
        document.getElementById('pay-amount').max = b.balance_due.toFixed(2);
        MediCare.openModal('payment-modal');
      }));
      billsBody.querySelectorAll('[data-cancel-bill]').forEach((btn) => btn.addEventListener('click', async () => {
        const ok = await MediCare.confirmDialog('Cancel Bill', 'Are you sure you want to cancel this unpaid invoice?');
        if (!ok) return;
        await MediCare.api(`/api/bills/${btn.dataset.cancelBill}/cancel`, { method: 'PATCH' });
        MediCare.toast('Bill cancelled.', 'success');
        loadBills(page);
      }));
      renderPagination('bills-pagination', data, loadBills);
    };

    const loadPayments = async () => {
      const data = await MediCare.api('/api/payments', { loader: false });
      const items = data.items || [];
      payBody.innerHTML = items.length ? items.map((p) => `
        <tr>
          <td><strong>${esc(p.receipt_number)}</strong></td>
          <td>${esc(p.bill_number)}</td>
          <td>${esc(p.patient_name)}</td>
          <td><span class="badge badge-role">${esc(p.payment_method)}</span></td>
          <td><strong>${MediCare.formatCurrency(p.amount)}</strong></td>
          <td>${MediCare.formatDate(p.payment_date)}</td>
        </tr>
      `).join('') : `<tr><td colspan="6" class="empty-state">No payments recorded yet.</td></tr>`;
    };

    document.getElementById('add-bill-btn').addEventListener('click', () => {
      document.getElementById('bill-form').reset();
      MediCare.openModal('bill-modal');
    });
    document.getElementById('bill-form').addEventListener('submit', async (e) => {
      e.preventDefault();
      try {
        await MediCare.api('/api/bills', {
          method: 'POST',
          body: {
            patient_id: Number(document.getElementById('bill-patient').value),
            consultation_fee: document.getElementById('bill-consult').value,
            medicine_charges: document.getElementById('bill-med').value,
            lab_charges: document.getElementById('bill-lab').value,
            discount: document.getElementById('bill-discount').value,
            notes: document.getElementById('bill-notes').value.trim(),
          },
        });
        MediCare.toast('Invoice generated!', 'success');
        MediCare.closeModal('bill-modal');
        loadBills(1);
      } catch (err) { MediCare.toast(err.message, 'error'); }
    });
    document.getElementById('payment-form').addEventListener('submit', async (e) => {
      e.preventDefault();
      const id = document.getElementById('pay-bill-id').value;
      try {
        await MediCare.api(`/api/bills/${id}/payments`, {
          method: 'POST',
          body: {
            amount: document.getElementById('pay-amount').value,
            payment_method: document.getElementById('pay-method').value,
            transaction_reference: document.getElementById('pay-ref').value.trim(),
          },
        });
        MediCare.toast('Payment recorded!', 'success');
        MediCare.closeModal('payment-modal');
        loadBills(page);
        loadPayments();
      } catch (err) { MediCare.toast(err.message, 'error'); }
    });

    let t;
    searchEl.addEventListener('input', () => { clearTimeout(t); t = setTimeout(() => loadBills(1), 280); });
    statusEl.addEventListener('change', () => loadBills(1));
    await loadPatients();
    await loadBills(1);
    await loadPayments();
  }

  async function initReportsPage() {
    try {
      const data = await MediCare.api('/api/admin/reports');
      const maxDept = Math.max(1, ...data.by_department.map((d) => d.appointments));
      document.getElementById('report-depts').innerHTML = data.by_department.map((d) => `
        <div class="bar-row"><div class="bar-meta"><span>${esc(d.department)}</span><strong>${d.appointments}</strong></div><div class="bar-track"><div class="bar-fill" style="width:${Math.round((d.appointments / maxDept) * 100)}%"></div></div></div>
      `).join('');

      const maxPay = Math.max(1, ...data.by_payment_method.map((p) => p.total));
      document.getElementById('report-payments').innerHTML = data.by_payment_method.length ? data.by_payment_method.map((p) => `
        <div class="bar-row"><div class="bar-meta"><span>${esc(p.method)} (${p.count} tx)</span><strong>${MediCare.formatCurrency(p.total)}</strong></div><div class="bar-track"><div class="bar-fill" style="width:${Math.round((p.total / maxPay) * 100)}%"></div></div></div>
      `).join('') : '<p style="color:var(--text-muted)">No completed payments yet.</p>';

      const maxDay = Math.max(1, ...data.daily_appointments.map((d) => d.count));
      document.getElementById('report-daily').innerHTML = data.daily_appointments.map((d) => `
        <div class="bar-row"><div class="bar-meta"><span>${esc(d.label)}</span><strong>${d.count}</strong></div><div class="bar-track"><div class="bar-fill" style="width:${Math.round((d.count / maxDay) * 100)}%"></div></div></div>
      `).join('');

      document.getElementById('report-bills').innerHTML = data.by_bill_status.length ? data.by_bill_status.map((b) => `
        <div style="display:flex;justify-content:space-between;padding:0.55rem 0;border-bottom:1px solid var(--border);">
          <span>${MediCare.statusBadge(b.status)} <small style="color:var(--text-muted)">(${b.count} bills)</small></span>
          <strong>${MediCare.formatCurrency(b.total)}</strong>
        </div>
      `).join('') : '<p style="color:var(--text-muted)">No bills generated yet.</p>';

      const inqBody = document.getElementById('inquiries-tbody');
      const msgs = data.contact_messages || [];
      inqBody.innerHTML = msgs.length ? msgs.map((m) => `
        <tr>
          <td><strong>${esc(m.full_name)}</strong><br><small style="color:var(--text-muted)">${esc(m.email)}</small></td>
          <td>${esc(m.subject)}</td>
          <td><small>${esc(m.message)}</small></td>
          <td>${MediCare.formatDate(m.created_at)}</td>
          <td>${MediCare.statusBadge(m.is_read ? 'Completed' : 'Pending').replace('Completed', 'Read').replace('Pending', 'Unread')}</td>
          <td>${!m.is_read ? `<button class="btn btn-outline btn-sm" data-read="${m.id}">Mark Read</button>` : '—'}</td>
        </tr>
      `).join('') : `<tr><td colspan="6" class="empty-state">No contact inquiries yet.</td></tr>`;

      inqBody.querySelectorAll('[data-read]').forEach((btn) => btn.addEventListener('click', async () => {
        await MediCare.api(`/api/admin/messages/${btn.dataset.read}/read`, { method: 'PATCH' });
        MediCare.toast('Inquiry marked as read.', 'success');
        initReportsPage();
      }));
    } catch (err) { MediCare.toast(err.message, 'error'); }
  }

  async function initUsersPage() {
    let page = 1;
    const tbody = document.getElementById('users-tbody');
    const searchEl = document.getElementById('user-search');
    const roleEl = document.getElementById('user-role-filter');

    const load = async (p = 1) => {
      page = p;
      const params = new URLSearchParams({ page, per_page: 12 });
      if (searchEl.value.trim()) params.set('search', searchEl.value.trim());
      if (roleEl.value) params.set('role', roleEl.value);
      const data = await MediCare.api(`/api/admin/users?${params}`);
      const items = data.items || [];
      tbody.innerHTML = items.length ? items.map((u) => `
        <tr>
          <td><strong>${esc(u.full_name)}</strong></td>
          <td>${esc(u.email)}</td>
          <td><span class="badge badge-role">${esc(u.role)}</span></td>
          <td>${esc(u.phone || '—')}</td>
          <td>${u.last_login_at ? MediCare.formatDate(u.last_login_at) : 'Never'}</td>
          <td>${MediCare.statusBadge(u.is_active ? 'Active' : 'Inactive')}</td>
          <td><button class="btn ${u.is_active ? 'btn-danger' : 'btn-success'} btn-sm" data-toggle="${u.id}">${u.is_active ? 'Deactivate' : 'Activate'}</button></td>
        </tr>
      `).join('') : `<tr><td colspan="7" class="empty-state">No users found.</td></tr>`;

      tbody.querySelectorAll('[data-toggle]').forEach((btn) => btn.addEventListener('click', async () => {
        try {
          const res = await MediCare.api(`/api/admin/users/${btn.dataset.toggle}/toggle-active`, { method: 'PATCH' });
          MediCare.toast(res.message, 'success');
          load(page);
        } catch (err) { MediCare.toast(err.message, 'error'); }
      }));
      renderPagination('users-pagination', data, load);
    };

    let t;
    searchEl.addEventListener('input', () => { clearTimeout(t); t = setTimeout(() => load(1), 280); });
    roleEl.addEventListener('change', () => load(1));
    load(1);
  }

  return {
    loadDashboard,
    initDoctorsPage,
    initPatientsPage,
    initDepartmentsPage,
    initReceptionistsPage,
    initAppointmentsPage,
    initBillingPage,
    initReportsPage,
    initUsersPage,
  };
})();
