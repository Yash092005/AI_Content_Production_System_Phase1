# AI Content Production System

An AI-powered platform for generating, revising, and validating brand-aware web content through a structured production pipeline.

## Overview

The system combines research, content strategy, generation, revision, and quality assurance in a Streamlit-based workflow.

## Key Features

- AI-powered content generation and revision
- Fiction Generation
- Dynamic Content Strategy
- Research and evidence collection
- Deterministic rule validation and AI-assisted QA
- Brand and canonical content rules
- Multiple AI provider integration: Gemini, Groq, and NVIDIA
- Provider routing, fallback, and quota-aware handling
- Streamlit Studio and Configuration interfaces

## Technology Stack

- Python
- Streamlit
- Google Gemini API
- Groq API
- NVIDIA NIM API
- Pandas, NumPy, Requests
- python-dotenv
- Pytest

## Production Workflow

```text
User Request
    ↓
Strategy & Rules
    ↓
Research & Evidence
    ↓
Content Generation
    ↓
Revision
    ↓
QA & Validation
    ↓
Ready for Delivery
```

## Project Structure

```text
AI_Content_Production_System_Phase1/
├── app.py
├── app/
│   ├── ai/
│   ├── config/
│   ├── pipeline/
│   ├── reference/
│   ├── strategy/
│   └── ui/
├── data/
├── tests/
├── .streamlit/
├── .env.example
├── .gitignore
├── requirements.txt
└── README.md
```

## Setup & Installation

**1. Clone the repository**

```bash
git clone https://github.com/Yash092005/AI_Content_Production_System_Phase1.git
cd AI_Content_Production_System_Phase1
```

**2. Create and activate a virtual environment**

```bash
python -m venv .venv
```

Windows:

```powershell
.venv\Scripts\activate
```

**3. Install dependencies**

```bash
pip install -r requirements.txt
```

**4. Configure environment variables**

Copy `.env.example` to `.env` and add your provider credentials.

Never commit real API keys or secrets.

**5. Run the application**

```bash
streamlit run app.py
```

## Testing

Run the automated test suite:

```bash
python -m pytest tests -q
```

Latest integration validation:

- 288 tests passed
- 8 subtests passed
- No test failures

## Deployment

The application is deployed on Render.

**Build Command:**

```bash
pip install -r requirements.txt
```

**Start Command:**

```bash
streamlit run app.py --server.address=0.0.0.0 --server.port=$PORT
```

Production credentials are configured through environment variables and are not stored in the repository.

## Security

- Keep API keys and credentials private.
- Never commit `.env` or production secrets.
- Use `.env.example` for configuration documentation.

## Current Status

**Production: Live**

Latest integration includes NVIDIA provider support, Fiction Generation, and Dynamic Content Strategy.

Latest integration commit: `20e69b6`

## Repository

[GitHub – AI Content Production System Phase 1](https://github.com/Yash092005/AI_Content_Production_System_Phase1)

---

**Project:** AI Content Production System
**Language:** Python
**Framework:** Streamlit
**Status:** Production / Live
