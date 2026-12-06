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
| 2026-12-03 | Group | TMDB requests run 8 at a time and progress is saved to a CSV after every batch | ~70,000 requests: sequential would take hours, and a lost connection must not lose work |
| 2026-12-03 | Group | DNS-over-HTTPS fallback for api.themoviedb.org | DNS redirect tools (e.g. GoodbyeDPI) answered 127.0.0.1 for TMDB, so Python could not connect while the browser could |
| 2026-12-03 | Group | Embeddings saved to embeddings.npz together with the title ids and model name | Recomputing 70,000 embeddings takes 20–40 minutes; the ids make sure an old file is never used for new data |
| 2026-12-03 | Group | Flask auto-reloader turned off | It imported the app twice, loading the model and data twice |

| 2026-12-03 | Group | Rows scroll with hover arrows (one small JS file), scrollbar hidden | Netflix-like browsing; the only JavaScript in the project, ~25 lines |
| 2026-12-03 | Group | Best lists use IMDb weighted rating (m = 25,000 votes) | Plain rating put titles with few, very high votes above well-known classics |
| 2026-12-03 | Group | Separate Movies, Series and Categories pages; categories built from the genres found in the data | Easier browsing; no hard-coded genre list to keep up to date |
| 2026-12-03 | Group | `python app.py --public` turns debug mode off | The debug error page has a code console; it must never be reachable through a shared link |
| 2026-12-03 | Group | Series facts and episodes: IMDb episode file for structure and ratings, TMDB on page open for descriptions, status and images | Works offline with IMDb data; TMDB adds what IMDb does not have, and is cached in memory |
| 2026-12-03 | Group | Episode rating chart scaled between the season lowest and highest rating | On a 0-10 or 5-10 scale all bars looked the same height |
| 2026-12-06 | Group | Images served through /img/... by the app and cached in data/cache/images | Browsers on computers with a DNS redirect tool (GoodbyeDPI) could not load images from image.tmdb.org |
| 2026-12-07 | Group | Trailers stored as YouTube ids (trailers.csv, ~1-2 MB) and embedded next to the summary | Downloading videos would take terabytes and is not allowed; an id is enough to play it from YouTube |
