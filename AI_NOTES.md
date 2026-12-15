# AI Notes

## Three places AI output was wrong or sub-optimal

1. **The first cache test used a phrase that was not actually equivalent after normalization.** Before running the suite, I checked the tokenization: the candidate questions produced different keys. I changed the test to compare the same wording with punctuation/case differences, then ran the test suite.
2. **The restyled web page initially interpolated CSS braces through `str.format()`.** It produced a `KeyError: 'font-family'`; escaping the braces and retesting the HTTP response fixed the crash.
3. **The Streamlit UI passed Pandas `Timestamp` objects into the overdue helper.** The browser test exposed a crash from the type mismatch; I hardened `parse_time()` and added a timestamp-focused unit test.

## One decision made against the AI's initial implementation direction

The AI initially built the support page as a standard-library HTTP server. I chose Streamlit as the primary interface, while keeping the lightweight server/CLI fallback, because the assignment benefits from a more usable internal dashboard with filters, expandable ticket actions, and editable replies. The UI remains explicitly demo-only for sending: it records a reply locally rather than pretending to contact a customer.
