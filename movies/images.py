"""Posters and episode images, served by our own app.

Owner: Member 2

Image files live on TMDB's image server (image.tmdb.org). Letting the browser
load them directly fails on computers where a DNS redirect tool such as
GoodbyeDPI blocks TMDB. So pages point to /img/<size>/<file> on our own app;
the app downloads the file once (with the same DNS-over-HTTPS fallback as the
API client) and keeps it in data/cache/images for every later visit.
"""

import re
from pathlib import Path

import requests

IMAGE_HOST = "image.tmdb.org"
SIZES = {"w300", "w500"}
NAME = re.compile(r"[A-Za-z0-9_-]+\.(jpg|jpeg|png|webp)")


def local_url(tmdb_path, size: str = "w500") -> str | None:
    """'/abc.jpg' from TMDB  ->  '/img/w500/abc.jpg' on our app (None if there is no image)."""
    if not isinstance(tmdb_path, str) or not tmdb_path.strip():
        return None
    name = tmdb_path.strip().lstrip("/")
    return f"/img/{size}/{name}" if NAME.fullmatch(name) else None


def is_valid(size: str, name: str) -> bool:
    """Only sizes and file names TMDB uses, so the cache can never be pointed elsewhere."""
    return size in SIZES and bool(NAME.fullmatch(name))


def cached_image(size: str, name: str, cache_dir: Path, timeout: float = 10) -> Path | None:
    """Path of the image in the cache, downloading it first if needed. None if unavailable."""
    if not is_valid(size, name):
        return None
    path = Path(cache_dir) / size / name
    if path.exists():
        return path
    try:
        response = requests.get(f"https://{IMAGE_HOST}/t/p/{size}/{name}", timeout=timeout)
    except requests.RequestException:
        return None
    if response.status_code != 200 or not response.headers.get("Content-Type", "").startswith("image/"):
        return None
    path.parent.mkdir(parents=True, exist_ok=True)
    partial = path.with_suffix(path.suffix + ".part")
    partial.write_bytes(response.content)
    partial.replace(path)   # a half-written file never gets the real name
    return path
