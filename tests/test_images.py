from movies import images


class Response:
    def __init__(self, status=200, kind="image/jpeg"):
        self.status_code, self.headers, self.content = status, {"Content-Type": kind}, b"jpegbytes"


def test_local_url():
    assert images.local_url("/abc.jpg") == "/img/w500/abc.jpg"
    assert images.local_url("/abc.jpg", "w300") == "/img/w300/abc.jpg"
    assert images.local_url(None) is None and images.local_url(float("nan")) is None
    assert images.local_url("/../../secret.txt") is None


def test_downloads_once_then_uses_cache(tmp_path, monkeypatch):
    calls = []
    monkeypatch.setattr(images.requests, "get", lambda url, timeout: calls.append(url) or Response())
    first = images.cached_image("w500", "abc.jpg", tmp_path)
    second = images.cached_image("w500", "abc.jpg", tmp_path)
    assert first == second and first.read_bytes() == b"jpegbytes"
    assert calls == ["https://image.tmdb.org/t/p/w500/abc.jpg"]


def test_rejects_bad_requests(tmp_path, monkeypatch):
    monkeypatch.setattr(images.requests, "get", lambda url, timeout: Response(404))
    assert images.cached_image("w500", "missing.jpg", tmp_path) is None
    assert images.cached_image("original", "abc.jpg", tmp_path) is None     # size not allowed
    assert images.cached_image("w500", "..%2Fapp.py", tmp_path) is None     # not an image name
    monkeypatch.setattr(images.requests, "get", lambda url, timeout: Response(kind="text/html"))
    assert images.cached_image("w500", "page.jpg", tmp_path) is None
