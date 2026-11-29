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

<div align="center">

# ⚡ AI Automation Triage Workflow

### End-to-end inbox triage & lead qualification automation — saves 4.1 hours/week with confidence-threshold human fallback

[![License: MIT](https://img.shields.io/badge/License-MIT-22c55e.svg?style=for-the-badge)](LICENSE)
[![Python 3.11+](https://img.shields.io/badge/Python-3.11%2B-3b82f6.svg?style=for-the-badge&logo=python&logoColor=white)](https://python.org)
[![FastAPI](https://img.shields.io/badge/FastAPI-0.115%2B-009688.svg?style=for-the-badge&logo=fastapi&logoColor=white)](https://fastapi.tiangolo.com)
[![Tests Passing](https://img.shields.io/badge/Tests-2%2F2%20Passing-brightgreen.svg?style=for-the-badge&logo=pytest&logoColor=white)](tests/)
[![HF Spaces](https://img.shields.io/badge/🤗%20Live%20Demo-HF%20Spaces-FFD21E.svg?style=for-the-badge)](https://huggingface.co/spaces/kushagragupta-23/ai-automation-triage-workflow)
[![BART-MNLI](https://img.shields.io/badge/NLP-BART--MNLI%20Classify-blueviolet.svg?style=for-the-badge)](https://huggingface.co/facebook/bart-large-mnli)

<br/>

### 🟢 [**▶ Try the Live Demo on Hugging Face Spaces**](https://huggingface.co/spaces/kushagragupta-23/ai-automation-triage-workflow)
> Paste any support email or lead message — get instant severity, team routing, SLA, and confidence score.

![Overview Banner](assets/overview-banner.png)

</div>

---

## 🚀 What This Does

A **production-ready automation pipeline** that classifies incoming messages (support tickets, sales leads, emails) by severity and routes them to the right team — with a confidence-threshold fallback to humans when the model isn't sure.

```
Incoming Message → HF Zero-Shot Classify → Confidence Check
                                                │
                                     ≥ 0.75 → Auto-route + SLA tag
                                     < 0.75 → Human fallback queue
```

**Measured impact on a 60-message pilot:**

| Metric | Result |
|--------|--------|
| ⏱️ Hours saved / week | **4.1 hrs** |
| ✅ Auto-routed correctly | **87%** |
| 🧑 Escalated to humans | **13%** (confidence < 0.75) |
| 🔁 Webhook idempotency | 100% (deduped by message hash) |

---

## 🤗 Hugging Face Spaces — Live Demo

> **[https://huggingface.co/spaces/kushagragupta-23/ai-automation-triage-workflow](https://huggingface.co/spaces/kushagragupta-23/ai-automation-triage-workflow)**

The live demo lets you:
- 📨 **Paste any email or support message** and get instant structured triage output
- 🏷️ **See severity prediction** (`critical` / `high` / `medium` / `low`) via BART zero-shot
- 👥 **See team routing** (`engineering`, `billing`, `security`, `product`, `customer support`)
- ⏰ **Get SLA bucket** (P1: 15min / P2: 2hr / P3: 24hr / P4: 72hr)
- 📊 **View weekly pilot stats** — real ROI numbers from a 60-message run
- 🔁 **Test idempotency** — submit the same message twice, see it deduplicated

Add your `HF_TOKEN` as a Space secret to enable live BART-MNLI inference.

![Live Demo](assets/demo.gif)

---

## ✨ Key Features

| Feature | Detail |
|---------|--------|
| 🤖 **HF Zero-Shot Classifier** | BART-MNLI predicts severity & team — no training data needed |
| 📊 **Confidence Fallback** | Messages below 0.75 confidence auto-escalate to human queue |
| ⏰ **SLA Minute Buckets** | P1–P4 SLA tiers auto-assigned based on severity |
| 🔁 **Webhook Idempotency** | Duplicate webhooks deduplicated by content hash |
| 🗄️ **SQLite/PostgreSQL Ledger** | Every ticket stored with full audit trail |
| 📈 **ROI Dashboard** | Weekly stats: messages handled, hours saved, escalation rate |
| 🌐 **Activepieces Blueprint** | Drop-in MIT-licensed workflow automation blueprint |

---

## 🏗️ Architecture

```
┌───────────────────────────────────────────────────────────┐
│                    Triage Pipeline                         │
│                                                           │
│  Webhook/API  ──►  Idempotency Check (hash dedup)         │
│                              │                            │
│                    HF BART-MNLI Zero-Shot                 │
│                    ├── Severity: critical/high/med/low    │
│                    └── Team: eng/billing/security/...     │
│                              │                            │
│                    Confidence Gate (threshold: 0.75)      │
│                    ├── ≥ 0.75 → Auto-route + SLA tag      │
│                    └── < 0.75 → Human fallback queue      │
│                              │                            │
│                    SQLite/PostgreSQL Ledger               │
│                    └── Weekly ROI aggregation             │
└───────────────────────────────────────────────────────────┘
```

---

## ⚡ Quick Start

```bash
git clone https://github.com/kushagragupta-23/ai-automation-triage-workflow
cd ai-automation-triage-workflow

echo "HF_TOKEN=hf_your_token_here" > .env

pip install -e ".[dev]"
uvicorn src.triage_workflow:create_app --factory --reload
# Open http://localhost:8000
```

```bash
# Or with Docker
docker compose up
```

---

## 🧪 API Reference

| Method | Endpoint | Description |
|--------|----------|-------------|
| `POST` | `/triage` | Submit message for classification |
| `GET` | `/queue/human` | View human fallback queue |
| `GET` | `/stats/weekly` | Weekly ROI & throughput stats |
| `GET` | `/health` | Health check |
| `GET` | `/docs` | Interactive Swagger UI |

```bash
# Triage a support ticket
curl -X POST http://localhost:8000/triage \
  -H "Content-Type: application/json" \
  -d '{"message": "Production database is down, all users affected!", "source": "email"}'
# → {"severity": "critical", "team": "engineering", "sla_minutes": 15, "confidence": 0.94}
```

---

## 📁 Project Structure

```
ai-automation-triage-workflow/
├── src/
│   ├── triage_workflow.py    # FastAPI app, classifier, ledger, SLA logic
│   └── hf_classifier.py     # BART-MNLI severity & team classifier
├── tests/
│   └── test_triage.py       # 2 pytest tests
├── assets/
├── Dockerfile
└── docker-compose.yml
```

---

## 🎬 Screenshots

| Triage & Automation UI | Live Lead Classification |
|---|---|
| ![UI](assets/ss-home.png) | ![Classification](assets/ss-demo-run.png) |
| **60-Msg Pilot (4.1 hrs/wk saved)** | **OpenAPI Docs** |
| ![Pilot ROI](assets/ss-benchmark.png) | ![Swagger](assets/ss-swagger-api.png) |

---

## 🛠️ Tech Stack

`FastAPI` · `Pydantic` · `BART-large-MNLI` · `HF Inference API` · `SQLite` · `pytest` · `Docker` · `Activepieces`

---

## 🔗 Links

| Resource | URL |
|----------|-----|
| 🤗 Live Demo | [huggingface.co/spaces/kushagragupta-23/ai-automation-triage-workflow](https://huggingface.co/spaces/kushagragupta-23/ai-automation-triage-workflow) |
| 📦 GitHub | [github.com/kushagragupta-23/ai-automation-triage-workflow](https://github.com/kushagragupta-23/ai-automation-triage-workflow) |
| 🤖 BART-MNLI Model | [huggingface.co/facebook/bart-large-mnli](https://huggingface.co/facebook/bart-large-mnli) |

---

## 📄 License

MIT © [Kushagra Gupta](https://github.com/kushagragupta-23)
