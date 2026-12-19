"""Automated security, API, AaaS approval queue, spend cap, and SQLite WAL tests for Growth AaaS."""
from __future__ import annotations

import os
from pathlib import Path
import sys
import tempfile
import unittest
from unittest.mock import MagicMock, patch

ROOT = Path(__file__).resolve().parent.parent
if str(ROOT) not in sys.path:
    sys.path.insert(0, str(ROOT))

from fastapi.testclient import TestClient
from core import config, mcp_server, server
from core.db import backup_sqlite_db, get_conn, init_db, sqlite_to_pg_sql


class GrowthAaaSTests(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory()
        self.tmp_path = Path(self.tmp.name)
        self.test_cfg = config.BusinessConfig(
            slug="spg",
            name="SPG Test",
            legal_name="SPG Test SAS",
            business_model="deeptech_consultancy_software",
            website="https://predictim-globe.com",
            website_repo="",
            email="test@predictim-globe.com",
            location="France",
            positioning="Test",
            target_audience=["CTOs"],
            tone_of_voice="Executive",
            conversion_model="ABM",
            active_modules=["seo_geo", "crm"],
            db_path=self.tmp_path / "growth.db",
            handoff_path=self.tmp_path / "HANDOFF.md",
            forbidden_public_terms=["secret-oem-factory"],
            excluded_countries=["israel"],
        )
        init_db(self.test_cfg)

        self.env_patch = patch.dict(
            os.environ,
            {
                "DATABASE_URL": "",
                "GROWTH_ADMIN_TOKEN": "admin-secret-123",
                "GROWTH_COLLABORATOR_TOKEN": "collab-secret-456",
                "GROWTH_SESSION_SECRET": "signing-secret-789",
                "GROWTH_DAILY_SPEND_CAP_USD": "0.05",
                "GROWTH_PER_RUN_SPEND_CAP_USD": "0.05",
                "OPENAI_API_KEY": "sk-test-dummy",
            },
            clear=False,
        )
        self.env_patch.start()

        self.load_patch = patch.object(server, "load_business", side_effect=self._fake_load_business)
        self.list_patch = patch.object(server, "list_businesses", return_value=["spg"])
        self.mcp_load_patch = patch.object(mcp_server, "load_business", side_effect=self._fake_load_business)
        self.mcp_list_patch = patch.object(mcp_server, "list_businesses", return_value=["spg"])
        self.load_patch.start()
        self.list_patch.start()
        self.mcp_load_patch.start()
        self.mcp_list_patch.start()
        self.client = TestClient(server.app)

    def tearDown(self):
        self.mcp_load_patch.stop()
        self.mcp_list_patch.stop()
        self.load_patch.stop()
        self.list_patch.stop()
        self.env_patch.stop()
        self.tmp.cleanup()

    def _fake_load_business(self, slug: str):
        # Preserve real slug validation from config.load_business
        if not config.SLUG_RE.match(slug) or slug.startswith("_"):
            raise ValueError(f"Invalid business slug: '{slug}'")
        if slug != "spg":
            raise FileNotFoundError(f"Business '{slug}' not found")
        return self.test_cfg

    def test_health_and_wal_mode(self):
        r = self.client.get("/health")
        self.assertEqual(r.status_code, 200)
        self.assertIn("X-Request-ID", r.headers)
        body = r.json()
        self.assertEqual(body["status"], "ok")
        self.assertEqual(body["databases"]["spg"]["journal_mode"].lower(), "wal")

    def test_auth_fail_closed_signed_cookie_and_open_redirect(self):
        # Fail closed when tokens are unset
        with patch.dict(os.environ, {"GROWTH_ADMIN_TOKEN": "", "GROWTH_COLLABORATOR_TOKEN": "", "GROWTH_ALLOW_UNAUTHENTICATED": "false"}):
            r = self.client.get("/api/businesses")
            self.assertEqual(r.status_code, 503)

        # Login sets HMAC-signed cookie (never raw password) and blocks open redirect
        login_r = self.client.post(
            "/login",
            data={"password": "admin-secret-123", "next_url": "//evil.example.com/phish"},
            follow_redirects=False,
        )
        self.assertEqual(login_r.status_code, 303)
        self.assertEqual(login_r.headers["location"], "/")
        cookie_val = login_r.cookies.get("growth_session", "")
        self.assertNotIn("admin-secret-123", cookie_val)
        self.assertEqual(cookie_val.count(":"), 3)

        # Valid signed cookie authenticates
        ok = self.client.get("/api/businesses", cookies={"growth_session": cookie_val})
        self.assertEqual(ok.status_code, 200)
        self.assertEqual(ok.json()["role"], "admin")

        # Tampered cookie is rejected
        bad = self.client.get("/api/businesses", cookies={"growth_session": cookie_val + "tamper"})
        self.assertEqual(bad.status_code, 401)

    def test_slug_validation_and_role_isolation(self):
        h_collab = {"X-Growth-Token": "collab-secret-456"}
        h_admin = {"X-Growth-Token": "admin-secret-123"}

        # Path traversal / invalid slug rejected
        self.assertEqual(self.client.get("/api/_template/summary", headers=h_admin).status_code, 400)
        self.assertEqual(self.client.get("/api/bad..slug/summary", headers=h_admin).status_code, 400)

        # Collaborator denied admin tables, admin keys, and sync-gsc
        self.assertEqual(self.client.get("/api/spg/suppliers_internal", headers=h_collab).status_code, 403)
        self.assertEqual(self.client.get("/api/spg/freight_rates", headers=h_collab).status_code, 403)
        self.assertEqual(self.client.post("/api/admin/keys", json={"keys": {"SMTP_PASS": "x"}}, headers=h_collab).status_code, 403)
        self.assertEqual(self.client.post("/api/spg/actions/sync-gsc", headers=h_collab).status_code, 403)

        # Admin newline injection in .env rejected
        inj = self.client.post("/api/admin/keys", json={"keys": {"SMTP_PASS": "abc\nGROWTH_ADMIN_TOKEN=hacked"}}, headers=h_admin)
        self.assertEqual(inj.status_code, 400)

        # Docker single-file bind mount EBUSY fallback saves WhatsApp key cleanly
        import errno as _errno
        temp_env = self.tmp_path / "docker.env"
        temp_env.write_text("GROWTH_ADMIN_TOKEN=admin-secret-123\n", encoding="utf-8")
        with patch.object(server, "_env_path", return_value=temp_env), patch.object(
            server.os, "replace", side_effect=OSError(_errno.EBUSY, "Device or resource busy")
        ):
            ok_wa = self.client.post(
                "/api/admin/keys",
                json={"keys": {"WHATSAPP_PHONE_NUMBER_ID": "1234567890"}},
                headers=h_admin,
            )
            self.assertEqual(ok_wa.status_code, 200)
            self.assertIn("WHATSAPP_PHONE_NUMBER_ID", ok_wa.json()["saved"])
            self.assertIn("WHATSAPP_PHONE_NUMBER_ID=1234567890", temp_env.read_text(encoding="utf-8"))

    def test_chat_guardrail_block_and_spend_cap(self):
        h_collab = {"X-Growth-Token": "collab-secret-456"}
        fake_resp = MagicMock(status_code=200)
        fake_resp.json.return_value = {
            "choices": [{"message": {"content": "Sourced from Secret-OEM-Factory"}}],
            "usage": {"total_tokens": 500},
        }
        with patch.object(server.requests, "post", return_value=fake_resp):
            r = self.client.post("/api/spg/chat", json={"message": "Who is our supplier?"}, headers=h_collab)
        self.assertEqual(r.status_code, 200)
        data = r.json()
        self.assertTrue(data["guardrail_blocked"])
        self.assertNotIn("Secret-OEM-Factory", data["reply"])

        # Spend usage recorded
        usage = self.client.get("/api/spg/agent/usage", headers=h_collab).json()
        self.assertEqual(usage["calls"], 1)
        self.assertEqual(usage["tokens"], 500)

    def test_aaas_approval_queue_end_to_end(self):
        h_collab = {"X-Growth-Token": "collab-secret-456"}
        h_admin = {"X-Growth-Token": "admin-secret-123"}

        # Guardrail blocks forbidden term at proposal time
        blocked = self.client.post(
            "/api/spg/agent/proposals",
            json={
                "tool_name": "queue_social_post",
                "summary": "Leaky post",
                "payload": {"title": "Post", "copy": "Visit Secret-OEM-Factory"},
                "idempotency_key": "prop-leak",
            },
            headers=h_collab,
        )
        self.assertEqual(blocked.status_code, 400)

        # Valid proposal enters 'proposed' state
        prop_r = self.client.post(
            "/api/spg/agent/proposals",
            json={
                "tool_name": "queue_social_post",
                "summary": "Queue LinkedIn Maritime AI post",
                "payload": {"platform": "LinkedIn", "title": "Maritime AI Twin", "copy": "Case study live."},
                "idempotency_key": "prop-001",
            },
            headers=h_collab,
        )
        self.assertEqual(prop_r.status_code, 200)
        prop = prop_r.json()
        self.assertEqual(prop["status"], "proposed")

        # Collaborator cannot approve
        self.assertEqual(
            self.client.post(
                f"/api/spg/agent/proposals/{prop['id']}/approve",
                json={"expected_payload_hash": prop["payload_hash"]},
                headers=h_collab,
            ).status_code,
            403,
        )

        # Wrong payload hash rejected
        self.assertEqual(
            self.client.post(
                f"/api/spg/agent/proposals/{prop['id']}/approve",
                json={"expected_payload_hash": "0" * 64},
                headers=h_admin,
            ).status_code,
            400,
        )

        # Admin approves -> executes once and writes to social_posts
        ok = self.client.post(
            f"/api/spg/agent/proposals/{prop['id']}/approve",
            json={"expected_payload_hash": prop["payload_hash"]},
            headers=h_admin,
        )
        self.assertEqual(ok.status_code, 200)
        self.assertEqual(ok.json()["status"], "executed")

        # Re-approving is idempotent (no duplicate social_posts row)
        ok2 = self.client.post(
            f"/api/spg/agent/proposals/{prop['id']}/approve",
            json={"expected_payload_hash": prop["payload_hash"]},
            headers=h_admin,
        )
        self.assertEqual(ok2.status_code, 200)
        with get_conn(self.test_cfg) as con:
            cnt = con.execute("SELECT COUNT(*) FROM social_posts").fetchone()[0]
        self.assertEqual(cnt, 1)

    def test_tenant_scoped_account_and_sqlite_backup_and_pg_translation(self):
        # Tenant-locked collaborator token: only sees 'spg', gets 403 on 'golden_leopard'
        with patch.dict(os.environ, {"GROWTH_COLLABORATOR_TOKEN": "collab-secret-456,client-spg-pass:spg"}):
            h_tenant = {"X-Growth-Token": "client-spg-pass"}
            biz = self.client.get("/api/businesses", headers=h_tenant)
            self.assertEqual(biz.status_code, 200)
            self.assertEqual(biz.json()["scope"], "spg")
            self.assertEqual([b["slug"] for b in biz.json()["businesses"]], ["spg"])

            self.assertEqual(self.client.get("/api/spg/summary", headers=h_tenant).status_code, 200)
            self.assertEqual(self.client.get("/api/golden_leopard/summary", headers=h_tenant).status_code, 403)

        # Online SQLite WAL backup passes integrity_check
        bak = backup_sqlite_db(self.test_cfg.db_path, self.tmp_path / "backup.db")
        self.assertTrue(bak.exists())

        # SQLite -> PostgreSQL SQL translation
        pg_sql = sqlite_to_pg_sql("CREATE TABLE x (id INTEGER PRIMARY KEY AUTOINCREMENT, name TEXT); SELECT * FROM x WHERE name = ?")
        self.assertIn("SERIAL PRIMARY KEY", pg_sql)
        self.assertIn("WHERE name = %s", pg_sql)

    def test_admin_create_organization_and_tenant_account(self):
        h_collab = {"X-Growth-Token": "collab-secret-456"}
        h_admin = {"X-Growth-Token": "admin-secret-123"}

        # Collaborator cannot create organizations
        self.assertEqual(
            self.client.post("/api/admin/organizations", json={"slug": "acme", "name": "Acme"}, headers=h_collab).status_code,
            403,
        )

        # Admin creates org + initial tenant-locked password inside isolated temp dir
        temp_biz_dir = self.tmp_path / "businesses"
        temp_biz_dir.mkdir()
        temp_env = self.tmp_path / ".env"
        with patch.object(config, "BUSINESSES_DIR", temp_biz_dir), patch.object(server, "_env_path", return_value=temp_env):
            # Invalid slug rejected
            self.assertEqual(
                self.client.post("/api/admin/organizations", json={"slug": "../evil", "name": "Evil"}, headers=h_admin).status_code,
                400,
            )
            # Valid creation succeeds
            res = self.client.post(
                "/api/admin/organizations",
                json={
                    "slug": "acme_demo",
                    "name": "Acme Demo",
                    "business_model": "saas_product",
                    "website": "https://acme.example.com",
                    "initial_account_password": "acme-pass-777",
                    "initial_account_role": "admin",
                },
                headers=h_admin,
            )
            self.assertEqual(res.status_code, 200, res.text)
            body = res.json()
            self.assertEqual(body["slug"], "acme_demo")
            self.assertTrue(body["account_created"])
            self.assertEqual(body["account_role"], "admin")
            self.assertTrue((temp_biz_dir / "acme_demo" / "business.yaml").exists())
            self.assertTrue((temp_biz_dir / "acme_demo" / "data" / "growth.db").exists())

            # Duplicate slug returns 409
            dup = self.client.post("/api/admin/organizations", json={"slug": "acme_demo", "name": "Dup"}, headers=h_admin)
            self.assertEqual(dup.status_code, 409)

            # New Org Admin is blocked from spg, global keys, and creating new orgs (403)
            h_org_admin = {"X-Growth-Token": "acme-pass-777"}
            self.assertEqual(self.client.get("/api/spg/summary", headers=h_org_admin).status_code, 403)
            self.assertEqual(self.client.post("/api/admin/keys", json={"keys": {"SMTP_PASS": "x"}}, headers=h_org_admin).status_code, 403)
            self.assertEqual(self.client.post("/api/admin/organizations", json={"slug": "other", "name": "Other"}, headers=h_org_admin).status_code, 403)

    def test_mcp_endpoint_auth_tools_and_rbac(self):
        # Unauthenticated MCP call rejected
        self.assertEqual(self.client.post("/mcp", json={"jsonrpc": "2.0", "id": 1, "method": "initialize"}).status_code, 401)

        h_admin = {"Authorization": "Bearer admin-secret-123"}
        h_collab = {"Authorization": "Bearer collab-secret-456"}

        # initialize + tools/list
        init_r = self.client.post("/mcp", json={"jsonrpc": "2.0", "id": 1, "method": "initialize"}, headers=h_admin)
        self.assertEqual(init_r.status_code, 200)
        self.assertEqual(init_r.json()["result"]["serverInfo"]["name"], "spg-growth-aaas")

        tools_r = self.client.post("/mcp", json={"jsonrpc": "2.0", "id": 2, "method": "tools/list"}, headers=h_admin)
        self.assertEqual(tools_r.status_code, 200)
        names = {t["name"] for t in tools_r.json()["result"]["tools"]}
        self.assertIn("propose_external_action", names)
        self.assertIn("approve_agent_proposal", names)

        # Collaborator denied Admin-only suppliers_internal table via MCP
        denied_r = self.client.post(
            "/mcp",
            json={
                "jsonrpc": "2.0",
                "id": 3,
                "method": "tools/call",
                "params": {"name": "query_table", "arguments": {"slug": "spg", "table": "suppliers_internal"}},
            },
            headers=h_collab,
        )
        self.assertEqual(denied_r.status_code, 200)
        self.assertTrue(denied_r.json()["result"]["isError"])

        # Collaborator proposes action via MCP -> Admin approves via MCP
        prop_r = self.client.post(
            "/mcp",
            json={
                "jsonrpc": "2.0",
                "id": 4,
                "method": "tools/call",
                "params": {
                    "name": "propose_external_action",
                    "arguments": {
                        "slug": "spg",
                        "tool_name": "queue_social_post",
                        "summary": "MCP LinkedIn post",
                        "idempotency_key": "mcp-prop-1",
                        "payload": {"platform": "LinkedIn", "title": "MCP Launch", "copy": "Live via MCP"},
                    },
                },
            },
            headers=h_collab,
        )
        self.assertFalse(prop_r.json()["result"]["isError"])
        import json as _json
        prop = _json.loads(prop_r.json()["result"]["content"][0]["text"])
        self.assertEqual(prop["status"], "proposed")

        app_r = self.client.post(
            "/mcp",
            json={
                "jsonrpc": "2.0",
                "id": 5,
                "method": "tools/call",
                "params": {
                    "name": "approve_agent_proposal",
                    "arguments": {
                        "slug": "spg",
                        "proposal_id": prop["id"],
                        "expected_payload_hash": prop["payload_hash"],
                    },
                },
            },
            headers=h_admin,
        )
        self.assertFalse(app_r.json()["result"]["isError"])
        done = _json.loads(app_r.json()["result"]["content"][0]["text"])
        self.assertEqual(done["status"], "executed")

    def test_external_activity_reporting_mcp_and_webhook(self):
        import json as _json

        h_collab = {"Authorization": "Bearer collab-secret-456"}

        # 1. Default path: Muse reports completed social post via MCP -> auto-routes into social_posts
        mcp_payload = {
            "jsonrpc": "2.0",
            "id": 10,
            "method": "tools/call",
            "params": {
                "name": "report_external_activity",
                "arguments": {
                    "slug": "spg",
                    "source": "muse",
                    "event_type": "social_post_published",
                    "title": "Muse LinkedIn Launch",
                    "summary": "Muse published the Q4 industrial AI announcement on LinkedIn.",
                    "idempotency_key": "muse-li-001",
                    "payload": {"platform": "LinkedIn", "copy": "Industrial AI launch post", "language": "EN"},
                },
            },
        }
        r1 = self.client.post("/mcp", json=mcp_payload, headers=h_collab)
        self.assertEqual(r1.status_code, 200)
        self.assertFalse(r1.json()["result"]["isError"], r1.text)
        ev1 = _json.loads(r1.json()["result"]["content"][0]["text"])
        self.assertFalse(ev1["replayed"])
        self.assertEqual(ev1["source"], "muse")
        self.assertEqual(ev1["linked_table"], "social_posts")
        self.assertIsNotNone(ev1["linked_row_id"])

        # Exact replay returns replayed=True without creating duplicate rows
        r1_dup = self.client.post("/mcp", json=mcp_payload, headers=h_collab)
        self.assertFalse(r1_dup.json()["result"]["isError"])
        ev1_dup = _json.loads(r1_dup.json()["result"]["content"][0]["text"])
        self.assertTrue(ev1_dup["replayed"])
        self.assertEqual(ev1_dup["id"], ev1["id"])

        # Same idempotency_key with changed payload is rejected
        bad_payload = dict(mcp_payload)
        bad_payload["params"] = {
            "name": "report_external_activity",
            "arguments": {
                **mcp_payload["params"]["arguments"],
                "summary": "Changed summary",
            },
        }
        r1_conflict = self.client.post("/mcp", json=bad_payload, headers=h_collab)
        self.assertTrue(r1_conflict.json()["result"]["isError"])

        # 2. HTTP Webhook path: POST /api/spg/events auto-routes into content_pipeline
        w1 = self.client.post(
            "/api/spg/events",
            json={
                "source": "muse",
                "event_type": "content_published",
                "title": "Predictive Maintenance Whitepaper",
                "summary": "Muse generated and published the whitepaper PDF.",
                "idempotency_key": "muse-doc-001",
                "payload": {"content_type": "Whitepaper", "url": "https://www.predictim-globe.com/wp-1"},
            },
            headers=h_collab,
        )
        self.assertEqual(w1.status_code, 200, w1.text)
        wb = w1.json()
        self.assertFalse(wb["replayed"])
        self.assertEqual(wb["linked_table"], "content_pipeline")

        # Guardrail blocks forbidden term on inbound webhook
        blocked = self.client.post(
            "/api/spg/events",
            json={
                "source": "muse",
                "event_type": "activity",
                "summary": "Mentioned secret-oem-factory in public report",
                "idempotency_key": "muse-bad-1",
            },
            headers=h_collab,
        )
        self.assertEqual(blocked.status_code, 400)

        # GET /api/spg/events?source=muse lists both events
        listed = self.client.get("/api/spg/events?source=muse", headers=h_collab)
        self.assertEqual(listed.status_code, 200)
        self.assertEqual(listed.json()["count"], 2)


if __name__ == "__main__":
    unittest.main()
