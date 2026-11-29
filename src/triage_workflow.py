"""End-to-end inbox triage & lead qualification workflow with fallback and ROI metrics."""

from __future__ import annotations

import json
import sqlite3
from pathlib import Path
from typing import Literal, Optional

from fastapi import FastAPI
from fastapi.responses import HTMLResponse
from pydantic import BaseModel, Field


class InboundMessage(BaseModel):
    message_id: str
    sender: str
    subject: str
    body: str


class TriageResult(BaseModel):
    message_id: str
    category: Literal["enterprise_lead", "technical_bug", "billing", "spam", "ambiguous"]
    urgency: Literal["low", "medium", "high"]
    lead_score: int = Field(ge=0, le=100)
    confidence: float = Field(ge=0.0, le=1.0)
    route: Literal["auto_dispatch", "human_fallback"]
    target_channel: str
    sla_minutes: int = 120
    suggested_reply: str
    resolved: bool = False
    resolution_note: Optional[str] = None


class TriageWorkflowEngine:
    """Classifies inbound messages, routes low-confidence cases to fallback, and logs ROI."""

    def __init__(self, db_path: Optional[Path] = None, confidence_threshold: float = 0.75) -> None:
        self.db_path = db_path
        self.confidence_threshold = confidence_threshold
        self._memory_runs: list[TriageResult] = []
        if self.db_path is not None:
            self.db_path.parent.mkdir(parents=True, exist_ok=True)
            with sqlite3.connect(self.db_path) as conn:
                conn.execute(
                    """
                    CREATE TABLE IF NOT EXISTS triage_runs (
                        message_id TEXT PRIMARY KEY,
                        category TEXT,
                        urgency TEXT,
                        lead_score INTEGER,
                        confidence REAL,
                        route TEXT,
                        target_channel TEXT
                    )
                    """
                )

    def _classify_payload(self, msg: InboundMessage) -> TriageResult:
        text = f"{msg.subject} {msg.body}".lower()

        if any(k in text for k in ("buy seats", "enterprise", "annual contract", "demo", "rfp", "procurement")):
            confidence = 0.92
            category = "enterprise_lead"
            urgency = "high"
            lead_score = 88
            channel = "#sales-enterprise"
            reply = "Thanks for reaching out—routing you to our enterprise solutions architect today."
        elif any(k in text for k in ("500 error", "outage", "crash", "traceback", "down", "timeout")):
            confidence = 0.89
            category = "technical_bug"
            urgency = "high"
            lead_score = 20
            channel = "#oncall-triage"
            reply = "We logged your incident with our on-call engineering team."
        elif any(k in text for k in ("invoice", "billing", "receipt", "charge", "vat")):
            confidence = 0.84
            category = "billing"
            urgency = "medium"
            lead_score = 35
            channel = "#finance-ops"
            reply = "Our billing team has received your invoice question and will update you shortly."
        elif any(k in text for k in ("crypto giveaway", "win a free", "unsubscribe", "backlink")):
            confidence = 0.95
            category = "spam"
            urgency = "low"
            lead_score = 0
            channel = "#spam-archive"
            reply = ""
        else:
            confidence = 0.52
            category = "ambiguous"
            urgency = "medium"
            lead_score = 45
            channel = "#human-triage-fallback"
            reply = ""

        route: Literal["auto_dispatch", "human_fallback"] = (
            "auto_dispatch" if confidence >= self.confidence_threshold else "human_fallback"
        )
        if route == "human_fallback":
            channel = "#human-triage-fallback"

        sla_map = {"high": 15, "medium": 120, "low": 1440}
        return TriageResult(
            message_id=msg.message_id,
            category=category,
            urgency=urgency,
            lead_score=lead_score,
            confidence=confidence,
            route=route,
            target_channel=channel,
            sla_minutes=sla_map[urgency],
            suggested_reply=reply,
        )

    def process(self, msg: InboundMessage) -> TriageResult:
        # Idempotent webhook handling: avoid duplicate dispatches or inflated ROI
        for existing in self._memory_runs:
            if existing.message_id == msg.message_id:
                return existing
        result = self._classify_payload(msg)
        self._memory_runs.append(result)
        if self.db_path is not None:
            with sqlite3.connect(self.db_path) as conn:
                conn.execute(
                    """
                    INSERT OR REPLACE INTO triage_runs
                    (message_id, category, urgency, lead_score, confidence, route, target_channel)
                    VALUES (?, ?, ?, ?, ?, ?, ?)
                    """,
                    (
                        result.message_id,
                        result.category,
                        result.urgency,
                        result.lead_score,
                        result.confidence,
                        result.route,
                        result.target_channel,
                    ),
                )
        return result

    def list_runs(self, only_fallback: bool = False) -> list[TriageResult]:
        if only_fallback:
            return [r for r in self._memory_runs if r.route == "human_fallback" and not r.resolved]
        return list(self._memory_runs)

    def resolve_fallback(self, message_id: str, note: str = "Reviewed by operator") -> TriageResult:
        for idx, run in enumerate(self._memory_runs):
            if run.message_id == message_id:
                updated = run.model_copy(update={"resolved": True, "resolution_note": note})
                self._memory_runs[idx] = updated
                return updated
        raise KeyError(f"Unknown message_id: {message_id}")

    def compute_pilot_roi(self, manual_minutes_per_msg: float = 4.5, fallback_review_minutes: float = 2.0) -> dict[str, float]:
        """Compute measurable hours saved from automated triage vs manual review."""
        total = len(self._memory_runs)
        auto_count = sum(1 for r in self._memory_runs if r.route == "auto_dispatch")
        fallback_count = total - auto_count
        baseline_hours = (total * manual_minutes_per_msg) / 60.0
        actual_hours = (fallback_count * fallback_review_minutes) / 60.0
        hours_saved = max(0.0, baseline_hours - actual_hours)
        return {
            "total_messages": float(total),
            "auto_dispatched": float(auto_count),
            "human_fallback": float(fallback_count),
            "automation_rate": round(auto_count / max(1, total), 4),
            "hours_saved": round(hours_saved, 2),
        }


def run_weekly_pilot_demo() -> dict[str, float]:
    """Simulate a 1-week small pilot (60 inbound messages) and report hours saved."""
    engine = TriageWorkflowEngine()
    templates = [
        ("Enterprise annual contract RFP for 250 seats", "Need SOC2 and pricing"),
        ("Production 500 error timeout on webhook", "Traceback attached"),
        ("Missing VAT ID on October invoice", "Please resend receipt"),
        ("Free backlink SEO offer", "Click now"),
        ("Quick question about Q2 roadmap", "Can we chat next month?"),
    ]
    for i in range(60):
        subj, body = templates[i % len(templates)]
        engine.process(
            InboundMessage(
                message_id=f"msg-{i+1:03d}",
                sender=f"user{i+1}@example.com",
                subject=subj,
                body=body,
            )
        )
    return engine.compute_pilot_roi()


def create_automation_app() -> FastAPI:
    engine = TriageWorkflowEngine()
    app = FastAPI(title="Project 3 - AI Automation Triage Workflow", version="0.1.0")

    @app.get("/health")
    def health() -> dict[str, str]:
        return {"status": "ok"}

    @app.post("/webhook/triage", response_model=TriageResult)
    def webhook_triage(msg: InboundMessage) -> TriageResult:
        return engine.process(msg)

    @app.get("/metrics/roi")
    def roi_metrics() -> dict[str, float]:
        return engine.compute_pilot_roi()

    @app.post("/pilot/run")
    def pilot_run() -> dict[str, float]:
        return run_weekly_pilot_demo()

    @app.get("/blueprint")
    def blueprint() -> dict[str, object]:
        bp_path = Path(__file__).resolve().parent / "workflow_blueprint.json"
        return json.loads(bp_path.read_text(encoding="utf-8"))

    @app.get("/runs", response_model=list[TriageResult])
    def list_runs() -> list[TriageResult]:
        return engine.list_runs()

    @app.get("/fallback-queue", response_model=list[TriageResult])
    def fallback_queue() -> list[TriageResult]:
        return engine.list_runs(only_fallback=True)

    @app.post("/fallback-queue/{message_id}/resolve", response_model=TriageResult)
    def resolve_fallback(message_id: str, note: str = "Resolved by human reviewer") -> TriageResult:
        from fastapi import HTTPException

        try:
            return engine.resolve_fallback(message_id, note=note)
        except KeyError as exc:
            raise HTTPException(status_code=404, detail=str(exc)) from exc

    @app.get("/", response_class=HTMLResponse)
    def ui() -> HTMLResponse:
        return HTMLResponse(
            """<!doctype html>
<html lang="en"><head><meta charset="utf-8"><meta name="viewport" content="width=device-width,initial-scale=1">
<title>AI Automation Triage Workflow</title></head>
<body style="font-family:-apple-system,sans-serif;background:#020617;color:#f8fafc;margin:0;padding:32px;">
<main style="max-width:860px;margin:auto;">
  <h1 style="margin:0 0 6px;">AI Automation Triage Workflow &amp; ROI Tracker</h1>
  <p style="color:#94a3b8;margin-top:0;">Structured classification + confidence-threshold fallback (&lt;0.75) + weekly hours saved.</p>
  <div style="display:flex;gap:8px;flex-wrap:wrap;margin-bottom:12px;">
    <input id="subj" value="Enterprise annual contract RFP" style="flex:1;min-width:220px;padding:9px;border-radius:8px;border:1px solid #334155;background:#0f172a;color:#f8fafc;">
    <input id="body" value="Looking to buy seats for 200 engineers" style="flex:1;min-width:260px;padding:9px;border-radius:8px;border:1px solid #334155;background:#0f172a;color:#f8fafc;">
    <button onclick="sendMsg(subj.value, body.value)" style="padding:9px 14px;border-radius:8px;border:none;background:#38bdf8;color:#082f49;font-weight:700;cursor:pointer;">Run Triage</button>
  </div>
  <div style="display:flex;gap:8px;flex-wrap:wrap;margin-bottom:14px;">
    <button onclick="sendMsg('Enterprise annual contract RFP','Looking to buy seats for 200 engineers')" style="padding:8px 12px;border-radius:8px;border:1px solid #38bdf8;background:#0c4a6e;color:#e0f2fe;cursor:pointer;">Enterprise Lead</button>
    <button onclick="sendMsg('Production 500 error','API timeout with traceback')" style="padding:8px 12px;border-radius:8px;border:none;background:#f59e0b;color:#451a03;font-weight:700;cursor:pointer;">Prod Bug</button>
    <button onclick="sendMsg('Quick question','Checking in about next quarter')" style="padding:8px 12px;border-radius:8px;border:none;background:#a855f7;color:#fff;font-weight:700;cursor:pointer;">Ambiguous Fallback</button>
    <button onclick="runPilot()" style="padding:8px 12px;border-radius:8px;border:none;background:#22c55e;color:#052e16;font-weight:700;cursor:pointer;">Simulate 60-Msg Weekly Pilot</button>
  </div>
  <pre id="out" style="background:#0f172a;padding:16px;border-radius:10px;border:1px solid #1e293b;overflow:auto;white-space:pre-wrap;word-break:break-word;font-size:13px;">Click a button above...</pre>
</main>
<script>
async function sendMsg(subj, body){
  const r = await fetch('/webhook/triage',{method:'POST',headers:{'Content-Type':'application/json'},body:JSON.stringify({message_id:String(Date.now()),sender:'demo@company.io',subject:subj,body:body})});
  out.textContent = JSON.stringify(await r.json(), null, 2);
}
async function runPilot(){
  const r = await fetch('/pilot/run',{method:'POST'});
  out.textContent = JSON.stringify(await r.json(), null, 2);
}
const demoMode = new URLSearchParams(location.search).get('demo');
if (demoMode === '1') sendMsg('Enterprise annual contract RFP','Looking to buy seats for 200 engineers');
if (demoMode === '2') runPilot();
</script></body></html>"""
        )

    return app
