/* ============================================================================
   MediCare – Receptionist Portal JavaScript
   ============================================================================ */

const ReceptionistUI = (() => {
  const esc = MediCare.escapeHtml;

  async function loadDashboard() {
    try {
      const data = await MediCare.api('/api/receptionist/dashboard');
      const s = data.stats;
      document.getElementById('rec-stat-today').textContent = s.today_appointments;
      document.getElementById('rec-stat-pending').textContent = `${s.pending_requests} pending requests`;
      document.getElementById('rec-stat-patients').textContent = s.total_patients;
      document.getElementById('rec-stat-unpaid').textContent = s.unpaid_bills;
      document.getElementById('rec-stat-collected').textContent = MediCare.formatCurrency(s.today_collected);
      document.getElementById('rec-stat-doctors').textContent = `${s.active_doctors} active doctors`;

      const tbody = document.getElementById('rec-today-tbody');
      tbody.innerHTML = data.today_appointments.length ? data.today_appointments.map((a) => `
        <tr>
          <td><strong>${esc(a.appointment_time)}</strong></td>
          <td>${esc(a.appointment_code)}</td>
          <td>${esc(a.patient_name)}</td>
          <td>${esc(a.doctor_name)}<br><small style="color:var(--text-muted)">${esc(a.department_name)}</small></td>
          <td>${MediCare.statusBadge(a.status)}</td>
          <td><div class="action-group">
            ${a.status === 'Pending' ? `<button class="btn btn-success btn-sm" data-st="Confirmed" data-id="${a.id}">Confirm</button>` : ''}
            ${a.status === 'Confirmed' ? `<button class="btn btn-primary btn-sm" data-st="Completed" data-id="${a.id}">Check Out</button>` : ''}
          </div></td>
        </tr>
      `).join('') : `<tr><td colspan="6" class="empty-state">No appointments scheduled for today.</td></tr>`;

      tbody.querySelectorAll('[data-st]').forEach((btn) => btn.addEventListener('click', async () => {
        await MediCare.api(`/api/appointments/${btn.dataset.id}/status`, { method: 'PATCH', body: { status: btn.dataset.st } });
        MediCare.toast(`Appointment ${btn.dataset.st}.`, 'success');
        loadDashboard();
      }));
    } catch (err) { MediCare.toast(err.message, 'error'); }
  }

  async function initPatientsPage() {
    const tbody = document.getElementById('rpat-tbody');
    const searchEl = document.getElementById('rpat-search');

    const load = async () => {
      const q = searchEl.value.trim();
      const data = await MediCare.api(`/api/receptionist/patients?per_page=50${q ? `&search=${encodeURIComponent(q)}` : ''}`);
      tbody.innerHTML = data.items.length ? data.items.map((p) => `
        <tr>
          <td><strong>${esc(p.patient_code)}</strong></td>
          <td>${esc(p.full_name)}</td>
          <td><small>${esc(p.phone || '—')}<br>${esc(p.email)}</small></td>
          <td>${esc(p.gender || '—')} / ${esc(p.blood_group || '—')}</td>
          <td>${esc(p.allergies || 'None')}</td>
          <td><button class="btn btn-outline btn-sm" data-edit='${esc(JSON.stringify(p))}'>Edit</button></td>
        </tr>
      `).join('') : `<tr><td colspan="6" class="empty-state">No patients found.</td></tr>`;

      tbody.querySelectorAll('[data-edit]').forEach((btn) => btn.addEventListener('click', () => {
        const p = JSON.parse(btn.dataset.edit);
        document.getElementById('rpat-modal-title').textContent = 'Edit Patient';
        document.getElementById('rpat-id').value = p.id;
        document.getElementById('rpat-name').value = p.full_name;
        document.getElementById('rpat-email').value = p.email;
        document.getElementById('rpat-email').disabled = true;
        document.getElementById('rpat-phone').value = p.phone;
        document.getElementById('rpat-dob').value = p.date_of_birth || '';
        document.getElementById('rpat-gender').value = p.gender;
        document.getElementById('rpat-blood').value = p.blood_group;
        document.getElementById('rpat-ec').value = p.emergency_contact_name;
        document.getElementById('rpat-allergies').value = p.allergies;
        document.getElementById('rpat-address').value = p.address;
        MediCare.openModal('rpat-modal');
      }));
    };

    document.getElementById('rpat-add-btn').addEventListener('click', () => {
      document.getElementById('rpat-form').reset();
      document.getElementById('rpat-modal-title').textContent = 'Register Walk-In Patient';
      document.getElementById('rpat-id').value = '';
      document.getElementById('rpat-email').disabled = false;
      MediCare.openModal('rpat-modal');
    });

    document.getElementById('rpat-form').addEventListener('submit', async (e) => {
      e.preventDefault();
      const id = document.getElementById('rpat-id').value;
      const body = {
        full_name: document.getElementById('rpat-name').value.trim(),
        email: document.getElementById('rpat-email').value.trim(),
        phone: document.getElementById('rpat-phone').value.trim(),
        date_of_birth: document.getElementById('rpat-dob').value || null,
        gender: document.getElementById('rpat-gender').value,
        blood_group: document.getElementById('rpat-blood').value,
        emergency_contact_name: document.getElementById('rpat-ec').value.trim(),
        allergies: document.getElementById('rpat-allergies').value.trim(),
        address: document.getElementById('rpat-address').value.trim(),
      };
      try {
        await MediCare.api(id ? `/api/receptionist/patients/${id}` : '/api/receptionist/patients', { method: id ? 'PUT' : 'POST', body });
        MediCare.toast(id ? 'Patient updated.' : 'Patient registered!', 'success');
        MediCare.closeModal('rpat-modal');
        load();
      } catch (err) { MediCare.toast(err.message, 'error'); }
    });

    let t;
    searchEl.addEventListener('input', () => { clearTimeout(t); t = setTimeout(load, 260); });
    load();
  }

  async function initAppointmentsPage() {
    const tbody = document.getElementById('rapt-tbody');
    const searchEl = document.getElementById('rapt-search');
    const statusEl = document.getElementById('rapt-status');
    const docEl = document.getElementById('rapt-doctor');
    const dateEl = document.getElementById('rapt-date');
    const timeEl = document.getElementById('rapt-time');
    const slotsBox = document.getElementById('rapt-slots');

    const loadDropdowns = async () => {
      const [patRes, docRes] = await Promise.all([
        MediCare.api('/api/receptionist/patients?per_page=100', { loader: false }),
        MediCare.api('/api/public/doctors', { loader: false }),
      ]);
      document.getElementById('rapt-patient').innerHTML = (patRes.items || []).map((p) => `<option value="${p.id}">${esc(p.full_name)} (${esc(p.patient_code)})</option>`).join('');
      docEl.innerHTML = (docRes.doctors || []).map((d) => `<option value="${d.id}">${esc(d.full_name)} (${esc(d.department_name)})</option>`).join('');
    };

    const loadSlots = async () => {
      timeEl.value = '';
      if (!docEl.value || !dateEl.value) return;
      const res = await MediCare.api(`/api/appointments/slots?doctor_id=${docEl.value}&date=${dateEl.value}`, { loader: false });
      if (!res.available_day) {
        slotsBox.innerHTML = `<div class="alert alert-error" style="margin:0;">${esc(res.reason)}</div>`;
        return;
      }
      slotsBox.innerHTML = `<div class="slot-grid">` + res.slots.map((s) => `<button type="button" class="slot-btn" data-time="${esc(s.time)}" ${s.available ? '' : 'disabled'}>${esc(s.label)}</button>`).join('') + `</div>`;
      slotsBox.querySelectorAll('.slot-btn:not(:disabled)').forEach((b) => b.addEventListener('click', () => {
        slotsBox.querySelectorAll('.slot-btn').forEach((x) => x.classList.remove('selected'));
        b.classList.add('selected');
        timeEl.value = b.dataset.time;
      }));
    };

    const load = async () => {
      const params = new URLSearchParams({ per_page: 50 });
      if (searchEl.value.trim()) params.set('search', searchEl.value.trim());
      if (statusEl.value) params.set('status', statusEl.value);
      const data = await MediCare.api(`/api/appointments?${params}`);
      tbody.innerHTML = data.items.length ? data.items.map((a) => `
        <tr>
          <td><strong>${esc(a.appointment_code)}</strong></td>
          <td>${esc(a.patient_name)}</td>
          <td>${esc(a.doctor_name)}<br><small style="color:var(--text-muted)">${esc(a.department_name)}</small></td>
          <td>${MediCare.formatDate(a.appointment_date)} · ${esc(a.appointment_time)}</td>
          <td>${MediCare.statusBadge(a.status)}</td>
          <td><div class="action-group">
            ${a.status === 'Pending' ? `<button class="btn btn-success btn-sm" data-st="Confirmed" data-id="${a.id}">Confirm</button><button class="btn btn-danger btn-sm" data-st="Rejected" data-id="${a.id}">Reject</button>` : ''}
            ${a.status === 'Confirmed' ? `<button class="btn btn-outline btn-sm" data-st="Cancelled" data-id="${a.id}">Cancel</button>` : ''}
          </div></td>
        </tr>
      `).join('') : `<tr><td colspan="6" class="empty-state">No appointments found.</td></tr>`;
      tbody.querySelectorAll('[data-st]').forEach((btn) => btn.addEventListener('click', async () => {
        await MediCare.api(`/api/appointments/${btn.dataset.id}/status`, { method: 'PATCH', body: { status: btn.dataset.st } });
        MediCare.toast(`Updated to ${btn.dataset.st}.`, 'success');
        load();
      }));
    };

    document.getElementById('rapt-add-btn').addEventListener('click', () => {
      const d = new Date();
      d.setDate(d.getDate() + 1);
      if (d.getDay() === 0) d.setDate(d.getDate() + 1);
      if (d.getDay() === 6) d.setDate(d.getDate() + 2);
      dateEl.value = d.toISOString().split('T')[0];
      dateEl.min = new Date().toISOString().split('T')[0];
      MediCare.openModal('rapt-modal');
      loadSlots();
    });
    docEl.addEventListener('change', loadSlots);
    dateEl.addEventListener('change', loadSlots);

    document.getElementById('rapt-form').addEventListener('submit', async (e) => {
      e.preventDefault();
      if (!timeEl.value) { MediCare.toast('Please pick a time slot.', 'warning'); return; }
      try {
        await MediCare.api('/api/appointments', {
          method: 'POST',
          body: {
            patient_id: Number(document.getElementById('rapt-patient').value),
            doctor_id: Number(docEl.value),
            appointment_date: dateEl.value,
            appointment_time: timeEl.value,
            reason: document.getElementById('rapt-reason').value.trim(),
            status: 'Confirmed',
          },
        });
        MediCare.toast('Appointment scheduled!', 'success');
        MediCare.closeModal('rapt-modal');
        load();
      } catch (err) { MediCare.toast(err.message, 'error'); }
    });

    let t;
    searchEl.addEventListener('input', () => { clearTimeout(t); t = setTimeout(load, 260); });
    statusEl.addEventListener('change', load);
    await loadDropdowns();
    await load();
  }

  async function initDoctorsPage() {
    const docEl = document.getElementById('rd-doctor');
    const dateEl = document.getElementById('rd-date');
    const meta = document.getElementById('rd-meta');
    const box = document.getElementById('rd-slots');

    const res = await MediCare.api('/api/public/doctors');
    const docs = res.doctors || [];
    docEl.innerHTML = docs.map((d) => `<option value="${d.id}">${esc(d.full_name)} (${esc(d.department_name)})</option>`).join('');
    dateEl.value = new Date().toISOString().split('T')[0];

    const load = async () => {
      const d = docs.find((x) => String(x.id) === String(docEl.value));
      if (!d) return;
      meta.style.display = 'block';
      meta.innerHTML = `<strong>${esc(d.full_name)}</strong> · ${esc(d.specialization)} · Hours: ${esc(d.start_time)}–${esc(d.end_time)} (${esc(d.available_days_str)}) · Fee: ₹${d.consultation_fee}`;
      const slotsRes = await MediCare.api(`/api/appointments/slots?doctor_id=${d.id}&date=${dateEl.value}`);
      if (!slotsRes.available_day) {
        box.innerHTML = `<div class="alert alert-error">${esc(slotsRes.reason)}</div>`;
        return;
      }
      box.innerHTML = `<div class="slot-grid">` + slotsRes.slots.map((s) => `
        <button type="button" class="slot-btn" ${s.available ? '' : 'disabled'}>${esc(s.label)}<br><small style="font-weight:500;">${esc(s.status)}</small></button>
      `).join('') + `</div>`;
    };

    docEl.addEventListener('change', load);
    dateEl.addEventListener('change', load);
    load();
  }

  async function initBillingPage() {
    const bBody = document.getElementById('rbill-tbody');
    const pBody = document.getElementById('rpay-tbody');
    const searchEl = document.getElementById('rbill-search');
    const statusEl = document.getElementById('rbill-status');

    const loadPatients = async () => {
      const res = await MediCare.api('/api/receptionist/patients?per_page=100', { loader: false });
      document.getElementById('rbill-patient').innerHTML = (res.items || []).map((p) => `<option value="${p.id}">${esc(p.full_name)} (${esc(p.patient_code)})</option>`).join('');
    };
    const loadBills = async () => {
      const params = new URLSearchParams({ per_page: 50 });
      if (searchEl.value.trim()) params.set('search', searchEl.value.trim());
      if (statusEl.value) params.set('status', statusEl.value);
      const data = await MediCare.api(`/api/bills?${params}`);
      bBody.innerHTML = data.items.length ? data.items.map((b) => `
        <tr>
          <td><strong>${esc(b.bill_number)}</strong></td>
          <td>${esc(b.patient_name)}</td>
          <td>${MediCare.formatDate(b.issued_date)}</td>
          <td>${MediCare.formatCurrency(b.total_amount)}</td>
          <td>${MediCare.formatCurrency(b.paid_amount)}</td>
          <td><strong>${MediCare.formatCurrency(b.balance_due)}</strong></td>
          <td>${MediCare.statusBadge(b.status)}</td>
          <td>${b.status !== 'Paid' && b.status !== 'Cancelled' ? `<button class="btn btn-success btn-sm" data-pay='${esc(JSON.stringify(b))}'>Pay</button>` : '—'}</td>
        </tr>
      `).join('') : `<tr><td colspan="8" class="empty-state">No bills found.</td></tr>`;

      bBody.querySelectorAll('[data-pay]').forEach((btn) => btn.addEventListener('click', () => {
        const b = JSON.parse(btn.dataset.pay);
        document.getElementById('rpay-bill-id').value = b.id;
        document.getElementById('rpay-info').textContent = `Invoice ${b.bill_number} — Due: ${MediCare.formatCurrency(b.balance_due)}`;
        document.getElementById('rpay-amount').value = b.balance_due.toFixed(2);
        MediCare.openModal('rpay-modal');
      }));
    };
    const loadPayments = async () => {
      const data = await MediCare.api('/api/payments', { loader: false });
      pBody.innerHTML = data.items.length ? data.items.map((p) => `
        <tr>
          <td><strong>${esc(p.receipt_number)}</strong></td>
          <td>${esc(p.bill_number)}</td>
          <td>${esc(p.patient_name)}</td>
          <td><span class="badge badge-role">${esc(p.payment_method)}</span></td>
          <td><strong>${MediCare.formatCurrency(p.amount)}</strong></td>
          <td>${MediCare.formatDate(p.payment_date)}</td>
        </tr>
      `).join('') : `<tr><td colspan="6" class="empty-state">No payments recorded.</td></tr>`;
    };

    document.getElementById('rbill-add-btn').addEventListener('click', () => {
      document.getElementById('rbill-form').reset();
      MediCare.openModal('rbill-modal');
    });
    document.getElementById('rbill-form').addEventListener('submit', async (e) => {
      e.preventDefault();
      try {
        await MediCare.api('/api/bills', {
          method: 'POST',
          body: {
            patient_id: Number(document.getElementById('rbill-patient').value),
            consultation_fee: document.getElementById('rbill-consult').value,
            medicine_charges: document.getElementById('rbill-med').value,
            lab_charges: document.getElementById('rbill-lab').value,
            discount: document.getElementById('rbill-discount').value,
            notes: document.getElementById('rbill-notes').value.trim(),
          },
        });
        MediCare.toast('Bill generated!', 'success');
        MediCare.closeModal('rbill-modal');
        loadBills();
      } catch (err) { MediCare.toast(err.message, 'error'); }
    });
    document.getElementById('rpay-form').addEventListener('submit', async (e) => {
      e.preventDefault();
      try {
        await MediCare.api(`/api/bills/${document.getElementById('rpay-bill-id').value}/payments`, {
          method: 'POST',
          body: {
            amount: document.getElementById('rpay-amount').value,
            payment_method: document.getElementById('rpay-method').value,
            transaction_reference: document.getElementById('rpay-ref').value.trim(),
          },
        });
        MediCare.toast('Payment collected!', 'success');
        MediCare.closeModal('rpay-modal');
        loadBills();
        loadPayments();
      } catch (err) { MediCare.toast(err.message, 'error'); }
    });

    let t;
    searchEl.addEventListener('input', () => { clearTimeout(t); t = setTimeout(loadBills, 260); });
    statusEl.addEventListener('change', loadBills);
    await loadPatients();
    await loadBills();
    await loadPayments();
  }

  return { loadDashboard, initPatientsPage, initAppointmentsPage, initDoctorsPage, initBillingPage };
})();
