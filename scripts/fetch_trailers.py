"""Find a YouTube trailer for every title and save data/processed/trailers.csv.

Run once:  python scripts/fetch_trailers.py      (about 45 minutes for ~63,000 titles)

Only the YouTube id of each trailer is stored (11 characters), so the file
stays around 1-2 MB; the video itself plays from YouTube on the detail page.
Progress is saved as it goes: stop it any time and run it again to continue.
Titles where TMDB has no trailer are saved with an empty id and not asked again.
Needs TMDB_API_KEY in .env.
"""

import csv
import os
import sys
import time
from concurrent.futures import ThreadPoolExecutor, as_completed
from pathlib import Path

import pandas as pd

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT))

from movies import dns_fallback  # noqa: E402
from movies.tmdb_client import TMDBClient  # noqa: E402

TITLES_FILE = ROOT / "data" / "processed" / "titles.csv"
TRAILERS_FILE = ROOT / "data" / "processed" / "trailers.csv"


def load_done(path: Path = TRAILERS_FILE) -> set[str]:
    if not path.exists():
        return set()
    return set(pd.read_csv(path, usecols=["tconst"])["tconst"])


def fetch_trailers(client: TMDBClient, titles: pd.DataFrame, workers: int = 8,
                   path: Path = TRAILERS_FILE) -> tuple[int, int]:
    """Look up trailers for the titles not done yet. Returns (found, failed)."""
    done = load_done(path)
    todo = titles[~titles["tconst"].isin(done)][["tconst", "kind"]].itertuples(index=False)
    todo = list(todo)
    print(f"{len(done):,} already done, {len(todo):,} to go")
    if not todo:
        return 0, 0

    new_file = not path.exists()
    found = failed = 0
    started = time.time()
    pool = ThreadPoolExecutor(max_workers=workers)
    try:
        with open(path, "a", newline="", encoding="utf-8") as f:
            writer = csv.writer(f)
            if new_file:
                writer.writerow(["tconst", "trailer"])
            futures = {pool.submit(client.trailer_for, t.tconst, t.kind): t.tconst for t in todo}
            for n, future in enumerate(as_completed(futures), 1):
                try:
                    key = future.result()
                    writer.writerow([futures[future], key or ""])
                    found += bool(key)
                except ConnectionError as error:
                    failed += 1          # not written, so it is tried again next run
                    if failed in (1, 10, 100, 1000):
                        print(f"\n  request failed ({failed}x): {error}")
                if n % 200 == 0 or n == len(todo):
                    f.flush()
                    rate = n / (time.time() - started)
                    left = (len(todo) - n) / rate / 60
                    print(f"\r  {n:,}/{len(todo):,}  trailers found: {found:,}  "
                          f"({rate:.0f}/s, about {left:.0f} min left)   ", end="", flush=True)
    finally:
        pool.shutdown(wait=False, cancel_futures=True)
    print()
    return found, failed


def main():
    try:
        from dotenv import load_dotenv
        load_dotenv(ROOT / ".env")
    except ImportError:
        pass
    client = TMDBClient(os.getenv("TMDB_API_KEY"), cache=False)
    if not client.has_key:
        sys.exit("TMDB_API_KEY is missing. Copy .env.example to .env and paste your key.")
    if not TITLES_FILE.exists():
        sys.exit("data/processed/titles.csv is missing. Run scripts/build_dataset.py first.")

    if dns_fallback.enable_for("api.themoviedb.org"):
        print("System DNS looks blocked for TMDB, using DNS over HTTPS.")
    problem = client.check()
    if problem:
        sys.exit(f"TMDB test request failed: {problem}")

    # most voted first, so the best known titles get their trailer early
    titles = pd.read_csv(TITLES_FILE, usecols=["tconst", "kind", "numVotes"])
    titles = titles.sort_values("numVotes", ascending=False)
    try:
        found, failed = fetch_trailers(client, titles)
    except KeyboardInterrupt:
        print("\nStopped. Progress is saved; run the script again to continue.")
        return
    total = (pd.read_csv(TRAILERS_FILE, keep_default_na=False)["trailer"] != "").sum()
    print(f"Done. {total:,} of {len(titles):,} titles have a trailer.")
    if failed:
        print(f"{failed:,} requests failed. Run the script again to retry only those.")
    print("Restart the app to show them.")


if __name__ == "__main__":
    main()
