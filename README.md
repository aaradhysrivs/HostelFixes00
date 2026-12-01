# HostelFixes — Hostel Grievance Intelligence System

**HostelFixes** is an AI-powered hostel maintenance and grievance intelligence platform built to eliminate repeat infrastructure complaints through root-cause clustering, explainable repeat-risk prediction, and pre-closure verification.

---

## Core Capabilities & Architecture

1. **Dual-Portal Role-Based Access Control (`auth.py`, `app.py`)**
   - **Student Portal:** Submit categorized maintenance tickets with sanitized descriptions, track live resolution status, and review preventive alerts.
   - **Warden / Supervisor Portal:** Monitor hostel-wide complaint clusters, inspect high-risk repeat failures, and enforce quality checks before closing tickets.
2. **Semantic Root-Cause Clustering (`src/nlp_engine.py`)**
   - Uses `all-MiniLM-L6-v2` (`sentence-transformers`) and cosine similarity to group recurring complaints by underlying infrastructure cause (e.g., recurring plumbing pressure drops vs. isolated leaks).
3. **Explainable Repeat-Risk Predictor (`src/risk_model.py`)**
   - Uses an **XGBoost** classifier to predict repeat-failure probability and renders feature-level XAI explanations via Altair charts.
4. **Pre-Closure Gatekeeper (`app.py`)**
   - Requires photographic evidence and runs multimodal verification (Google Gemini API with deterministic offline fallback) before a supervisor can mark a chronic issue as resolved.

---

## Security Hardening

- **Salted Password Hashing:** Passwords are hashed using **PBKDF2-HMAC-SHA256** (`600,000` iterations, 16-byte cryptographic random salt) and verified in constant time via `hmac.compare_digest`.
- **Brute-Force Rate Limiting:** Locks login attempts for 60 seconds after 5 consecutive failed attempts per username/session.
- **Zero Hardcoded Secrets:** All API keys and demo credentials (`GEMINI_API_KEY`, `DEMO_WARDEN_PASS`, `DEMO_STUDENT_PASS`) are loaded strictly from environment variables / Streamlit Secrets.
- **Input & Upload Sanitization:** Escapes user-submitted complaint text (`html.escape` + `src/validator.py`), enforces length caps, strips raw stack traces from UI warnings, and caps image uploads at **5 MB**.

---

## WCAG Accessibility Compliance

- **High-Contrast & Large Text Mode (WCAG AAA):** Sidebar toggle switches the interface to pure `#000000` / `#FFFFFF` high contrast with scaled `18px` typography and `1.6` line height.
- **Keyboard Navigation (WCAG 2.4.7 & 2.5.5):** Enforces high-visibility `#FFD166` `:focus-visible` outlines across all interactive controls and `44px` minimum button touch targets.
- **Colorblind-Safe Data Visualization (WCAG 1.4.1):** Uses the Okabe-Ito vermilion/blue palette (`#D55E00` / `#0072B2`) for XAI charts paired with expandable screen-reader data tables (`st.dataframe`).
- **Semantic Structure:** Maintains strict heading hierarchy (`<h1>` → `<h2>` → `<h3>`) and programmatic `help` descriptions on all form inputs.

---

## Project Structure

```text
hostel/
├── app.py                  # Main Streamlit application & dual-portal UI
├── auth.py                 # PBKDF2-HMAC-SHA256 authentication & rate-limiting
├── requirements.txt        # Pinned Linux-compatible dependencies
├── .env.example            # Environment variable template
├── .streamlit/config.toml  # Theme configuration
├── src/
│   ├── data_gen.py         # Synthetic hostel grievance dataset generator
│   ├── nlp_engine.py       # SentenceTransformer semantic clustering
│   ├── risk_model.py       # XGBoost repeat-risk scoring & feature drivers
│   └── validator.py        # Input sanitization & schema validation
└── tests/
    └── test_pipeline.py    # Automated pytest suite