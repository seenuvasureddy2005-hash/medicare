/* ============================================================================
   MediCare – Public Landing Page Interactive Scripts
   ============================================================================ */

document.addEventListener('DOMContentLoaded', () => {
  // Mobile navbar toggle
  const toggle = document.getElementById('nav-toggle');
  const navbar = document.getElementById('public-navbar');
  if (toggle && navbar) {
    toggle.addEventListener('click', () => navbar.classList.toggle('mobile-open'));
    navbar.querySelectorAll('.nav-links a').forEach((a) => {
      a.addEventListener('click', () => navbar.classList.remove('mobile-open'));
    });
  }

  // Live Doctor search & department filter
  const searchInput = document.getElementById('public-doctor-search');
  const deptSelect = document.getElementById('public-dept-filter');
  const doctorGrid = document.getElementById('public-doctors-grid');

  async function filterDoctors() {
    if (!doctorGrid) return;
    const params = new URLSearchParams();
    if (searchInput && searchInput.value.trim()) params.set('search', searchInput.value.trim());
    if (deptSelect && deptSelect.value) params.set('department_id', deptSelect.value);

    try {
      const data = await MediCare.api(`/api/public/doctors?${params.toString()}`, { loader: false });
      const docs = data.doctors || [];
      if (!docs.length) {
        doctorGrid.innerHTML = `<div class="empty-state" style="grid-column:1/-1;"><h3>No matching doctors found</h3><p>Try clearing your search filter to view all specialists.</p></div>`;
        return;
      }
      doctorGrid.innerHTML = docs.map((d) => `
        <div class="card doctor-card">
          <div class="doctor-avatar">${MediCare.escapeHtml(MediCare.initials(d.full_name))}</div>
          <span class="doctor-dept-pill">${MediCare.escapeHtml(d.department_name)}</span>
          <h3>${MediCare.escapeHtml(d.full_name)}</h3>
          <p style="font-size:0.88rem;margin-bottom:0.4rem;">${MediCare.escapeHtml(d.specialization)}</p>
          <ul class="doctor-info-list">
            <li><strong>Qualification:</strong> ${MediCare.escapeHtml(d.qualification)}</li>
            <li><strong>Experience:</strong> ${d.experience_years} years</li>
            <li><strong>Consultation Fee:</strong> ₹${Number(d.consultation_fee).toFixed(0)}</li>
            <li><strong>Schedule:</strong> ${MediCare.escapeHtml(d.available_days_str)} (${MediCare.escapeHtml(d.start_time)}–${MediCare.escapeHtml(d.end_time)})</li>
          </ul>
          <a href="/patient/book?doctor_id=${d.id}" class="btn btn-outline btn-sm">Book Appointment</a>
        </div>
      `).join('');
    } catch (err) {
      MediCare.toast(err.message, 'error');
    }
  }

  if (searchInput) {
    let timer;
    searchInput.addEventListener('input', () => {
      clearTimeout(timer);
      timer = setTimeout(filterDoctors, 280);
    });
  }
  if (deptSelect) deptSelect.addEventListener('change', filterDoctors);

  // Department card click -> scroll to doctors & filter
  document.querySelectorAll('[data-filter-dept]').forEach((btn) => {
    btn.addEventListener('click', (e) => {
      e.preventDefault();
      const deptId = btn.getAttribute('data-filter-dept');
      if (deptSelect) {
        deptSelect.value = deptId;
        filterDoctors();
      }
      document.getElementById('doctors')?.scrollIntoView({ behavior: 'smooth' });
    });
  });

  // Contact Us form submission -> real MySQL/DB persistence
  const contactForm = document.getElementById('contact-form');
  if (contactForm) {
    contactForm.addEventListener('submit', async (e) => {
      e.preventDefault();
      const statusBox = document.getElementById('contact-status');
      const payload = {
        full_name: contactForm.full_name.value.trim(),
        email: contactForm.email.value.trim(),
        phone: contactForm.phone.value.trim(),
        subject: contactForm.subject.value.trim(),
        message: contactForm.message.value.trim(),
      };
      try {
        const res = await MediCare.api('/api/public/contact', { method: 'POST', body: payload });
        statusBox.innerHTML = `<div class="alert alert-success">${MediCare.escapeHtml(res.message)}</div>`;
        MediCare.toast('Message sent successfully!', 'success');
        contactForm.reset();
      } catch (err) {
        statusBox.innerHTML = `<div class="alert alert-error">${MediCare.escapeHtml(err.message)}</div>`;
        MediCare.toast(err.message, 'error');
      }
    });
  }
});
