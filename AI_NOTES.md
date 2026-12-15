# AI Notes

## Three places AI output was wrong or sub-optimal

1. **The initial Part C search did not support its scale claim.** Streamlit loaded and scanned the full orders table, and substring SQL lookups could not use the B-tree indexes. I checked the actual query plans, moved search and dashboard counts to indexed SQLite queries, and added tests that verify index use. I also found that the data generator failed on a second run because `reply_log` already existed; `IF NOT EXISTS` now preserves the local log, verified across regeneration.
2. **The restyled web page initially interpolated CSS braces through `str.format()`.** It produced a `KeyError: 'font-family'`; escaping the braces and retesting the HTTP response fixed the crash.
3. **The optimized assistant initially reported zero latency for fixed/cache answers and reused the original provider token counts on cache hits.** Code review showed this would misstate both response time and API usage. I changed timing to `perf_counter()` across the full path, set cache-hit API tokens to zero, and added focused tests.

## One decision made against the AI's initial implementation direction

The AI initially built the support page as a standard-library HTTP server. I chose Streamlit as the primary interface, while keeping the lightweight server/CLI fallback, because the assignment benefits from a more usable internal dashboard with filters, expandable ticket actions, and editable replies. The UI remains explicitly demo-only for sending: it records a reply locally rather than pretending to contact a customer.
