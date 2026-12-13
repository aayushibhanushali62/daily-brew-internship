# AI Notes

## Three places AI output was wrong or sub-optimal

1. **The first cache test used a phrase that was not a true near duplicate.** I caught this by seeing that its expected key differed under token normalization, corrected the test to use punctuation-only variation, and documented that cache matching is normalized by stopword removal.
2. **The restyled web page initially interpolated CSS braces through `str.format()`.** It produced a `KeyError: 'font-family'`; escaping the braces and retesting the HTTP response fixed the crash.
3. **The Streamlit UI passed Pandas `Timestamp` objects into the overdue helper.** The browser test exposed a crash from the type mismatch; I hardened `parse_time()` and added a timestamp-focused unit test.

## One decision made against the AI suggestion

I rejected a dependency-heavy React/Flask setup and used Python's standard library plus CSV/SQLite-friendly data structures. This keeps setup under five minutes, avoids unnecessary install risk, and is sufficient for the requested CLI/web UI and 1,000-row dataset.
