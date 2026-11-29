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

![Overview Banner](assets/overview-banner.png)

Open-source end-to-end inbox triage & lead-qualification automation (**FastAPI Webhook + Activepieces MIT Blueprint + Pydantic Structured Outputs + ROI Tracker**) ready for Hugging Face Spaces.

---

## Live Demo & Embedded Video

![Live Demo Walkthrough](assets/demo.gif)

<video src="assets/demo.mp4" controls muted playsinline width="100%"></video>

> [Watch / Download Full HD Demo Video (MP4)](assets/demo.mp4)

### Screenshots Gallery
| Automation Control UI | Live Enterprise Lead Classification |
|---|---|
| ![Web UI](assets/ss-home.png) | ![Live Classification](assets/ss-demo-run.png) |
| **60-Msg Weekly Pilot (`4.1 hrs/wk` Saved)** | **OpenAPI Endpoints (`/docs`)** |
| ![Pilot ROI](assets/ss-benchmark.png) | ![OpenAPI](assets/ss-swagger-api.png) |

---

## Architecture & Fallback Routing

```mermaid
flowchart LR
    W["POST /webhook/triage"] --> S["Structured Classifier (Pydantic)"]
    S -->|confidence >= 0.75| Auto["Auto-Dispatch (#sales-enterprise, #oncall-triage, #finance-ops)"]
    S -->|confidence < 0.75| Fall["Fallback Queue (#human-triage-fallback)"]
    Auto --> DB["SQLite / PostgreSQL + ROI Ledger"]
    Fall --> DB
```

- **Why Activepieces (MIT) Blueprint?** Unlike n8n's Sustainable Use License (SUL), Activepieces Community Edition is pure MIT while supporting identical JSON webhook orchestration ([src/workflow_blueprint.json](src/workflow_blueprint.json), served at `GET /blueprint`).
- **Measured Pilot ROI (`run_weekly_pilot_demo()`):**
  - `60` weekly messages → **`48` auto-dispatched (`80%`)**, `12` routed to human fallback
  - **`4.1` hours saved/week** (at 4.5 min manual baseline vs 2.0 min fallback review)

## 2-Minute Interview Walkthrough
1. **Problem:** Naive LLM automations spam wrong replies when inbound messages are ambiguous.
2. **Solution:** Strict Pydantic schema + `0.75` confidence gate routing uncertain messages to `#human-triage-fallback`.
3. **Proof:** Quantified `80%` automation rate and `4.1 hrs/week` saved in `tests/test_triage.py`.

## Run Locally, Docker, or Hugging Face Spaces
```bash
python -m venv .venv && .venv/bin/pip install -e ".[dev]"
.venv/bin/pytest -v
.venv/bin/uvicorn src.triage_workflow:create_automation_app --factory --host 0.0.0.0 --port 7860
```
