"""Add TMDB poster images to a titles CSV.

Usage:
    python scripts/add_posters.py                      # the demo file
    python scripts/add_posters.py data/processed/titles.csv

Needs TMDB_API_KEY in the .env file. Only rows without a poster are looked
up, so the script can be stopped and run again safely. Progress is saved
every 100 rows.
"""

import os
import sys
import time
from pathlib import Path

import pandas as pd

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT))

from movies.tmdb_client import TMDBClient  # noqa: E402

DEFAULT_FILE = ROOT / "data" / "sample" / "titles_sample.csv"


def lookup(client: TMDBClient, row) -> dict | None:
    if str(row["tconst"]).startswith("tt"):
        found = client.find_by_imdb_id(row["tconst"])
        if found:
            return found
    return client.search(row["primaryTitle"], row.get("startYear"), row["kind"])


def add_posters(path: Path, client: TMDBClient, save_every: int = 100) -> int:
    titles = pd.read_csv(path)
    if "poster" not in titles.columns:
        titles["poster"] = None
    titles["poster"] = titles["poster"].astype(object)
    todo = titles.index[titles["poster"].isna()]
    print(f"{len(todo)} of {len(titles)} titles need a poster")

    added = 0
    for n, i in enumerate(todo, 1):
        found = lookup(client, titles.loc[i])
        if found and found.get("poster_path"):
            titles.at[i, "poster"] = found["poster_path"]
            added += 1
        else:
            print("  no poster:", titles.at[i, "primaryTitle"])
        if n % save_every == 0:
            titles.to_csv(path, index=False)
            print(f"  {n}/{len(todo)} done")
        time.sleep(0.03)  # stay well under TMDB's rate limit

    titles.to_csv(path, index=False)
    return added


def main():
    try:
        from dotenv import load_dotenv
        load_dotenv(ROOT / ".env")
    except ImportError:
        pass
    client = TMDBClient(os.getenv("TMDB_API_KEY"))
    if not client.has_key:
        sys.exit("TMDB_API_KEY is missing. Copy .env.example to .env and paste your key.")

    problem = client.check()
    if problem:
        print(f"TMDB test request failed: {problem}")
        if "401" in problem:
            print("The key was rejected. Copy it again from themoviedb.org > Settings > API "
                  "and check there are no extra characters in .env.")
        elif "reach" in problem:
            print("Your browser may reach TMDB while Python cannot, usually because your internet provider's DNS\n"
                  "blocks it. Set your DNS to 8.8.8.8 / 9.9.9.9, or try another network (e.g. phone hotspot).")
        sys.exit(1)
    kind = "Read Access Token" if client.uses_token else "API Key"
    print(f"TMDB connection OK (using your {kind}).")

    path = Path(sys.argv[1]) if len(sys.argv) > 1 else DEFAULT_FILE
    added = add_posters(path, client)
    print(f"Added {added} posters to {path.name}. Restart the app to see them.")


if __name__ == "__main__":
    main()
