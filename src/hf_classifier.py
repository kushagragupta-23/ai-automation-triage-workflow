"""Hugging Face Inference API for AI Automation Triage Workflow.

Uses text classification for ticket severity & routing.
"""
from __future__ import annotations

import json
import os
import urllib.error
import urllib.request
from pathlib import Path


def _load_token() -> str | None:
    token = os.getenv("HF_TOKEN")
    if token:
        return token
    env_file = Path(__file__).resolve().parents[1] / ".env"
    if env_file.exists():
        for line in env_file.read_text().splitlines():
            if line.startswith("HF_TOKEN="):
                return line.split("=", 1)[1].strip()
    return None


HF_TOKEN = _load_token()
_ZSC_URL = "https://api-inference.huggingface.co/models/facebook/bart-large-mnli"

SEVERITY_LABELS = ["critical", "high", "medium", "low"]
TEAM_LABELS = ["engineering", "billing", "customer support", "security", "product"]


def _hf_post(url: str, payload: dict) -> dict | list:
    if not HF_TOKEN:
        return {"labels": SEVERITY_LABELS, "scores": [0.1, 0.2, 0.4, 0.3]}
    data = json.dumps(payload).encode()
    req = urllib.request.Request(
        url, data=data,
        headers={"Authorization": f"Bearer {HF_TOKEN}", "Content-Type": "application/json"},
        method="POST",
    )
    try:
        with urllib.request.urlopen(req, timeout=30) as resp:
            return json.loads(resp.read())
    except Exception as exc:  # noqa: BLE001
        return {"error": str(exc)}


def predict_severity(text: str) -> str:
    """Predict ticket severity using zero-shot classification."""
    result = _hf_post(_ZSC_URL, {
        "inputs": text,
        "parameters": {"candidate_labels": SEVERITY_LABELS},
    })
    if "error" in result:
        return "medium"
    labels = result.get("labels", SEVERITY_LABELS)
    return labels[0] if labels else "medium"


def predict_team(text: str) -> str:
    """Predict routing team using zero-shot classification."""
    result = _hf_post(_ZSC_URL, {
        "inputs": text,
        "parameters": {"candidate_labels": TEAM_LABELS},
    })
    if "error" in result:
        return "customer support"
    labels = result.get("labels", TEAM_LABELS)
    return labels[0] if labels else "customer support"
