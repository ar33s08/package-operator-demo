(() => {
  'use strict';

  const $ = (selector, root = document) => root.querySelector(selector);
  const $$ = (selector, root = document) => Array.from(root.querySelectorAll(selector));
  const STORAGE_KEY = 'package-operator-expanded-demo';
  const US_STATE_CODES = new Set(
    'AL AK AZ AR CA CO CT DE DC FL GA HI ID IL IN IA KS KY LA ME MD MA MI MN MS MO MT NE NV NH NJ NM NY NC ND OH OK OR PA RI SC SD TN TX UT VT VA WA WV WI WY'.split(' ')
  );
  const state = {
    documents: 0,
    appointments: 0,
    esignatures: 0,
    receptionistIntakes: 0,
    reviews: [],
    integrations: [],
    audit: [],
    estate: null
  };

  const money = (value) => new Intl.NumberFormat('en-US', {
    style: 'currency',
    currency: 'USD',
    maximumFractionDigits: 0
  }).format(value);

  function saveState() {
    try {
      localStorage.setItem(STORAGE_KEY, JSON.stringify(state));
    } catch (error) {
      // The demo remains usable when storage is unavailable.
    }
  }

  function validStringFields(item, fields) {
    return item && typeof item === 'object' && !Array.isArray(item) && fields.every((field) => typeof item[field] === 'string');
  }

  function validSavedState(saved) {
    if (!saved || typeof saved !== 'object' || Array.isArray(saved)) return false;
    const numericKeys = ['documents', 'appointments', 'esignatures', 'receptionistIntakes'];
    const validNumbers = numericKeys.every((key) => saved[key] === undefined || (Number.isSafeInteger(saved[key]) && saved[key] >= 0));
    const validReviews = saved.reviews === undefined || (Array.isArray(saved.reviews) && saved.reviews.every((item) => validStringFields(item, ['id', 'policyId', 'reviewType', 'nextReviewDate'])));
    const validIntegrations = saved.integrations === undefined || (Array.isArray(saved.integrations) && saved.integrations.every((item) => validStringFields(item, ['provider', 'status', 'audit_event_id'])));
    const validAudit = saved.audit === undefined || (Array.isArray(saved.audit) && saved.audit.every((item) => {
      if (!validStringFields(item, ['event_type', 'event_id'])) return false;
      const optionalStringsValid = ['provider', 'channel', 'state', 'client_id', 'record_id'].every((field) => item[field] === undefined || typeof item[field] === 'string');
      const clearedValid = item.cleared === undefined || typeof item.cleared === 'boolean';
      return optionalStringsValid && clearedValid;
    }));
    const validEstate = saved.estate === undefined || saved.estate === null || (typeof saved.estate === 'object' && !Array.isArray(saved.estate));
    return validNumbers && validReviews && validIntegrations && validAudit && validEstate;
  }

  function loadState() {
    try {
      const saved = JSON.parse(localStorage.getItem(STORAGE_KEY) || 'null');
      if (!validSavedState(saved)) return;
      const numericKeys = ['documents', 'appointments', 'esignatures', 'receptionistIntakes'];
      const arrayKeys = ['reviews', 'integrations', 'audit'];
      numericKeys.forEach((key) => {
        if (saved[key] !== undefined) state[key] = saved[key];
      });
      arrayKeys.forEach((key) => {
        if (saved[key] !== undefined) state[key] = saved[key];
      });
      if (saved.estate !== undefined) state.estate = saved.estate;
    } catch (error) {
      // Ignore malformed local demo state.
    }
  }

  function incrementCounter(key) {
    if (!Number.isSafeInteger(state[key]) || state[key] >= Number.MAX_SAFE_INTEGER) return null;
    const next = state[key] + 1;
    if (!Number.isSafeInteger(next)) return null;
    state[key] = next;
    return next;
  }

  function showResult(selector, title, lines, tone = '') {
    const container = $(selector);
    container.replaceChildren();
    const heading = document.createElement('h2');
    heading.textContent = title;
    container.appendChild(heading);
    lines.forEach((line) => {
      const paragraph = document.createElement('p');
      paragraph.textContent = line;
      if (tone) paragraph.className = tone;
      container.appendChild(paragraph);
    });
  }

  function renderList(selector, items, emptyMessage) {
    const list = $(selector);
    list.replaceChildren();
    if (!items.length) {
      const item = document.createElement('li');
      item.textContent = emptyMessage;
      list.appendChild(item);
      return;
    }
    items.forEach((text) => {
      const item = document.createElement('li');
      item.textContent = text;
      list.appendChild(item);
    });
  }

  function showView(view) {
    const requestedView = view === 'demo' ? 'overview' : view;
    const validViews = $$('.view').map((section) => section.id.replace('view-', ''));
    const target = validViews.includes(requestedView) ? requestedView : 'overview';
    $$('.view').forEach((section) => {
      const active = section.id === `view-${target}`;
      section.hidden = !active;
      section.classList.toggle('active', active);
    });
    $$('.nav-button').forEach((button) => {
      const active = button.dataset.view === target;
      button.classList.toggle('active', active);
      button.setAttribute('aria-pressed', String(active));
    });
    const hashTarget = view === 'demo' ? 'demo' : target;
    if (location.hash !== `#${hashTarget}`) {
      history.replaceState(null, '', `#${hashTarget}`);
    }
    if (view === 'demo') {
      const demoCard = $('#view-overview .demo-card');
      if (demoCard) demoCard.scrollIntoView({ block: 'start' });
    }
  }

  function updatePortalCounts() {
    $('#portal-doc-count').textContent = String(state.documents);
    $('#portal-appointment-count').textContent = String(state.appointments);
    $('#portal-esign-count').textContent = String(state.esignatures);
  }

  function renderAuditLog() {
    const events = state.audit.map((event) => {
      const provider = event.provider ? ` / ${event.provider}` : '';
      const status = event.cleared === undefined ? '' : ` / ${event.cleared ? 'cleared' : 'blocked'}`;
      return `${event.event_type}${provider}${status} [${event.event_id}]`;
    });
    renderList('#audit-log', events, 'No synthetic audit events yet.');
  }

  function renderIntegrationLog() {
    const events = state.integrations.map((event) => `${event.provider}: ${event.status} / ${event.audit_event_id}`);
    renderList('#integration-log', events, 'No synthetic syncs yet.');
  }

  function localDateString(date) {
    const year = date.getFullYear();
    const month = String(date.getMonth() + 1).padStart(2, '0');
    const day = String(date.getDate()).padStart(2, '0');
    return `${year}-${month}-${day}`;
  }

  function finiteNonNegative(values) {
    return values.every((value) => Number.isFinite(value) && value >= 0);
  }

  function showNumericError(selector, message) {
    showResult(selector, 'Invalid numeric input', [message], 'result-error');
  }

  function nextReviewDate(reviewType) {
    const days = { annual: 365, beneficiary: 30, renewal: 7, claims: 1 };
    const date = new Date();
    date.setDate(date.getDate() + (days[reviewType] || 30));
    return localDateString(date);
  }

  function setDefaultAppointmentDate() {
    const date = new Date();
    date.setDate(date.getDate() + 30);
    $('#appointment-date').value = localDateString(date);
    $('#appointment-date').min = localDateString(new Date());
  }

  function bindNavigation() {
    $$('[data-view]').forEach((button) => {
      button.addEventListener('click', () => showView(button.dataset.view));
    });
    window.addEventListener('hashchange', () => showView(location.hash.slice(1)));
    showView(location.hash.slice(1) || 'overview');
  }

  function bindReceptionistForm() {
    $('#receptionist-form').addEventListener('submit', (event) => {
      event.preventDefault();
      const counter = incrementCounter('receptionistIntakes');
      if (counter === null) {
        showResult('#receptionist-result', 'Demo counter limit reached', ['Clear saved demo data and reload'], 'result-error');
        return;
      }
      const channel = $('#receptionist-channel').value;
      const message = $('#receptionist-message').value;
      const eventId = `AUD-DEMO-${String(state.audit.length + 1).padStart(3, '0')}`;
      state.audit.push({ event_type: 'receptionist_intake', channel, event_id: eventId });
      saveState();
      showResult('#receptionist-result', 'Synthetic receptionist intake structured', [
        `Record ID: INT-DEMO-${String(counter).padStart(3, '0')}`,
        `Channel: ${channel}`,
        `Message: ${message}`,
        'Structured record: created',
        'Follow-up task: queued',
        `Audit event: ${eventId}`
      ], 'result-success');
      renderAuditLog();
    });
  }

  function bindNeedsForm() {
    $('#needs-form').addEventListener('submit', (event) => {
      event.preventDefault();
      const productLine = $('#product-line').value;
      const annualIncome = Number($('#annual-income').value);
      const dependents = Number($('#dependents').value);
      const existingCoverage = Number($('#existing-coverage').value);
      const goals = $$('input[name="goal"]:checked').map((input) => input.value);
      if (!finiteNonNegative([annualIncome, dependents, existingCoverage]) || !Number.isInteger(dependents) || dependents > 1000) {
        showNumericError('#needs-result', 'Use finite non-negative numbers; dependents must be a whole number from 0 to 1000.');
        return;
      }
      const multipliers = { life: 1.5, disability: 1, long_term_care: 0.75, annuity: 0.5 };
      const estimatedNeed = annualIncome * multipliers[productLine] + dependents * 10000;
      const coverageGap = Math.max(estimatedNeed - existingCoverage, 0);
      if (!Number.isFinite(estimatedNeed) || !Number.isFinite(coverageGap)) {
        showNumericError('#needs-result', 'The calculation result is too large. Reduce the numeric inputs.');
        return;
      }
      showResult('#needs-result', 'Synthetic assessment complete', [
        `Product line: ${productLine.replaceAll('_', ' ')}`,
        `Estimated need: ${money(estimatedNeed)}`,
        `Coverage gap: ${money(coverageGap)}`,
        `Goals captured: ${goals.length ? goals.join(', ') : 'none selected'}`,
        'Follow-up task: needs review created'
      ], coverageGap > 0 ? 'result-warning' : 'result-success');
    });
  }

  function bindEstateForm() {
    $('#estate-form').addEventListener('submit', (event) => {
      event.preventDefault();
      const items = {};
      $$('input[name="estate-item"]').forEach((input) => {
        items[input.value] = input.checked;
      });
      const values = Object.values(items);
      const completed = values.filter(Boolean).length;
      const total = values.length;
      const percent = total ? Math.round((completed / total) * 100) : 0;
      const missing = Object.entries(items).filter(([, complete]) => !complete).map(([item]) => item.replaceAll('_', ' '));
      state.estate = { items, completed, total, percent };
      saveState();
      $('#estate-progress').style.width = `${percent}%`;
      showResult('#estate-result', `Checklist ${percent}% complete`, [
        `${completed} of ${total} items reviewed`,
        missing.length ? `Missing: ${missing.join(', ')}` : 'All listed items reviewed',
        missing.length ? 'Advisor referral task: created' : 'Advisor referral task: not required'
      ], missing.length ? 'result-warning' : 'result-success');
      renderList('#estate-missing', missing.map((item) => `Missing: ${item}`), 'No missing items.');
    });
  }

  function bindDocumentForm() {
    $('#document-form').addEventListener('submit', (event) => {
      event.preventDefault();
      const counter = incrementCounter('documents');
      if (counter === null) {
        showResult('#document-result', 'Demo counter limit reached', ['Clear saved demo data and reload'], 'result-error');
        return;
      }
      saveState();
      updatePortalCounts();
      showResult('#document-result', 'Synthetic document received', [
        `Document ID: DOC-DEMO-${String(counter).padStart(3, '0')}`,
        `Type: ${$('#document-type').value}`,
        'File contents were not stored'
      ], 'result-success');
    });
  }

  function bindAppointmentForm() {
    $('#appointment-form').addEventListener('submit', (event) => {
      event.preventDefault();
      const appointmentDate = new Date(`${$('#appointment-date').value}T${$('#appointment-time').value}`);
      if (Number.isNaN(appointmentDate.getTime()) || appointmentDate.getTime() <= Date.now()) {
        showResult('#appointment-result', 'Invalid appointment', ['Choose a future date and time'], 'result-error');
        return;
      }
      const counter = incrementCounter('appointments');
      if (counter === null) {
        showResult('#appointment-result', 'Demo counter limit reached', ['Clear saved demo data and reload'], 'result-error');
        return;
      }
      saveState();
      updatePortalCounts();
      showResult('#appointment-result', 'Synthetic appointment scheduled', [
        `Appointment ID: APPT-DEMO-${String(counter).padStart(3, '0')}`,
        `Date: ${$('#appointment-date').value} at ${$('#appointment-time').value}`,
        `Channel: ${$('#appointment-channel').value}`
      ], 'result-success');
    });
  }

  function bindESignForm() {
    $('#esign-form').addEventListener('submit', (event) => {
      event.preventDefault();
      const counter = incrementCounter('esignatures');
      if (counter === null) {
        showResult('#esign-result', 'Demo counter limit reached', ['Clear saved demo data and reload'], 'result-error');
        return;
      }
      saveState();
      updatePortalCounts();
      showResult('#esign-result', 'Synthetic e-signature simulated', [
        `Document: ${$('#esign-document').value}`,
        `Signer: ${$('#esign-signature').value}`,
        'Status: demo signature recorded locally'
      ], 'result-success');
    });
  }

  function bindReviewForm() {
    $('#review-form').addEventListener('submit', (event) => {
      event.preventDefault();
      const review = {
        id: `REV-DEMO-${String(state.reviews.length + 1).padStart(3, '0')}`,
        policyId: $('#policy-id').value,
        reviewType: $('#review-type').value,
        nextReviewDate: nextReviewDate($('#review-type').value)
      };
      state.reviews.push(review);
      saveState();
      showResult('#review-result', 'Synthetic review scheduled', [
        `Review ID: ${review.id}`,
        `Policy: ${review.policyId}`,
        `Next review date: ${review.nextReviewDate}`
      ], 'result-success');
      renderList('#review-list', state.reviews.map((item) => `${item.id} / ${item.reviewType.replaceAll('_', ' ')} / ${item.nextReviewDate}`), 'No synthetic reviews scheduled yet.');
    });
  }

  function bindIntegrationButtons() {
    $$('.sync-button').forEach((button) => {
      button.addEventListener('click', () => {
        const provider = button.dataset.provider;
        const event = {
          provider,
          status: 'demo_adapter',
          synced_records: 1,
          audit_event_id: `AUD-DEMO-${String(state.audit.length + 1).padStart(3, '0')}`
        };
        state.integrations.push(event);
        state.audit.push({ event_type: 'integration_sync', provider, event_id: event.audit_event_id });
        saveState();
        showResult('#integration-result', `${provider} demo adapter`, [
          'Status: demo_adapter',
          'Synced records: 1',
          'External network call: not made',
          `Audit event: ${event.audit_event_id}`
        ], 'result-success');
        renderIntegrationLog();
        renderAuditLog();
      });
    });
  }

  function bindRetirementCalculator() {
    $('#retirement-form').addEventListener('submit', (event) => {
      event.preventDefault();
      const expenses = Number($('#retirement-expenses').value);
      const guaranteed = Number($('#guaranteed-income').value);
      const desired = Number($('#desired-income').value);
      if (!finiteNonNegative([expenses, guaranteed, desired])) {
        showNumericError('#retirement-result', 'Use finite non-negative numbers for expenses and income.');
        return;
      }
      const coverageRatio = expenses ? (guaranteed / expenses) * 100 : 0;
      const gap = Math.max(desired - guaranteed, 0);
      if (!Number.isFinite(coverageRatio) || !Number.isFinite(gap)) {
        showNumericError('#retirement-result', 'The calculation result is too large. Reduce the numeric inputs.');
        return;
      }
      const expenseCoverage = Math.round(coverageRatio);
      showResult('#retirement-result', 'Synthetic retirement income review', [
        `Annual expense coverage: ${expenseCoverage}%`,
        `Desired income gap: ${money(gap)}`,
        'Next step: review retirement income options with an agent'
      ], gap > 0 ? 'result-warning' : 'result-success');
    });
  }

  function renderAnalytics() {
    const productLines = [
      { name: 'Life insurance', value: 12 },
      { name: 'Disability', value: 5 },
      { name: 'Long-term care', value: 4 },
      { name: 'Annuities', value: 7 }
    ];
    const container = $('#analytics-product-lines');
    container.replaceChildren();
    productLines.forEach((item) => {
      const row = document.createElement('div');
      row.className = 'bar-row';
      const label = document.createElement('span');
      label.textContent = item.name;
      const track = document.createElement('div');
      track.className = 'bar-track';
      const fill = document.createElement('div');
      fill.className = 'bar-fill';
      fill.style.width = `${Math.min((item.value / 12) * 100, 100)}%`;
      track.appendChild(fill);
      const value = document.createElement('span');
      value.className = 'bar-value';
      value.textContent = String(item.value);
      row.append(label, track, value);
      container.appendChild(row);
    });
    $('#analytics-aging').replaceChildren();
    [['0–7 days', 8], ['8–30 days', 3], ['31+ days', 1]].forEach(([label, value]) => {
      const line = document.createElement('div');
      line.className = 'stat-line';
      const name = document.createElement('span');
      name.textContent = label;
      const count = document.createElement('strong');
      count.textContent = String(value);
      line.append(name, count);
      $('#analytics-aging').appendChild(line);
    });
    $('#analytics-estate').replaceChildren();
    const estateLine = document.createElement('p');
    estateLine.textContent = '2 of 6 documents complete (33%). Missing items feed the estate checklist and referral workflow.';
    $('#analytics-estate').appendChild(estateLine);
  }

  function bindConsentForm() {
    $('#consent-form').addEventListener('submit', (event) => {
      event.preventDefault();
      const channel = $('#consent-channel').value;
      const rawStateCode = $('#consent-state').value;
      const stateCode = rawStateCode.toUpperCase();
      if (!/^[A-Za-z]{2}$/.test(rawStateCode) || !US_STATE_CODES.has(stateCode)) {
        showResult('#consent-result', 'Invalid state code', [
          `State: ${rawStateCode}`,
          'Use a valid US state or district code'
        ], 'result-error');
        return;
      }
      const consent = $('#consent-granted').checked;
      const licenseVerified = $('#license-verified').checked;
      const cleared = consent && licenseVerified;
      const auditEvent = {
        event_type: 'consent',
        client_id: 'DEMO-CLIENT-001',
        channel,
        state: stateCode,
        cleared,
        event_id: `AUD-DEMO-${String(state.audit.length + 1).padStart(3, '0')}`
      };
      state.audit.push(auditEvent);
      saveState();
      showResult('#consent-result', cleared ? 'Demo workflow cleared' : 'Demo workflow blocked', [
        `Channel: ${channel}`,
        `State: ${stateCode}`,
        `Consent: ${consent ? 'captured' : 'missing'}`,
        `License check: ${licenseVerified ? 'verified' : 'not verified'}`,
        `Audit event: ${auditEvent.event_id}`
      ], cleared ? 'result-success' : 'result-error');
      renderAuditLog();
    });
  }

  function bindReset() {
    $('#reset-demo').addEventListener('click', () => {
      try {
        localStorage.removeItem(STORAGE_KEY);
      } catch (error) {
        // Ignore storage errors.
      }
      location.reload();
    });
  }

  function init() {
    loadState();
    bindNavigation();
    bindReceptionistForm();
    bindNeedsForm();
    bindEstateForm();
    bindDocumentForm();
    setDefaultAppointmentDate();
    bindAppointmentForm();
    bindESignForm();
    bindReviewForm();
    bindIntegrationButtons();
    bindRetirementCalculator();
    bindConsentForm();
    bindReset();
    updatePortalCounts();
    renderAuditLog();
    renderIntegrationLog();
    renderAnalytics();
    if (state.reviews.length) {
      renderList('#review-list', state.reviews.map((item) => `${item.id} / ${item.reviewType} / ${item.nextReviewDate}`), 'No synthetic reviews scheduled yet.');
    }
    saveState();
  }

  init();
})();
