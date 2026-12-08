# Movie Recommender

**Topic code:** SE307-XX  <!-- TODO: fill in -->

A chat-style movie and TV series recommender written in Python. The user describes what they feel like watching ("a slow, sad film set in space", "a funny series after 2015") and the program finds matching titles from IMDb data, showing posters, genres, year and IMDb rating. The home page works like a streaming site, with rows such as *Trending Now*, *Top Rated – Last 10 Years*, *Hidden Gems* and genre rows.

## Members

| Name | Student no. | GitHub username | Main part |
|---|---|---|---|
| Member 1 | | | `movies/data_pipeline.py` – IMDb data loading and filtering |
| Member 2 | | | `movies/tmdb_client.py` – summaries, posters, trending |
| Member 3 | | | `movies/recommender.py` – embeddings and ranking |
| Member 4 | | | `movies/chatbot.py` – reading filters from user text |
| Member 5 | | Batuhanozcelkk | `movies/home_sections.py`, `app.py` – home page rows and web app |

## What the project does

- **Chat recommendation:** the user's message is turned into a sentence embedding and compared with the plot summaries of every title. Filters written in the message (type, year, genre) are applied in Python, and the best matches are re-ranked using IMDb rating.
- **Home page rows:** trending titles, top rated movies and series of the last 10 years, hidden gems (high rating, few votes) and one row per genre.
- **Detail view:** poster, summary, genres, year and IMDb rating for each title, a YouTube trailer next to the summary, and for series the seasons, status and an episode panel with ratings.
- **Profiles:** a Netflix-style "Who's watching?" screen. A profile has only a name and one of 36 avatars drawn for this project, with no password, e-mail or other personal data (stored in `data/profiles.db`).
- **Taste quiz:** every new profile answers 25 questions, then picks at least 5 genres and at least 5 favourite titles (no upper limit). The result is a viewer type and a personal **For You** list, also shown as the first row of the home page.
- **Watched list:** "I watched this" on every title page; watched titles get a tick everywhere, are listed under the profile menu (Switch profile / Watched) and are left out of For You.
- **Search:** title search in the top bar that tolerates typos and unfinished words.
- **Browse all:** the full catalogue with filters (type, genre, years, rating, sort) and pages; every home row has a *See all* link.

## How it works

```
IMDb + TMDB data → data_pipeline.py → tmdb_client.py → recommender.py → chatbot.py → app.py (Flask)
```

All logic is in Python. HTML templates (Jinja) and one CSS file are only used to display results.

## Installation and running

Requires Python 3.10 or newer.

```bash
git clone https://github.com/Batuhanozcelkk/Movie-Recommender.git
cd Movie-Recommender
python -m venv venv
# Windows: venv\Scripts\activate   macOS/Linux: source venv/bin/activate
pip install -r requirements.txt
python app.py
```

Then open http://127.0.0.1:5000 in a browser.

Until the full dataset is built, the app runs in **demo mode** with `data/sample/titles_sample.csv` (50 well-known titles with short spoiler-free summaries written for this project, placeholder ratings). A "Demo data" badge is shown in this mode.

If `sentence-transformers` cannot be installed or the model cannot be downloaded, the recommender automatically falls back to TF-IDF word matching.

**Optional – posters and live trending:** copy `.env.example` to `.env` and add a free TMDB API key. Then run `python scripts/add_posters.py` once to download poster links. Without a key the app still runs, with coloured cards instead of posters and local data for the trending row.

**Building the full dataset (optional, about 1 hour):** add a TMDB API key to `.env`, then run `python scripts/build_dataset.py`. It downloads the IMDb files, filters them and fetches a summary and poster for every title from TMDB. Progress is saved, so it can be stopped and started again. The first app start afterwards computes the embeddings once (20–40 minutes) and saves them to `data/processed/embeddings.npz`.

## Data sources

- IMDb Non-Commercial Datasets – https://developer.imdb.com/non-commercial-datasets/ (titles, genres, ratings, vote counts)
- TMDB API – https://www.themoviedb.org/ (plot summaries, posters, trending list). *This product uses the TMDB API but is not endorsed or certified by TMDB.*

No personal data is stored. The app has no user accounts.

## Folder structure

```
Movie-Recommender/
├── app.py                 # Flask web app (entry point)
├── movies/                # all program logic
│   ├── data_pipeline.py
│   ├── tmdb_client.py
│   ├── recommender.py
│   ├── chatbot.py
│   ├── home_sections.py   # home rows, Browse all, categories
│   ├── search.py          # typo-tolerant title search
│   ├── profiles.py        # SQLite profile store
│   ├── avatars.py         # 36 SVG avatars drawn in Python
│   ├── quiz.py            # 25 questions, taste profile, viewer types
│   └── taste.py           # For You recommendations
├── scripts/
│   ├── build_dataset.py   # builds data/processed/titles.csv from raw files
│   ├── add_posters.py     # adds TMDB poster links to a titles CSV
│   └── fetch_trailers.py  # finds a YouTube trailer for every title (trailers.csv)
├── templates/             # Jinja HTML templates
├── static/                # CSS and images
├── data/
│   ├── raw/               # downloaded IMDb files (not in git)
│   ├── processed/         # full prepared dataset (titles.csv)
│   └── sample/            # small demo dataset
├── tests/                 # pytest tests
└── docs/
    └── decisions.md       # design and code decisions log
```

## Running the tests

```bash
pytest
```

## Who did what

TODO: fill in at the end, consistent with the commit history.

## Presentation video

TODO: link

## External code, libraries and AI tools

| Tool | Used for |
|---|---|
| pandas | loading and filtering the datasets |
| sentence-transformers (`paraphrase-multilingual-MiniLM-L12-v2`) | turning summaries and user messages into embeddings |
| scikit-learn | cosine similarity |
| Flask | web server and HTML templates |
| requests | TMDB API calls |
| pytest | tests |
| Claude (Anthropic) | TODO: describe what it was used for (planning, code suggestions, review…) |
