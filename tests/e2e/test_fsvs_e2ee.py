"""
Reproducible isolated Playwright E2EE integration test & screenshot capture for FSVS.

Usage (from repository root):
    set FSVS_URL=http://127.0.0.1:53842
    set FSVS_USER=fsvsadmin
    set FSVS_PASS=<password>
    ..\\.venv-e2e\\Scripts\\python.exe tests\\e2e\\test_fsvs_e2ee.py

Never logs credentials, session cookies, API keys, or E2EE URL fragments.
"""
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
SCREENSHOT_DIR = Path(__file__).resolve().parents[2] / "docs" / "screenshots"
SCREENSHOT_DIR.mkdir(parents=True, exist_ok=True)


def sha256_bytes(data: bytes) -> str:
    return hashlib.sha256(data).hexdigest()


def run() -> int:
    if not PASSWORD:
        print("ERROR: Set FSVS_PASS environment variable before running.", file=sys.stderr)
        return 2

    wasm_statuses: dict[str, int] = {}
    fragment_leaked = False
    plaintext_in_upload = False
    console_errors: list[str] = []

    payload = b"FSVS-Phase3.5-E2EE-Browser-Verification-Payload-2026!\n"
    orig_hash = sha256_bytes(payload)

    with tempfile.TemporaryDirectory() as tmp:
        src_file = Path(tmp) / "fsvs_e2e_verify.txt"
        src_file.write_bytes(payload)

        with sync_playwright() as p:
            browser = p.chromium.launch(headless=True)
            ctx = browser.new_context(viewport={"width": 1280, "height": 800})
            page = ctx.new_page()

            def on_response(resp):
                if resp.url.endswith("/main.wasm"):
                    wasm_statuses["main.wasm"] = resp.status
                elif resp.url.endswith("/e2e.wasm"):
                    wasm_statuses["e2e.wasm"] = resp.status

            def on_request(req):
                nonlocal fragment_leaked, plaintext_in_upload
                if "#" in req.url:
                    fragment_leaked = True
                if "/uploadChunk" in req.url and req.post_data_buffer:
                    if payload in req.post_data_buffer:
                        plaintext_in_upload = True

            def on_console(msg):
                if msg.type == "error":
                    console_errors.append(msg.text)

            page.on("response", on_response)
            page.on("request", on_request)
            page.on("console", on_console)

            # 1. Login page screenshots (Dark + Light + Mobile)
            page.goto(f"{BASE_URL}/login", wait_until="networkidle")
            page.screenshot(path=str(SCREENSHOT_DIR / "01-login-dark.png"))
            page.click("button.fsvs-theme-toggle")
            page.wait_for_timeout(200)
            page.screenshot(path=str(SCREENSHOT_DIR / "02-login-light.png"))
            page.click("button.fsvs-theme-toggle")
            page.set_viewport_size({"width": 390, "height": 844})
            page.screenshot(path=str(SCREENSHOT_DIR / "06-mobile-login.png"))
            page.set_viewport_size({"width": 1280, "height": 800})

            # 2. Authenticate
            page.fill("#username", USERNAME)
            page.fill("#password", PASSWORD)
            page.click("#submitbutton")
            page.wait_for_load_state("load")
            page.wait_for_timeout(1500)

            # 3. Complete E2E setup if redirected to /e2eSetup
            if "/e2eSetup" in page.url:
                print(f"On E2E setup page: {page.url.split('#')[0]}")
                gen_btn = page.locator("#genbutton")
                if gen_btn.count() > 0:
                    gen_btn.wait_for(state="attached", timeout=15000)
                    # Wait until WASM finishes generating and enabling Continue button
                    page.wait_for_function("() => { const b = document.getElementById('genbutton'); return b && !b.disabled; }", timeout=25000)
                    # Redact generated E2E key before taking screenshot
                    page.evaluate("() => { const el = document.getElementById('decryptionpw'); if (el) el.textContent = '[REDACTED-32-BYTE-E2E-KEY]'; }")
                    page.screenshot(path=str(SCREENSHOT_DIR / "03-e2e-setup.png"))
                    gen_btn.click()
                    page.wait_for_load_state("load")
                    page.wait_for_timeout(1500)

            # 4. Ensure we're on /admin and E2E WASM is ready
            if "/admin" not in page.url:
                page.goto(f"{BASE_URL}/admin", wait_until="load")
            page.wait_for_function(
                "() => { const el = document.getElementById('uploadBoxTitle'); return !el || !el.textContent.includes('Please wait'); }",
                timeout=25000,
            )

            # 5. E2E Upload BEFORE dashboard screenshots so file activity & countdown show live data!
            share_url = ""
            file_input = page.locator("input.dz-hidden-input, input[type='file']").first
            if file_input.count() > 0:
                file_input.set_input_files(str(src_file))
                deadline = time.time() + 25
                while time.time() < deadline:
                    links = page.locator("a[id^='url-href-']")
                    if links.count() > 0:
                        share_url = links.first.get_attribute("href") or ""
                        if share_url:
                            break
                    page.wait_for_timeout(500)
                print(f"Upload completed, share link generated: {bool(share_url)} (has fragment: {'#' in share_url})")

            page.wait_for_timeout(1200)
            page.screenshot(path=str(SCREENSHOT_DIR / "04-dashboard-dark.png"), full_page=True)
            page.click("button.fsvs-theme-toggle")
            page.wait_for_timeout(250)
            page.screenshot(path=str(SCREENSHOT_DIR / "05-dashboard-light.png"), full_page=True)
            page.click("button.fsvs-theme-toggle")
            page.set_viewport_size({"width": 390, "height": 844})
            page.screenshot(path=str(SCREENSHOT_DIR / "07-mobile-dashboard.png"), full_page=True)
            page.set_viewport_size({"width": 1280, "height": 800})

            # 5b. QR Code Modal screenshot (if file uploaded)
            if share_url:
                share_btn = page.locator("button[title='Share'], button:has(i.bi-share)").first
                if share_btn.count() > 0:
                    share_btn.click()
                    page.wait_for_timeout(200)
                    qr_item = page.locator("a[id^='qrcode-']").first
                    if qr_item.count() > 0:
                        qr_item.click()
                        page.wait_for_timeout(400)
                        page.screenshot(path=str(SCREENSHOT_DIR / "10-qr-modal.png"))
                        page.evaluate("() => { const el = document.getElementById('qroverlay'); if (el) el.style.display = 'none'; }")

            # 6. Expired / invalid link screenshot
            page.goto(f"{BASE_URL}/d?id=expired_check_000", wait_until="networkidle")
            page.screenshot(path=str(SCREENSHOT_DIR / "08-expired-link.png"))

            # 7. Separate browser context download & client-side WASM decryption
            if share_url:
                rec_ctx = browser.new_context(accept_downloads=True, viewport={"width": 1280, "height": 800})
                rec_page = rec_ctx.new_page()
                rec_page.on("request", on_request)
                rec_page.on("response", on_response)
                rec_page.on("console", on_console)
                rec_page.goto(share_url, wait_until="load")
                rec_page.wait_for_timeout(2000)
                rec_page.screenshot(path=str(SCREENSHOT_DIR / "09-recipient-download.png"))
                dl_btn = rec_page.locator("#downloadButton, button:has-text('Download'), a:has-text('Download')").first
                if dl_btn.count() > 0:
                    with rec_page.expect_download(timeout=25000) as dl_info:
                        dl_btn.click()
                    dl = dl_info.value
                    dl_path = Path(tmp) / dl.suggested_filename
                    dl.save_as(str(dl_path))
                    dl_hash = sha256_bytes(dl_path.read_bytes())
                    print(f"Downloaded SHA-256: {dl_hash}")
                    print(f"SHA-256 EXACT MATCH: {dl_hash == orig_hash}")
                    assert dl_hash == orig_hash, "Downloaded file hash mismatch!"
                rec_ctx.close()

            print(f"WASM statuses: {wasm_statuses}")
            print(f"URL fragment leaked in HTTP request: {fragment_leaked}")
            print(f"Plaintext seen in /uploadChunk: {plaintext_in_upload}")
            print(f"Original payload SHA-256: {orig_hash}")
            print(f"Console errors: {len(console_errors)}")
            for err in console_errors[:5]:
                print(f"  console.error: {err}")

            ctx.close()
            browser.close()

    assert not fragment_leaked, "Security failure: URL fragment leaked in HTTP request!"
    assert not plaintext_in_upload, "Security failure: Plaintext observed in /uploadChunk!"
    print("Browser verification script finished.")
    return 0


if __name__ == "__main__":
    raise SystemExit(run())
