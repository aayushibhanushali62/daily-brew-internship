# Five-Minute Demo Script

## 0:00–0:45 — Introduction
Explain that the submission implements mandatory Brew Buddy cost improvement and the support order tool.

## 0:45–1:30 — Streamlit
Search for `9876500011`. Point out newest-first orders, editable suggested replies, overdue shipped orders, and open-ticket flags.

## 1:30–2:15 — SQLite and data
Explain CSV-to-SQLite generation, indexes, and why the tool scales better than repeated CSV filtering.

## 2:15–3:30 — Brew Buddy
Show the 15-question eval set, structured KB, BM25 retrieval, fixed order replies, and cache.

## 3:30–4:15 — Benchmark
After running both versions with a configured provider, show `benchmark.py` and the measured README table. Explain the cost formula and which values are provider-reported. Do not present placeholder or mock values as real measurements. If the provider is not configured, state that the benchmark remains incomplete rather than implying results exist.

## 4:15–5:00 — AI mistake
Walk through one genuine mistake from `AI_NOTES.md`, how it was noticed, the test or browser check that verified the correction, and the corrected implementation.
