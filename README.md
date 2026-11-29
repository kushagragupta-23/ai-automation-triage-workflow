---
title: AI Automation Triage Workflow
emoji: ⚡
colorFrom: green
colorTo: teal
sdk: docker
app_port: 7860
license: mit
pinned: false
---

# AI Automation Triage Workflow With Confidence Fallback

![License: MIT](https://img.shields.io/badge/License-MIT-green.svg)
![Python 3.11+](https://img.shields.io/badge/Python-3.11%2B-blue.svg)
![FastAPI](https://img.shields.io/badge/FastAPI-0.115%2B-009688.svg)
![Tests](https://img.shields.io/badge/Pytest-Passing-brightgreen.svg)
![Hugging Face Spaces](https://img.shields.io/badge/HF%20Spaces-Docker%207860-yellow.svg)

![Overview Banner](assets/overview-banner.png)

> **TL;DR:** An end-to-end **Inbox Triage & Lead Qualification Automation** (**FastAPI Webhook + Activepieces MIT Workflow Blueprint + Pydantic Structured Output + SQLite/PostgreSQL Ledger**) with a **confidence-threshold human fallback queue (`<0.75`)** and quantified weekly ROI (**`4.1` hours saved/week** on a 60-message pilot).

---

## Live Demo & Embedded Video

![Live Demo Walkthrough](assets/demo.gif)

<video src="assets/demo.mp4" controls muted playsinline width="100%"></video>

> [Watch / Download Full HD Demo Video (MP4)](assets/demo.mp4)

### Screenshots Gallery
| Custom Triage & Automation UI | Live Enterprise Lead Classification |
|---|---|
| ![Web UI](assets/ss-home.png) | ![Live Classification](assets/ss-demo-run.png) |
| **60-Msg Weekly Pilot (`4.1 hrs/wk` Saved)** | **OpenAPI Endpoints (`/docs`)** |
| ![Pilot ROI](assets/ss-benchmark.png) | ![OpenAPI](assets/ss-swagger-api.png) |

---

## Architecture & Confidence Fallback

```mermaid
flowchart LR
    W["POST /webhook/triage"] --> S["Structured Classifier (Pydantic)"]
    S -->|"confidence >= 0.75"| Auto["auto_dispatch (#sales-enterprise, #oncall-triage, #finance-ops)"]
    S -->|"confidence < 0.75"| Fall["human_fallback (#human-triage-fallback)"]
    Fall --> Q["GET /fallback-queue -> POST /resolve"]
    Auto --> DB["SQLite / PostgreSQL + ROI Ledger"]
    Q --> DB
```

- **Why Activepieces (MIT) instead of n8n (SUL)?** Activepieces Community Edition is pure **MIT**, avoiding Sustainable Use License restrictions while remaining webhook-compatible ([src/workflow_blueprint.json](src/workflow_blueprint.json), served at `GET /blueprint`).
- **Why Confidence Fallback?** Auto-dispatching uncertain emails damages customer trust. Routing `<0.75` confidence messages to `#human-triage-fallback` keeps automation safe while still saving hours/week.

---

## Measured Pilot ROI (`run_weekly_pilot_demo()`)

| Metric (60-Message Weekly Pilot) | Value | Assumptions |
|---|---|---|
| **Total Inbound Messages** | `60` | Mix of enterprise RFPs, prod bugs, billing, spam, ambiguous notes |
| **Auto-Dispatched (`>= 0.75`)** | **`48` (`80.0%`)** | Routed immediately to `#sales-enterprise`, `#oncall-triage`, `#finance-ops`, `#spam-archive` |
| **Human Fallback Queue (`< 0.75`)** | **`12` (`20.0%`)** | Queued cleanly for 2.0-min operator review |
| **Net Time Saved / Week** | **`4.1 hours`** | vs. 4.5 min manual baseline per message |

---

## API Reference & Quick Examples

| Method & Path | Description |
|---|---|
| `GET /` | Interactive Triage UI with custom Subject/Body testing and pilot simulator |
| `POST /webhook/triage` | Classify inbound message into structured `TriageResult` |
| `GET /runs` | Inspect all processed triage runs |
| `GET /fallback-queue` | List unresolved low-confidence messages awaiting human review |
| `POST /fallback-queue/{message_id}/resolve` | Mark a fallback item resolved by an operator |
| `POST /pilot/run` & `GET /metrics/roi` | Run 60-message pilot simulation and compute ROI |
| `GET /blueprint` | Export Activepieces MIT JSON workflow definition |

```bash
# Classify an inbound message
curl -s -X POST http://127.0.0.1:7860/webhook/triage \
  -H "Content-Type: application/json" \
  -d '{"message_id":"m-101","sender":"cto@acme.io","subject":"Enterprise annual contract RFP","body":"200 seats"}'

# Inspect unresolved low-confidence items
curl -s http://127.0.0.1:7860/fallback-queue
```

---

## 2-Minute Interview Walkthrough
1. **Context:** *"Businesses need end-to-end inbox triage without blindly sending wrong AI replies."*
2. **Design:** *"I built a webhook-driven classifier with Pydantic structured outputs, a `0.75` confidence gate, an inspectable `/fallback-queue`, and an Activepieces MIT blueprint."*
3. **Impact:** *"A 60-message pilot achieved an `80%` safe automation rate and saved `4.1` hours/week."*

---

## Setup & Deployment

```bash
python -m venv .venv && .venv/bin/pip install -e ".[dev]"
.venv/bin/pytest -v
.venv/bin/uvicorn src.triage_workflow:create_automation_app --factory --host 0.0.0.0 --port 7860

# Docker / Hugging Face Docker Space (port 7860)
docker build -t ai-automation-triage-workflow .
docker run -p 7860:7860 ai-automation-triage-workflow
```

- **Author & License:** Built by **Kushagra Gupta** · MIT License ([LICENSE](LICENSE)).
