"""
Cross-browser & multi-file-type E2EE integration test for FSVS.

Usage:
    FSVS_URL=http://127.0.0.1:53842 FSVS_USER=fsvsadmin FSVS_PASS=<pw> \
        python tests/e2e/test_fsvs_cross_browser.py --browser chromium
    # Supports: chromium, firefox, webkit

Never logs credentials, session cookies, keys, or E2EE URL fragments.
"""
import argparse
import hashlib
import os
import sys
import tempfile
import time
from pathlib import Path
from playwright.sync_api import sync_playwright

BASE_URL = os.environ.get("FSVS_URL", "http://127.0.0.1:53842").rstrip("/")
USERNAME = os.environ.get("FSVS_USER", "fsvsadmin")
PASSWORD = os.environ.get("FSVS_PASS", "")


def sha256_bytes(data: bytes) -> str:
    return hashlib.sha256(data).hexdigest()


def run(browser_name: str, check_multitype: bool) -> int:
    if not PASSWORD:
        print("ERROR: FSVS_PASS env var required", file=sys.stderr)
        return 2

    cases = [
        ("fsvs_verify.txt", b"FSVS-CrossBrowser-E2EE-Payload-2026!\n"),
    ]
    if check_multitype:
        cases.extend([
            ("sample binary.bin", os.urandom(64 * 1024)),
            ("empty_file.txt", b""),
            ("doc with spaces.pdf", b"%PDF-1.4\n%synthetic-fsvs-test\n%%EOF\n"),
            ("unicode_файл_测试.txt", "FSVS Unicode test ✓ 2026".encode("utf-8")),
        ])

    fragment_leaked = False
    plaintext_leaked = False
    console_errors: list[str] = []
    passed = 0

    with tempfile.TemporaryDirectory() as tmp:
        with sync_playwright() as p:
            launcher = getattr(p, browser_name)
            browser = launcher.launch(headless=True)
            ctx = browser.new_context(viewport={"width": 1280, "height": 800})
            page = ctx.new_page()

            def on_request(req):
                nonlocal fragment_leaked, plaintext_leaked
                if "#" in req.url:
                    fragment_leaked = True
                if "/uploadChunk" in req.url and req.post_data_buffer:
                    for _, body in cases:
                        if len(body) >= 16 and body in req.post_data_buffer:
                            plaintext_leaked = True

            def on_console(msg):
                if msg.type == "error":
                    console_errors.append(msg.text)

            page.on("request", on_request)
            page.on("console", on_console)

            # Login
            page.goto(f"{BASE_URL}/login", wait_until="load")
            page.fill("#username", USERNAME)
            page.fill("#password", PASSWORD)
            page.click("#submitbutton")
            page.wait_for_load_state("load")
            page.wait_for_timeout(1200)

            # E2E setup (fresh DB)
            if "/e2eSetup" in page.url:
                page.wait_for_function(
                    "() => { const b = document.getElementById('genbutton'); return b && !b.disabled; }",
                    timeout=30000,
                )
                page.click("#genbutton")
                page.wait_for_load_state("load")
                page.wait_for_timeout(1200)

            if "/admin" not in page.url:
                page.goto(f"{BASE_URL}/admin", wait_until="load")

            page.wait_for_function(
                "() => { const el = document.getElementById('uploadBoxTitle'); return !el || !el.textContent.includes('Please wait'); }",
                timeout=30000,
            )

            for fname, body in cases:
                orig_hash = sha256_bytes(body)
                fpath = Path(tmp) / fname
                fpath.write_bytes(body)

                prev_links = page.locator("a[id^='url-href-']").count()
                page.locator("input.dz-hidden-input, input[type='file']").first.set_input_files(str(fpath))

                share_url = ""
                deadline = time.time() + 30
                while time.time() < deadline:
                    links = page.locator("a[id^='url-href-']")
                    if links.count() > prev_links:
                        # Grab newest link matching fname or first
                        for i in range(links.count()):
                            href = links.nth(i).get_attribute("href") or ""
                            if href and "#" in href:
                                share_url = href
                                row_id = links.nth(i).get_attribute("id") or ""
                                # Prefer exact filename match if row contains it
                                tr_id = row_id.replace("url-href-", "row-")
                                tr_el = page.locator(f"#{tr_id}")
                                if tr_el.count() > 0 and fname in (tr_el.text_content() or ""):
                                    break
                        if share_url:
                            break
                    page.wait_for_timeout(300)

                if not share_url or "#" not in share_url:
                    print(f"[{browser_name}] FAIL: No E2E share link for {fname}")
                    browser.close()
                    return 1

                # Separate incognito context download & decrypt
                rec_ctx = browser.new_context(accept_downloads=True)
                rec_page = rec_ctx.new_page()
                rec_page.on("request", on_request)
                rec_page.goto(share_url, wait_until="load")
                rec_page.wait_for_timeout(1500)
                dl_btn = rec_page.locator("#downloadButton, button:has-text('Download'), a:has-text('Download')").first
                with rec_page.expect_download(timeout=30000) as dl_info:
                    dl_btn.click()
                dl = dl_info.value
                dl_path = Path(tmp) / f"dl_{passed}_{dl.suggested_filename}"
                dl.save_as(str(dl_path))
                dl_hash = sha256_bytes(dl_path.read_bytes())
                rec_ctx.close()

                match = dl_hash == orig_hash
                print(f"[{browser_name}] {fname} ({len(body)} B): SHA256Match={match}")
                if not match:
                    print(f"  orig={orig_hash} dl={dl_hash}")
                    browser.close()
                    return 1
                passed += 1

            ctx.close()
            browser.close()

    print(f"[{browser_name}] PASSED={passed}/{len(cases)} | FragmentLeaked={fragment_leaked} | PlaintextLeaked={plaintext_leaked} | ConsoleErrors={len(console_errors)}")
    assert not fragment_leaked, "URL fragment leaked in HTTP request!"
    assert not plaintext_leaked, "Plaintext detected in /uploadChunk!"
    return 0


if __name__ == "__main__":
    parser = argparse.ArgumentParser()
    parser.add_argument("--browser", choices=["chromium", "firefox", "webkit"], default="chromium")
    parser.add_argument("--multitype", action="store_true")
    args = parser.parse_args()
    raise SystemExit(run(args.browser, args.multitype))
