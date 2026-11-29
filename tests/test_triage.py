"""Tests for Project 3: AI Automation Triage Workflow."""

from pathlib import Path
from fastapi.testclient import TestClient

from triage_workflow import InboundMessage, TriageWorkflowEngine, create_automation_app, run_weekly_pilot_demo


def test_triage_fallback_and_roi(tmp_path: Path) -> None:
    engine = TriageWorkflowEngine(db_path=tmp_path / "triage.db", confidence_threshold=0.75)
    lead = engine.process(
        InboundMessage(
            message_id="m1",
            sender="cto@acme.io",
            subject="Enterprise annual contract RFP",
            body="Looking to buy seats for 200 engineers",
        )
    )
    assert lead.category == "enterprise_lead"
    assert lead.route == "auto_dispatch"
    assert lead.sla_minutes == 15
    # Duplicate webhook delivery must be idempotent
    engine.process(
        InboundMessage(
            message_id="m1",
            sender="cto@acme.io",
            subject="Enterprise annual contract RFP",
            body="Looking to buy seats for 200 engineers",
        )
    )
    assert len(engine.list_runs()) == 1

    ambig = engine.process(
        InboundMessage(
            message_id="m2",
            sender="pat@unknown.io",
            subject="Quick note",
            body="Checking in about next quarter",
        )
    )
    assert ambig.route == "human_fallback"

    roi = run_weekly_pilot_demo()
    assert roi["total_messages"] == 60.0
    assert roi["hours_saved"] == 4.1


def test_webhook_api() -> None:
    client = TestClient(create_automation_app())
    assert client.get("/").status_code == 200
    assert client.get("/health").json() == {"status": "ok"}
    assert client.get("/openapi.json").status_code == 200
    assert client.get("/blueprint").json()["license"] == "MIT"
    assert client.post("/pilot/run").json()["hours_saved"] == 4.1
    r = client.post("/webhook/triage", json={"message_id": "1", "sender": "a@b.com", "subject": "500 error", "body": "timeout"})
    assert r.status_code == 200
    assert r.json()["category"] == "technical_bug"
    f = client.post("/webhook/triage", json={"message_id": "fb-1", "sender": "x@y.com", "subject": "Hello", "body": "Checking in"})
    assert f.json()["route"] == "human_fallback"
    assert len(client.get("/fallback-queue").json()) == 1
    res = client.post("/fallback-queue/fb-1/resolve?note=Assigned%20to%20AE")
    assert res.status_code == 200
    assert res.json()["resolved"] is True
    assert len(client.get("/fallback-queue").json()) == 0
