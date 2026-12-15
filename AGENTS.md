# Daily Brew project instructions

## Context and structure

- Implement the fictional Daily Brew take-home assignment, specifically Part B and Part C.
- Gutbasket is a visual/business reference only. Do not copy its private content or change the Daily Brew brand.
- `kb/` contains one structured text file per knowledge-base entry.
- `eval/` contains the 15-question evaluation set, expected-answer rubric, and validation script.
- `baseline.py` preserves the full-KB starter approach; `mine.py` contains retrieval, fixed order replies, and caching.
- `llm.py` handles OpenAI-compatible provider requests and reads secrets from environment configuration.
- `data/` contains source CSVs; `generate_data.py` creates the sample data and SQLite database.
- `support_tool.py` contains support-domain logic and the standard-library fallback server/CLI.
- `streamlit_app.py` is the primary internal support UI.
- `tests/` contains focused unit tests.

## Setup and commands

Use Python 3.10+ and install dependencies with:

```bash
python -m pip install -r requirements.txt
python generate_data.py
python -m unittest discover -s tests -v
python -m streamlit run streamlit_app.py
```

For Brew Buddy API runs, copy `.env.example` to `.env` and set a valid provider key and model configuration. The support dashboard itself does not need an API key.

## Conventions and safety

- Keep changes small, readable, and beginner-explainable; follow existing Python formatting and naming.
- Preserve the baseline behavior of loading every KB entry.
- Keep health questions conservative: never give medical advice; refer customers to a doctor.
- Keep order-status responses factual and hand off to support when customer-specific data is needed.
- Add focused tests for changed behavior and run the test suite before reporting success.
- Never invent provider usage, answer scores, token counts, costs, or latency measurements.
- Label local reply logging as demo-only; do not imply it sends an email or WhatsApp message.
- Never commit `.env`, API keys, or other credentials. Commit `.env.example` only.
- Do not replace Daily Brew with the Gutbasket reference brand.
