# AI Session Log

This file is an activity summary, not a raw event export. A selected transcript excerpt copied from the actual Copilot conversation is in [`copilot-transcript-excerpt.md`](copilot-transcript-excerpt.md). It omits tool payloads and is not a complete export.

- The user supplied the Daily Brew take-home assignment and selected Part B + Part C.
- The AI created the knowledge base, evaluation set, baseline, BM25-style retrieval, fixed order-status replies, cache, provider interface, SQLite data layer, and Streamlit support dashboard in stages.
- Browser verification caught a CSS interpolation error and a Pandas timestamp type error; both were corrected and tested.
- The user pointed out missing ticket search and insufficient UI styling. Ticket search/reply logging and separate ticket cards were added after that feedback.
- Later code review caught zero-latency reporting for fixed/cache paths and carried-over token counts on cache hits; timing and cache accounting were corrected with tests.
- A follow-up Part C review replaced in-memory order scans with indexed SQLite lookups, added date-based overdue counting, and fixed repeatable sample-data generation.
- The current automated suite has 28 passing tests.
- No provider key was configured, so no real LLM benchmark or answer-quality score is claimed.
- A five-minute demo script is prepared in `DEMO_SCRIPT.md`; no screen recording was made in this session.
