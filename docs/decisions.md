# Design and code decisions

Write each decision here as you make it, with the date and your name. This makes the final report easy to write.

| Date | Who | Decision | Why |
|---|---|---|---|
| 2026-11-30 | Group | Flask + Jinja templates, all logic in Python | Course requires the main work in Python, not HTML/JS |
| 2026-11-30 | Group | Own embedding search instead of asking an LLM | Must not be a thin wrapper around an AI service; works offline and free |
| 2026-11-30 | Group | Multilingual model `paraphrase-multilingual-MiniLM-L12-v2` | Users may type in Turkish while summaries are in English |
| 2026-11-30 | Group | Rule-based filter parsing in the chat | Free, explainable, no API cost |
| 2026-11-30 | Group | Hidden Gems: rating ≥ 7.5 and 1,000–25,000 votes | Kept separate from the Top Rated rows (25,000+ votes) |
| 2026-11-30 | Group | No user accounts | Course forbids storing real personal data |
| 2026-12-01 | Group | "More like this" score = 55% story similarity + 35% genre overlap (Jaccard) + 10% rating | Story similarity alone matched titles on shared words like "family" across unrelated genres |
| 2026-12-01 | Group | Posters added once with a script, not on every page load | Fewer API calls, app works offline and without a key |
