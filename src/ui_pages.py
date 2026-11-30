from __future__ import annotations

from portfolio_ui import render_page


def render_triage_page() -> str:
    body = """
  <section class="metrics">
    <div class="metric good"><div class="metric-label">Hours saved weekly</div><div class="metric-value" id="m-hours">4.1</div><div class="metric-note">Measured in the 60-message pilot</div></div>
    <div class="metric accent"><div class="metric-label">Auto-routed</div><div class="metric-value" id="m-auto">48</div><div class="metric-note">Messages dispatched without humans</div></div>
    <div class="metric warn"><div class="metric-label">Fallback threshold</div><div class="metric-value">0.75</div><div class="metric-note">Low-confidence work is escalated</div></div>
    <div class="metric"><div class="metric-label">P1 SLA</div><div class="metric-value" id="m-sla">15m</div><div class="metric-note">Critical response target</div></div>
  </section>

  <main class="workspace">
    <section class="panel">
      <div class="panel-header"><h2 class="panel-title">Webhook intake</h2><span class="panel-tag">Idempotent triage</span></div>
      <div class="panel-body stack">
        <div><div class="field"><label>Message presets</label></div><div class="chip-row"><button class="chip" data-scenario="lead">Enterprise lead</button><button class="chip" data-scenario="bug">Production outage</button><button class="chip" data-scenario="billing">Billing issue</button><button class="chip" data-scenario="ambiguous">Ambiguous fallback</button></div></div>
        <div class="grid-2"><div class="field"><label for="message_id">Message ID</label><input id="message_id" value="msg-demo-001"></div><div class="field"><label for="sender">Sender</label><input id="sender" value="ops@example.com"></div></div>
        <div class="field"><label for="subject">Subject</label><input id="subject" value="Enterprise annual contract RFP for 250 seats"></div>
        <div class="field"><label for="body">Message body</label><textarea id="body">We need SOC2 details, pricing, implementation timeline, and a demo for procurement this week.</textarea></div>
        <div class="actions"><button class="btn" id="triage-btn">Classify and route</button><button class="btn secondary" id="pilot-btn">Run 60-message pilot</button><button class="btn ghost" id="queue-btn">Load human queue</button></div>
      </div>
    </section>

    <section class="panel output">
      <div class="panel-header"><h2 class="panel-title">Routing decision</h2><span class="panel-tag" id="route-tag">Ready</span></div>
      <div class="panel-body stack">
        <div class="result-banner" id="triage-banner"><strong>Awaiting webhook</strong><span>Submit a message to see category, confidence, SLA, and routing evidence.</span></div>
        <div class="empty-state" id="empty-state"><div><div class="empty-icon">⚡</div><strong>No automation run yet</strong><p>The output will include confidence gating, lead score, team routing, SLA minutes, suggested replies, and fallback queue state.</p></div></div>
        <div id="result-wrap" class="stack hidden">
          <div class="kv-grid" id="decision-grid"></div>
          <div id="confidence-bar"></div>
          <div><div class="field"><label>Suggested reply</label></div><div class="answer" id="reply"></div></div>
        </div>
        <div id="ops-wrap" class="hidden stack"><div class="field"><label>Operational output</label></div><div id="ops-content"></div></div>
      </div>
    </section>
  </main>
"""
    script = r"""
const scenarios = {
  lead: { sender:'procurement@enterprise.example', subject:'Enterprise annual contract RFP for 250 seats', body:'We need SOC2 details, pricing, implementation timeline, and a demo for procurement this week.' },
  bug: { sender:'cto@customer.example', subject:'Production 500 error timeout on webhook', body:'Our production integration is down. Every webhook returns a 500 error and traceback. This is blocking all users.' },
  billing: { sender:'finance@customer.example', subject:'Missing VAT ID on October invoice', body:'Please correct the invoice and resend the receipt for our accounting team.' },
  ambiguous: { sender:'user@example.com', subject:'Quick question', body:'Hello, can someone help with the thing we discussed?' }
};
function newId() { return 'msg-' + String(Date.now()).slice(-8); }
document.querySelectorAll('[data-scenario]').forEach(btn => btn.addEventListener('click', () => {
  const s = scenarios[btn.dataset.scenario]; $('message_id').value = newId(); $('sender').value = s.sender; $('subject').value = s.subject; $('body').value = s.body;
  document.querySelectorAll('[data-scenario]').forEach(b => b.classList.remove('active')); btn.classList.add('active'); triage();
}));
async function loadMetrics() {
  try { const m = await requestJSON('/metrics/weekly'); $('m-hours').textContent = m.weekly_hours_saved; $('m-auto').textContent = m.auto_routed; $('m-sla').textContent = m.sla_p1_minutes + 'm'; } catch {}
}
function setBanner(kind, title, note) { const el = $('triage-banner'); el.className = 'result-banner ' + kind; el.innerHTML = `<strong>${esc(title)}</strong><span>${esc(note)}</span>`; }
function renderDecision(data) {
  $('empty-state').classList.add('hidden'); $('result-wrap').classList.remove('hidden'); $('ops-wrap').classList.add('hidden'); $('route-tag').textContent = data.route_target;
  const fallback = data.route === 'human_fallback'; setBanner(fallback ? 'warn' : 'good', fallback ? 'Escalated to human fallback' : 'Automatically dispatched', `${data.category} · ${Math.round(data.confidence * 100)}% confidence · ${data.target_channel}`);
  $('decision-grid').innerHTML = [field('Category', data.category), field('Urgency', data.urgency), field('Lead score', data.lead_score + '/100'), field('Route', data.route), field('Target', data.target_channel), field('SLA', data.sla_minutes + ' minutes')].join('');
  $('confidence-bar').innerHTML = progress(Math.round(data.confidence * 100), 'Classifier confidence');
  $('reply').textContent = data.suggested_reply || 'No automatic reply is sent for this route. A human reviewer owns the next response.';
}
async function triage() {
  const btn = $('triage-btn'); setBusy(btn, true, 'Routing…'); setBanner('', 'Running triage', 'Classifying and applying confidence gate.');
  try {
    const payload = { message_id: $('message_id').value || newId(), sender: $('sender').value, subject: $('subject').value, body: $('body').value };
    const data = await requestJSON('/webhook/triage', {method:'POST', headers:{'Content-Type':'application/json'}, body:JSON.stringify(payload)});
    renderDecision(data);
  } catch (err) { setBanner('bad', 'Triage failed', err.message); }
  finally { setBusy(btn, false, 'Classify and route'); }
}
function renderOps(title, content) {
  $('empty-state').classList.add('hidden'); $('ops-wrap').classList.remove('hidden');
  $('ops-content').innerHTML = `<div class="item-card"><div class="item-head"><span class="item-title">${esc(title)}</span></div><div class="item-body">${content}</div></div>`;
}
async function runPilot() {
  const btn = $('pilot-btn'); setBusy(btn, true, 'Simulating…');
  try {
    const data = await requestJSON('/pilot/run', {method:'POST'});
    renderOps('60-message pilot ROI', `<div class="kv-grid">${field('Total messages', data.total_messages)}${field('Hours saved', data.weekly_hours_saved)}${field('Auto dispatched', data.auto_dispatched)}${field('Human fallback', data.human_fallback)}${field('Automation rate', Math.round((data.automation_rate || 0) * 100) + '%')}${field('Computed hours saved', data.hours_saved)}</div>`);
    setBanner('good', 'Pilot simulation complete', 'ROI metrics refreshed from idempotent webhook simulation.');
  } catch (err) { setBanner('bad', 'Pilot failed', err.message); }
  finally { setBusy(btn, false, 'Run 60-message pilot'); }
}
async function loadQueue() {
  try {
    const rows = await requestJSON('/fallback-queue');
    const html = rows.length ? `<div class="cards">${rows.map(r => `<article class="item-card"><div class="item-head"><span class="item-title">${esc(r.message_id)}</span><span class="score">${Math.round(r.confidence*100)}%</span></div><div class="item-body">${esc(r.category)} · ${esc(r.urgency)} urgency · ${esc(r.target_channel)}<br>${esc(r.suggested_reply || 'Awaiting human review')}</div></article>`).join('')}</div>` : 'Human fallback queue is empty.';
    renderOps('Human fallback queue', html); setBanner(rows.length ? 'warn' : 'good', 'Fallback queue loaded', `${rows.length} unresolved item(s).`);
  } catch (err) { setBanner('bad', 'Queue load failed', err.message); }
}
$('triage-btn').addEventListener('click', triage); $('pilot-btn').addEventListener('click', runPilot); $('queue-btn').addEventListener('click', loadQueue); loadMetrics(); window.setTimeout(() => { $('message_id').value = newId(); triage(); }, 420);
"""
    return render_page(
        title="AI Automation Triage Workflow",
        eyebrow="Workflow automation · Project 03",
        description="End-to-end webhook automation for inbound support and sales messages with deterministic SLA routing, confidence-threshold human fallback, idempotency controls, and measurable weekly ROI.",
        body=body,
        script=script,
        steps=[
            "Ingest idempotent webhook payloads and classify operational intent.",
            "Automate only confident routes; escalate ambiguity to humans.",
            "Quantify weekly ROI while preserving a complete audit ledger.",
        ],
        accent="#22c55e",
        accent_2="#38bdf8",
        theme="triage",
    )
