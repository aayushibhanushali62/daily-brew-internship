# AI instructions

- Build a small, dependency-light Python project for Daily Brew.
- Preserve the starter baseline behavior: it must continue to load every KB entry.
- Implement the cheaper assistant with keyword retrieval and fixed order-status replies.
- Keep API keys in environment variables only; commit `.env.example`, never `.env`.
- Use standard-library Python for the support web tool where practical.
- Add focused tests for retrieval, caching, order search, flags, and reply suggestions.
- Do not invent provider usage or benchmark results: mark runs as mock/demo unless a real API key was used.
- Keep README setup under five minutes and include all commands.
