"""Shared download helper: browser UA (some hosts 403 CI default UA),
retry with backoff, SHA-256 verification. Used by all fetch_*.py."""
import hashlib, time, urllib.request

UA = ("Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 "
      "(KHTML, like Gecko) Chrome/131.0 Safari/537.36")

def sha256(data: bytes) -> str:
    return hashlib.sha256(data).hexdigest()

def fetch(url: str, timeout: int = 300, retries: int = 3) -> bytes:
    last = None
    for i in range(retries):
        try:
            req = urllib.request.Request(url, headers={"User-Agent": UA})
            with urllib.request.urlopen(req, timeout=timeout) as resp:
                return resp.read()
        except Exception as e:  # noqa: BLE001 - retry any transient failure
            last = e
            if i + 1 < retries:
                time.sleep(5 * (i + 1))
    raise last

def fetch_verified(url: str, expected_sha256: str, label: str) -> bytes:
    data = fetch(url)
    got = sha256(data)
    if expected_sha256 and got != expected_sha256:
        raise SystemExit(f"{label}: sha256 mismatch\n  expected {expected_sha256}\n  got      {got}")
    return data
