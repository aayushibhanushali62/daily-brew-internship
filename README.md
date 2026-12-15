# Daily Brew Assignment

GitHub repository: https://github.com/aayushibhanushali62/daily-brew-internship

This submission implements **mandatory Part B** and **Part C** (the support “Where is my order?” tool).

## Run in under 5 minutes

Requirements: Python 3.10+.

```bash
python -m pip install -r requirements.txt
python -m unittest discover -s tests -v
python generate_data.py
python -m streamlit run streamlit_app.py
```

Open `http://127.0.0.1:8501` for the Streamlit dashboard. Search by phone, order ID, AWB, ticket ID, or ticket text. The standalone HTTP fallback runs with `python support_tool.py` on port `8000`. CLI search:

```bash
python support_tool.py 9876500011
python support_tool.py DB10231
python support_tool.py DL883201
```

For Brew Buddy benchmarks, copy `.env.example` to `.env`, set `LLM_API_KEY`, and set the provider base URL/model. The support tool does not need an API key. Never commit `.env`.

```bash
python baseline.py
python mine.py
python benchmark.py
```

## How it works

### Brew Buddy

- `baseline.py` preserves the starter approach and sends all 20 KB entries.
- `mine.py` retrieves the 3 keyword-relevant entries, skips order-status questions with a fixed response, and caches normalized near-duplicate questions.
- `llm.py` supports any OpenAI-compatible chat completions endpoint.

### Support tool

The sample CSVs are expanded to 1,000 orders and 1,000 tickets. Search by a full phone number, order ID, or AWB, then see every order for that customer newest first. Exact lookups use SQLite indexes rather than loading and scanning the full orders table for each search. Open-ticket reply text is editable in the web UI. It highlights:

- shipped more than 7 days ago and still not delivered;
- customers with more than one open ticket.

The sample schema has no `shipped_at` timestamp, so the overdue flag uses `created_at` as an explicit proxy. A production version should use the actual shipment timestamp.

The Streamlit dashboard includes open/overdue/repeat-ticket summary metrics, ticket status and flagged-only filters, and paginated ticket cards. Each ticket appears in its own bordered card with the customer message, status, channel, latest order, and any flags; reply editing is in the expandable action area. Search filters tickets by ticket ID, phone, or message text and includes tickets associated with a matching order. “Log reply (demo only)” persists the edited reply in SQLite for audit/demo purposes; it does not send an external email or WhatsApp message.

## Part B results

No provider key was configured for this project run, so real LLM benchmark measurements and manual answer-quality scores are **not available**. They have not been fabricated. The benchmark commands write `results_baseline.json` and `results_mine.json` only after successful provider calls.

| Version | Avg input tokens | Avg output tokens | Est. cost / 1,000 questions (₹) | Avg latency (s) | Good answers |
|---|---:|---:|---:|---:|---:|
| Baseline | Not measured | Not measured | Not measured | Not measured | Not scored |
| Mine | Not measured | Not measured | Not measured | Not measured | Not scored |

Project verification: **28 automated tests passed**. The Streamlit dashboard was launched and visually checked. These checks do not substitute for the missing provider benchmark or manual answer-quality scoring.

Cost formula: `(avg input tokens × input price per million + avg output tokens × output price per million) × 1000 / 1,000,000 × INR conversion rate`. Enter the exact provider prices and the actual provider currency conversion used. For a configured OpenAI-compatible model, update this table from the JSON outputs.

Measurement caveat: token counts come from `usage.prompt_tokens` and `usage.completion_tokens` in the provider response. `benchmark.py` must not be described as measured until the provider runs succeed.

## What I would do with another week

1. Configure a low-cost provider, run both 15-question benchmark passes, hand-score each answer against `eval/expected.md`, and replace the “Not measured” cells with recorded values and the exact model pricing.
2. Expand tests for Hinglish retrieval, ambiguous queries, unsupported topics, and medical/order safety; review every low-scoring response.
3. Add a real, permissioned support integration only after defining authentication, delivery failure handling, and audit requirements. The current reply action is local demo logging, not message delivery.
4. Validate the dashboard with support users, refine the queue filters, and package a repeatable deployment with sample data separated from production data.

## 100,000-order search

At 100,000 orders (one lakh), exact lookups remain fast with SQLite B-tree indexes: `order_id` (primary key), `awb`, and `customer_phone`. The composite index on `(customer_phone, created_at DESC)` returns all of a customer's orders newest first, while `(status, created_at)` supports overdue counts. This avoids scanning every order for each search.

## Dubai-ready extension

For a second country, keep country-specific config separate: delivery days, shipping thresholds, currency, tax, address validation, offer dates, and localized KB entries. Use entry metadata such as `country=UAE`, `language=en/ar`, and `active=true`, then filter retrieval by country/language instead of duplicating the entire knowledge base.

## Visual reference

The support interface is intentionally aligned with the warm, natural visual direction of Gutbasket:

- cream page background with deep-green brand areas;
- editorial serif headings paired with clean sans-serif controls;
- rounded search and action controls;
- restrained borders, soft cards, and low-contrast surfaces;
- compact mobile layout with a horizontally scrollable order table.
