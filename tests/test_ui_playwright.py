"""Playwright E2E & visual layout verification for Growth AaaS Web UI.

Starts a local Uvicorn instance against the app, exercises Login -> Overview (Dark & Light) ->
Approval Inbox -> CRM -> Channels -> AI Drawer -> Mobile Viewport, asserts zero console/page
errors and zero horizontal overflow, and saves visual screenshots when SCREENSHOT_DIR is set.
"""
from __future__ import annotations

import os
from pathlib import Path
import socket
import subprocess
import sys
import time
import unittest
import urllib.request

from playwright.sync_api import sync_playwright

ROOT = Path(__file__).resolve().parent.parent


def _free_port() -> int:
    with socket.socket(socket.AF_INET, socket.SOCK_STREAM) as s:
        s.bind(("127.0.0.1", 0))
        return s.getsockname()[1]


class GrowthUIPlaywrightTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.port = _free_port()
        cls.base_url = f"http://127.0.0.1:{cls.port}"
        cls.shot_dir = Path(os.environ.get("SCREENSHOT_DIR", "")) if os.environ.get("SCREENSHOT_DIR") else None
        if cls.shot_dir:
            cls.shot_dir.mkdir(parents=True, exist_ok=True)
        env = {
            **os.environ,
            "DATABASE_URL": "",
            "GROWTH_ADMIN_TOKEN": "pw-admin-pass-999",
            "GROWTH_COLLABORATOR_TOKEN": "pw-collab-spg:spg",
            "GROWTH_SESSION_SECRET": "pw-session-secret",
            "PYTHONPATH": str(ROOT),
        }
        cls.proc = subprocess.Popen(
            [sys.executable, "-B", "-m", "uvicorn", "core.server:app", "--host", "127.0.0.1", "--port", str(cls.port)],
            cwd=str(ROOT),
            env=env,
            stdout=subprocess.DEVNULL,
            stderr=subprocess.DEVNULL,
        )
        deadline = time.time() + 15
        while time.time() < deadline:
            try:
                with urllib.request.urlopen(f"{cls.base_url}/health", timeout=1) as r:
                    if r.status == 200:
                        return
            except Exception:
                time.sleep(0.25)
        cls.proc.terminate()
        raise RuntimeError("Local Uvicorn server failed to become healthy within 15s")

    @classmethod
    def tearDownClass(cls):
        if getattr(cls, "proc", None):
            cls.proc.terminate()
            try:
                cls.proc.wait(timeout=5)
            except subprocess.TimeoutExpired:
                cls.proc.kill()

    def _shot(self, page, name: str):
        if self.shot_dir:
            page.screenshot(path=str(self.shot_dir / f"{name}.png"), full_page=False)

    def test_full_admin_and_mobile_journey(self):
        console_errors = []
        page_errors = []

        with sync_playwright() as p:
            browser = p.chromium.launch(headless=True)
            context = browser.new_context(viewport={"width": 1440, "height": 900})
            page = context.new_page()
            page.on("console", lambda m: console_errors.append(m.text) if m.type == "error" else None)
            page.on("pageerror", lambda e: page_errors.append(str(e)))

            # 1. Login page
            page.goto(self.base_url, wait_until="networkidle")
            self.assertIn("Unlock Workspace", page.content())
            self._shot(page, "01_login")

            # 2. Sign in as Admin
            page.fill("#pwd", "pw-admin-pass-999")
            page.click("button[type=submit]")
            page.wait_for_selector(".hero-kpis", timeout=10000)
            page.wait_for_timeout(400)
            self._shot(page, "02_overview_dark")

            # Assert zero horizontal overflow on desktop
            overflow = page.evaluate("document.documentElement.scrollWidth > document.documentElement.clientWidth")
            self.assertFalse(overflow, "Desktop Overview has horizontal overflow")

            # 3. Toggle Light Mode
            page.click("#themeBtn")
            page.wait_for_timeout(200)
            self.assertEqual(page.evaluate("document.documentElement.getAttribute('data-theme')"), "light")
            self._shot(page, "03_overview_light")
            page.click("#themeBtn")

            # 4. Approval Inbox
            page.click('.nav-item[data-tab="approvals"]')
            page.wait_for_selector("text=Human-in-the-Loop Approval Queue", timeout=5000)
            self._shot(page, "04_approvals")

            # 5. CRM / Prospects
            page.click('.nav-item[data-tab="prospects"]')
            page.wait_for_timeout(300)

            # 6. Channels & Keys + Organizations Admin Tab
            page.click('.nav-item[data-tab="connect"]')
            page.wait_for_selector("text=Connection Status", timeout=5000)
            page.click('.nav-item[data-tab="orgs"]')
            page.wait_for_selector("text=Create New Organization", timeout=5000)

            # 7. Open AI Growth Agent Drawer
            page.click("button:has-text('AI Growth Agent')")
            page.wait_for_timeout(250)
            self.assertTrue(page.locator("#aiDrawer.open").is_visible())
            self._shot(page, "05_ai_drawer")
            page.click("#aiDrawer button:has-text('Close')")

            # 8. Mobile viewport check (390x844) -> zero horizontal overflow
            page.set_viewport_size({"width": 390, "height": 844})
            page.click('.nav-item[data-tab="overview"]', force=True)
            page.wait_for_timeout(300)
            mob_overflow = page.evaluate("document.documentElement.scrollWidth > document.documentElement.clientWidth")
            self.assertFalse(mob_overflow, "Mobile 390px Overview has horizontal overflow")
            self._shot(page, "06_mobile_overview")

            browser.close()

        self.assertEqual(page_errors, [], f"Uncaught page errors: {page_errors}")
        self.assertEqual(console_errors, [], f"Console errors: {console_errors}")


if __name__ == "__main__":
    unittest.main()
