"""Build data/processed/titles.csv: the full dataset used by the app.

Run once:  python scripts/build_dataset.py

Steps
1. Download the IMDb files (title.basics, title.ratings) into data/raw/
   if they are missing or older than 7 days.
2. Filter them with movies/data_pipeline.py (feature films, series and
   mini-series only, no shorts / reality / adult, enough votes).
3. Ask TMDB for each title's plot summary and poster. This is the slow
   part (about 70,000 requests), so it runs several requests at a time and
   saves its progress to data/processed/tmdb_details.csv. If it is stopped
   (Ctrl+C, internet cut, computer off) it continues where it left off.
4. Keep only titles that have a summary and save data/processed/titles.csv.
5. Save every numbered episode of the kept series (season, number, name,
   year, IMDb rating) to data/processed/episodes.csv.gz.

Needs TMDB_API_KEY in .env. Options:
    --limit N      only process the N most voted titles (quick test)
    --workers N    parallel TMDB requests (default 8)
    --episodes     only redo step 5, using the titles.csv that already exists
"""

import argparse
import csv
import os
import sys
import time
from concurrent.futures import ThreadPoolExecutor, as_completed
from pathlib import Path

import pandas as pd
import requests

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT))

from movies import dns_fallback  # noqa: E402
from movies.data_pipeline import build_imdb_list, load_episodes, load_ratings  # noqa: E402
from movies.tmdb_client import TMDBClient  # noqa: E402

RAW = ROOT / "data" / "raw"
PROCESSED = ROOT / "data" / "processed"
IMDB_URL = "https://datasets.imdbws.com/"
IMDB_FILES = ["title.basics.tsv.gz", "title.ratings.tsv.gz"]
EPISODE_FILE = "title.episode.tsv.gz"
DETAILS_FILE = PROCESSED / "tmdb_details.csv"
OUTPUT_FILE = PROCESSED / "titles.csv"
EPISODES_OUTPUT = PROCESSED / "episodes.csv.gz"
MAX_AGE_DAYS = 7
APP_COLUMNS = ["tconst", "primaryTitle", "kind", "titleType", "startYear", "endYear",
               "runtimeMinutes", "genres", "averageRating", "numVotes", "overview", "poster"]


# ---------- step 1: download ----------

def download(name: str) -> Path:
    target = RAW / name
    if target.exists() and time.time() - target.stat().st_mtime < MAX_AGE_DAYS * 86400:
        print(f"  {name}: already downloaded")
        return target
    RAW.mkdir(parents=True, exist_ok=True)
    partial = target.with_suffix(".part")
    with requests.get(IMDB_URL + name, stream=True, timeout=30) as response:
        response.raise_for_status()
        total = int(response.headers.get("Content-Length", 0))
        done = 0
        with open(partial, "wb") as f:
            for block in response.iter_content(chunk_size=1 << 20):
                f.write(block)
                done += len(block)
                if total:
                    print(f"\r  {name}: {done / total:6.1%} of {total / 1e6:.0f} MB", end="")
    print()
    partial.replace(target)   # only a complete download gets the real name
    return target


# ---------- step 3: TMDB details with resume ----------

def load_done() -> set[str]:
    if not DETAILS_FILE.exists():
        return set()
    return set(pd.read_csv(DETAILS_FILE, usecols=["tconst"])["tconst"])


def fetch_one(client: TMDBClient, tconst: str) -> dict:
    found = client.find_by_imdb_id(tconst)
    if found is None and client.last_error:
        raise ConnectionError(client.last_error)
    found = found or {}
    return {"tconst": tconst, "overview": found.get("overview") or "",
            "poster": found.get("poster_path") or ""}


def fetch_details(client: TMDBClient, ids: list[str], workers: int = 8) -> None:
    done = load_done()
    todo = [i for i in ids if i not in done]
    print(f"  {len(done):,} already done, {len(todo):,} to go")
    if not todo:
        return

    new_file = not DETAILS_FILE.exists()
    started, failures = time.time(), 0
    pool = ThreadPoolExecutor(max_workers=workers)
    try:
        with open(DETAILS_FILE, "a", newline="", encoding="utf-8") as f:
            writer = csv.DictWriter(f, fieldnames=["tconst", "overview", "poster"])
            if new_file:
                writer.writeheader()
            futures = [pool.submit(fetch_one, client, t) for t in todo]
            for n, future in enumerate(as_completed(futures), 1):
                try:
                    writer.writerow(future.result())
                except ConnectionError as error:
                    failures += 1   # not written, so it is tried again next run
                    if failures in (1, 10, 100, 1000):
                        print(f"\n  request failed ({failures}x): {error}")
                if n % 200 == 0 or n == len(todo):
                    f.flush()
                    rate = n / (time.time() - started)
                    left = (len(todo) - n) / rate / 60
                    print(f"\r  {n:,}/{len(todo):,}  ({rate:.0f}/s, about {left:.0f} min left)   ",
                          end="", flush=True)
    finally:
        # on Ctrl+C, drop the requests that have not started instead of waiting for them
        pool.shutdown(wait=False, cancel_futures=True)
    print()
    if failures:
        print(f"  {failures:,} requests failed. Run the script again to retry only those.")


# ---------- step 4: final file ----------

def build_final(imdb: pd.DataFrame) -> pd.DataFrame:
    details = pd.read_csv(DETAILS_FILE, dtype=str, keep_default_na=False)
    details = details.drop_duplicates("tconst", keep="last")
    titles = imdb.merge(details, on="tconst", how="inner")
    titles = titles[titles["overview"].str.strip().str.len() > 20]
    titles["poster"] = titles["poster"].replace("", None)
    titles = titles[APP_COLUMNS].sort_values("numVotes", ascending=False)
    titles.to_csv(OUTPUT_FILE, index=False)
    return titles


def build_episodes(basics: Path, ratings: Path, titles: pd.DataFrame) -> pd.DataFrame:
    series_ids = titles.loc[titles["kind"] == "series", "tconst"]
    episodes = load_episodes(download(EPISODE_FILE), basics, load_ratings(ratings), series_ids)
    episodes.to_csv(EPISODES_OUTPUT, index=False)   # .gz name: pandas compresses it
    return episodes


def main():
    parser = argparse.ArgumentParser(description=__doc__.split("\n")[0])
    parser.add_argument("--limit", type=int, help="only the N most voted titles")
    parser.add_argument("--workers", type=int, default=8)
    parser.add_argument("--episodes", action="store_true", help="only build episodes.csv.gz")
    args = parser.parse_args()

    if args.episodes:
        if not OUTPUT_FILE.exists():
            sys.exit("titles.csv does not exist yet. Run the script without --episodes first.")
        print("Building the episode list (takes a few minutes)")
        basics, ratings = (download(name) for name in IMDB_FILES)
        episodes = build_episodes(basics, ratings, pd.read_csv(OUTPUT_FILE))
        print(f"Done: {len(episodes):,} episodes of {episodes['parentTconst'].nunique():,} series "
              f"saved to {EPISODES_OUTPUT.relative_to(ROOT)}. Restart the app to use them.")
        return

    try:
        from dotenv import load_dotenv
        load_dotenv(ROOT / ".env")
    except ImportError:
        pass
    client = TMDBClient(os.getenv("TMDB_API_KEY"), cache=False)
    if not client.has_key:
        sys.exit("TMDB_API_KEY is missing. Copy .env.example to .env and paste your key.")

    address = dns_fallback.enable_for("api.themoviedb.org")
    if address:
        print(f"System DNS looks blocked for TMDB, using DNS over HTTPS ({address}).")
    problem = client.check()
    if problem:
        sys.exit(f"TMDB test request failed: {problem}")
    print("TMDB connection OK.")

    print("1/5 Downloading IMDb files")
    basics, ratings = (download(name) for name in IMDB_FILES)

    print("2/5 Filtering titles (takes a minute or two)")
    PROCESSED.mkdir(parents=True, exist_ok=True)
    imdb = build_imdb_list(basics, ratings).sort_values("numVotes", ascending=False)
    if args.limit:
        imdb = imdb.head(args.limit)
    counts = imdb["kind"].value_counts()
    print(f"  {len(imdb):,} titles: {counts.get('movie', 0):,} movies, "
          f"{counts.get('series', 0):,} series")

    print("3/5 Getting summaries and posters from TMDB")
    try:
        fetch_details(client, list(imdb["tconst"]), workers=args.workers)
    except KeyboardInterrupt:
        print("\nStopped. Progress is saved; run the script again to continue.")
        return

    print("4/5 Saving the final dataset")
    titles = build_final(imdb)
    with_poster = titles["poster"].notna().sum()
    print(f"  {len(titles):,} titles with a summary ({with_poster:,} with a poster)")

    print("5/5 Building the episode list for series")
    episodes = build_episodes(basics, ratings, titles)
    print(f"Done: {len(episodes):,} episodes of {episodes['parentTconst'].nunique():,} series")
    print(f"Saved to {OUTPUT_FILE.relative_to(ROOT)}. Restart the app to use it.")


if __name__ == "__main__":
    main()
