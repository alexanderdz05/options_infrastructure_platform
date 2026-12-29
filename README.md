# FQE Options Infrastructure Platform

## Project Description

A synthetic options data platform built for the FQE club. It generates, stores, and serves realistic options quotes across 20 tickers using Black-Scholes pricing. Researchers can explore data through a web UI, query it via REST API, or pull it programmatically with the `fqe` Python SDK.

## Table of Contents

- [Objectives](#objectives)
- [Status & Roadmap](#status--roadmap)
- [Methodology & Workflow](#methodology--workflow)
- [Results & Visuals](#results--visuals)
- [Repository Structure](#repository-structure)
- [Getting Started](#getting-started)
- [Authors & Acknowledgements](#authors--acknowledgements)
- [References](#references)

---

## Objectives

- Build a clean, queryable options dataset that members can use for research without dealing with raw data or API licensing
- Price options realistically using Black-Scholes with per-ticker volatility calibrated to real-world behavior
- Make the data accessible three ways: web UI, REST API, and Python SDK

---

## Status & Roadmap

**Current Version:** v0.1.0  
**Stage:** Live (local)  
**Last Updated:** December 2026

### Roadmap

- **Phase 1 — Data pipeline:** Synthetic historical data generation (Aug–Nov 2026) ✅
- **Phase 2 — API & frontend:** FastAPI backend + React UI with filters and CSV export ✅
- **Phase 3 — Live simulator:** 15-minute intraday quote generation during market hours ✅
- **Phase 4 — SDK:** Python client with pagination, latest snapshot, and streaming (in-progress)
- **Phase 5 — Hosting:** Deploy to Supabase + Render + Vercel (in-progress)

---

## Methodology & Workflow

Options are priced using the Black-Scholes model. For each of 20 tickers, strikes are generated at ±15% of spot price in $5 increments, with expirations rolling 4 months forward. Each ticker has a calibrated base volatility (e.g. TSLA at 55%, SPY at 15%), and OTM options receive an IV smile boost. Underlying prices evolve via Geometric Brownian Motion — the same seed formula is used for both historical and live data to ensure price continuity.


### Workflow

1. Run `seed_historical.py` once to populate 315,000+ historical quotes (Aug–Nov 2026)
2. Start the FastAPI backend with `uvicorn app.main:app`
3. Start the React frontend with `npm run dev`
4. Optionally run `poll_live.py` to generate live 15-minute snapshots during market hours
5. Query data via the UI, the REST API, or the `fqe` Python SDK

---

## Results & Visuals

- **315,000+ quotes** generated across 20 tickers, Aug 3 – present
- **15 fields per quote:** symbol, timestamp, type, strike, underlying price, bid, ask, mid, IV, delta, volume, open interest, theoretical price
- **Live data** refreshes every 15 minutes during market hours (9:30 AM – 4:00 PM ET)
- **SDK** auto-paginates large queries and supports streaming new quotes as they arrive. Needs further testing

---

## Repository Structure

```plaintext
options_infrastructure_platform/
│
├── backend/
│   ├── app/
│   │   ├── models/        — SQLAlchemy database table definition
│   │   ├── schemas/       — Pydantic API response models
│   │   ├── routers/       — FastAPI route: GET /api/v1/options
│   │   └── providers/     — Black-Scholes pricing + synthetic data generation
│   ├── scripts/
│   │   ├── seed_historical.py   — One-time historical data seeder
│   │   └── poll_live.py         — Continuous live market simulator
│   ├── alembic/           — Database migrations
│   ├── tests/             — Unit tests
│   ├── compose.yaml       — Docker (PostgreSQL)
│   └── requirements.txt
│
├── frontend/
│   └── src/
│       ├── App.tsx        — Full UI: filters, table, API section
│       ├── App.css        — All styles + dark/light theme
│       ├── options.ts     — Types, constants, validation, CSV export
│       └── api.ts         — Fetch adapter connecting UI to backend
│
├── sdk/
│   └── fqe/
│       ├── client.py      — FQEClient: get_options, get_latest, stream
│       └── exceptions.py  — FQEError for non-200 API responses
│
└── README.md
```

---

## Getting Started

```bash
# Clone the repo
git clone https://github.com/BaruchFinancialQuantsEngineers-FQE/options-infrastructure-platform.git
cd options-infrastructure-platform

# Start the database
cd backend && docker compose up -d

# Install backend dependencies and seed data
pip install -r requirements.txt
python -m scripts.seed_historical

# Start the API
uvicorn app.main:app --reload

# In a new terminal, start the frontend
cd ../frontend
npm install && npm run dev

# (Optional) Run the live simulator
cd ../backend
python -m scripts.poll_live
```

### Using the SDK

```python
from fqe import FQEClient

client = FQEClient()  # points to localhost:8000 by default
quotes = client.get_options("SPY", start_date="2026-08-03", end_date="2026-08-05")
df = client.get_options("NVDA", option_type="call", as_dataframe=True)
```

---

## Authors & Acknowledgements

- **Alexander Dominguez Zhakav** — Project Lead, Backend, live simulator, SDK, infrastructure
- **Alexander K'Meyer** — Frontend development and testing
- **Suhrobjon Jurabaev** — Backend development, live simulator, providers, and testing

---

## References