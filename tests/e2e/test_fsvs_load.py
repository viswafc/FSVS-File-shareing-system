"""
Bounded load, latency percentile, and concurrent one-time-download test for FSVS.

Usage:
    FSVS_URL=http://127.0.0.1:53842 FSVS_USER=fsvsadmin FSVS_PASS=<pw> \
        python tests/e2e/test_fsvs_load.py
"""
import concurrent.futures
import http.cookiejar
import json
import os
import re
import statistics
import sys
import time
import urllib.parse
import urllib.request

BASE_URL = os.environ.get("FSVS_URL", "http://127.0.0.1:53842").rstrip("/")
USERNAME = os.environ.get("FSVS_USER", "fsvsadmin")
PASSWORD = os.environ.get("FSVS_PASS", "")


def percentile(values: list[float], p: float) -> float:
    if not values:
        return 0.0
    s = sorted(values)
    idx = min(len(s) - 1, max(0, int(round((p / 100.0) * (len(s) - 1)))))
    return s[idx]


def login_get_token() -> str:
    cj = http.cookiejar.CookieJar()
    opener = urllib.request.build_opener(urllib.request.HTTPCookieProcessor(cj))
    html = opener.open(f"{BASE_URL}/login", timeout=10).read().decode("utf-8", "ignore")
    m = re.search(r'name="csrf-token"\s+value="([^"]+)"', html)
    if not m:
        raise RuntimeError("CSRF token not found on /login")
    data = urllib.parse.urlencode({
        "username": USERNAME,
        "password": PASSWORD,
        "csrf-token": m.group(1),
    }).encode("utf-8")
    try:
        opener.open(urllib.request.Request(f"{BASE_URL}/login", data=data), timeout=10).read()
    except urllib.error.HTTPError as e:
        if e.code not in (302, 303, 307):
            raise
    req = urllib.request.Request(
        f"{BASE_URL}/auth/token",
        method="POST",
        headers={"permission": "PERM_VIEW,PERM_UPLOAD,PERM_DOWNLOAD,PERM_EDIT,PERM_DELETE"},
    )
    resp = json.loads(opener.open(req, timeout=10).read().decode("utf-8"))
    return resp["key"]


def bench_concurrency(url: str, concurrency: int, total_requests: int):
    def hit(_):
        t0 = time.perf_counter()
        try:
            with urllib.request.urlopen(url, timeout=10) as r:
                r.read()
                ok = r.status == 200
        except Exception:
            ok = False
        return ok, (time.perf_counter() - t0) * 1000.0

    t_start = time.perf_counter()
    with concurrent.futures.ThreadPoolExecutor(max_workers=concurrency) as ex:
        results = list(ex.map(hit, range(total_requests)))
    wall = time.perf_counter() - t_start
    oks = sum(1 for ok, _ in results if ok)
    fails = total_requests - oks
    lats = [ms for _, ms in results]
    print(
        f"Clients={concurrency:2d} | Reqs={total_requests:3d} | OK={oks:3d} Fail={fails:2d} "
        f"| RPS={total_requests / wall:6.1f} | p50={percentile(lats, 50):5.1f}ms "
        f"p95={percentile(lats, 95):5.1f}ms p99={percentile(lats, 99):5.1f}ms"
    )


def test_concurrent_one_time_download(api_key: str):
    boundary = "----FSVSLoadBoundary"
    body = (
        f"--{boundary}\r\n"
        f'Content-Disposition: form-data; name="allowedDownloads"\r\n\r\n1\r\n'
        f"--{boundary}\r\n"
        f'Content-Disposition: form-data; name="expiryDuration"\r\n\r\n5m\r\n'
        f"--{boundary}\r\n"
        f'Content-Disposition: form-data; name="file"; filename="onetime.txt";\r\n'
        f"Content-Type: text/plain\r\n\r\nFSVS-OneTime-Race-Test\r\n"
        f"--{boundary}--\r\n"
    ).encode("utf-8")
    req = urllib.request.Request(
        f"{BASE_URL}/api/files/add",
        data=body,
        method="POST",
        headers={
            "apikey": api_key,
            "Content-Type": f"multipart/form-data; boundary={boundary}",
        },
    )
    uploaded = json.loads(urllib.request.urlopen(req, timeout=10).read().decode("utf-8"))
    fid = uploaded["FileInfo"]["Id"]

    def attempt(_):
        dreq = urllib.request.Request(
            f"{BASE_URL}/api/files/download/{fid}",
            headers={"apikey": api_key, "increaseCounter": "true"},
        )
        try:
            with urllib.request.urlopen(dreq, timeout=10) as r:
                r.read()
                return r.status
        except urllib.error.HTTPError as e:
            return e.code

    with concurrent.futures.ThreadPoolExecutor(max_workers=10) as ex:
        codes = list(ex.map(attempt, range(10)))
    ok_count = codes.count(200)
    print(f"Concurrent 1-time download (10 workers): HTTP200={ok_count}, Other={10 - ok_count}, Codes={sorted(codes)}")
    assert ok_count == 1, f"Expected exactly 1 successful download, got {ok_count}!"


def main() -> int:
    if not PASSWORD:
        print("ERROR: FSVS_PASS env var required", file=sys.stderr)
        return 2
    print("=== Bounded HTTP Load Test (/login) ===")
    for c in (1, 5, 10, 25):
        bench_concurrency(f"{BASE_URL}/login", c, max(c * 4, 20))
    print("=== Concurrent One-Time Download Limit Test ===")
    token = login_get_token()
    test_concurrent_one_time_download(token)
    print("Load & concurrency checks PASSED.")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
