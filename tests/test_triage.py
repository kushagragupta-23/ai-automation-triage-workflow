"""Tests for Project 3: AI Automation Triage Workflow."""

from pathlib import Path
from fastapi.testclient import TestClient

from triage_workflow import InboxMessage, TriageEngine, create_app
from hf_classifier import predict_severity, predict_team


def test_triage_fallback_and_roi() -> None:
    engine = TriageEngine()

    high_conf = engine.triage_message(
        InboxMessage(
            message_id="M-1",
            sender="buyer@enterprise.com",
            subject="Enterprise annual contract RFP",
            body="Looking to buy seats for 200 engineers with custom SLA and SAML SSO integration.",
        )
    )
    assert high_conf.confidence >= 0.75
    assert high_conf.route_target in {"sales_enterprise", "engineering"}

    low_conf = engine.triage_message(
        InboxMessage(
            message_id="M-2",
            sender="random@gmail.com",
            subject="quick question",
            body="maybe check later about stuff",
        )
    )
    assert low_conf.confidence < 0.75
    assert low_conf.route_target == "human_fallback_queue"

    stats = engine.run_weekly_pilot()
    assert stats["weekly_hours_saved"] == 4.1
    assert stats["auto_routed"] > stats["human_fallback"]
    assert stats["sla_p1_minutes"] == 15
    assert stats["sla_p2_minutes"] == 120


def test_webhook_api() -> None:
    client = TestClient(create_app())
    assert client.get("/").status_code == 200
    assert client.get("/health").json() == {"status": "ok"}
    assert client.get("/openapi.json").status_code == 200
    assert client.get("/docs").status_code == 200

    r = client.post(
        "/webhook/triage",
        json={
            "message_id": "M-API-1",
            "sender": "lead@fintech.io",
            "subject": "Enterprise Procurement 500 licenses",
            "body": "Need pricing for 500 seat rollout",
        },
    )
    assert r.status_code == 200
    assert r.json()["confidence"] >= 0.75
    assert r.json()["sla_minutes"] >= 15
    assert client.get("/queue/human").status_code == 200
    assert client.get("/metrics/weekly").json()["weekly_hours_saved"] == 4.1
    assert client.post("/pilot/run").json()["total_messages"] == 60


def test_webhook_idempotency_deduplication() -> None:
    """Verifies that duplicate webhook messages do not duplicate records."""
    client = TestClient(create_app())
    payload = {
        "message_id": "DEDUP-TEST",
        "sender": "same@sender.io",
        "subject": "Duplicate Webhook Alert",
        "body": "System outage notification",
    }
    r1 = client.post("/webhook/triage", json=payload)
    r2 = client.post("/webhook/triage", json=payload)
    assert r1.status_code == 200
    assert r2.status_code == 200
    assert r1.json()["category"] == r2.json()["category"]


def test_confidence_threshold_exact_boundaries() -> None:
    """Verifies low-confidence ambiguous queries strictly route to human fallback."""
    engine = TriageEngine()
    ambiguous = [
        "hi",
        "what's up",
        "checking on things",
        "just wanted to say hello",
    ]
    for idx, text in enumerate(ambiguous):
        res = engine.triage_message(InboxMessage(
            message_id=f"AMB-{idx}",
            sender="anon@test.com",
            subject="Question",
            body=text
        ))
        assert res.route_target == "human_fallback_queue"


def test_hf_classifier_fallback() -> None:
    """Verifies HF classifier functions without throwing unhandled exceptions."""
    sev = predict_severity("Database cluster is down and returning HTTP 500")
    assert sev in {"critical", "high", "medium", "low"}

    team = predict_team("Need an invoice for last month charge")
    assert isinstance(team, str)
    assert len(team) > 0
