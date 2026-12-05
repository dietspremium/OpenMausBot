#!/usr/bin/env python3
"""Unit & integration tests for the DietsPremium Ops MCP Bridge."""

from __future__ import annotations

import json
import os
import subprocess
import sys
import tempfile
import unittest
from pathlib import Path

from PIL import Image

BRIDGE_DIR = Path(__file__).resolve().parent
SERVER_PY = BRIDGE_DIR / "server.py"
if str(BRIDGE_DIR) not in sys.path:
    sys.path.insert(0, str(BRIDGE_DIR))

from campaign_client import PUBLISH_ENABLED, save_campaign_draft  # noqa: E402
from mirofish_client import inspect_image_forensics, load_canonical_cohorts  # noqa: E402


class TestMcpBridgeProtocol(unittest.TestCase):
    def _rpc(self, requests: list[dict]) -> list[dict]:
        payload = "\n".join(json.dumps(r) for r in requests) + "\n"
        proc = subprocess.run(
            [sys.executable, str(SERVER_PY)],
            input=payload,
            capture_output=True,
            text=True,
            timeout=30,
        )
        self.assertEqual(proc.returncode, 0, msg=f"stderr={proc.stderr}")
        lines = [ln for ln in proc.stdout.splitlines() if ln.strip()]
        return [json.loads(ln) for ln in lines]

    def test_initialize_and_tools_list(self) -> None:
        responses = self._rpc([
            {"jsonrpc": "2.0", "id": 1, "method": "initialize", "params": {"protocolVersion": "2024-11-05"}},
            {"jsonrpc": "2.0", "method": "notifications/initialized"},
            {"jsonrpc": "2.0", "id": 2, "method": "tools/list"},
            {"jsonrpc": "2.0", "id": 3, "method": "ping"},
        ])
        self.assertEqual(len(responses), 3)
        self.assertEqual(responses[0]["result"]["serverInfo"]["name"], "dietspremium-ops")
        tool_names = {t["name"] for t in responses[1]["result"]["tools"]}
        expected = {
            "mirofish_list_cohorts",
            "mirofish_audit_text",
            "mirofish_rate_photo",
            "mirofish_read_verdict",
            "openviking_read",
            "openviking_remember",
            "graphify_query",
            "dietspremium_system_snapshot",
            "antigravity_list_state",
            "antigravity_create_task_spec",
            "antigravity_dispatch_task",
            "campaign_catalog_context",
            "campaign_save_draft",
            "campaign_list_drafts",
        }
        self.assertTrue(expected.issubset(tool_names), msg=f"Missing: {expected - tool_names}")

    def test_canonical_13_cohorts_and_read_tools(self) -> None:
        cohorts = load_canonical_cohorts()
        self.assertEqual(len(cohorts), 13)

        responses = self._rpc([
            {"jsonrpc": "2.0", "id": 10, "method": "tools/call", "params": {"name": "mirofish_list_cohorts", "arguments": {}}},
            {"jsonrpc": "2.0", "id": 11, "method": "tools/call", "params": {"name": "openviking_read", "arguments": {"section": "overview"}}},
            {"jsonrpc": "2.0", "id": 12, "method": "tools/call", "params": {"name": "campaign_catalog_context", "arguments": {}}},
            {"jsonrpc": "2.0", "id": 13, "method": "tools/call", "params": {"name": "antigravity_dispatch_task", "arguments": {"prompt": "test dry run", "dry_run": True}}},
        ])
        for resp in responses:
            self.assertFalse(resp["result"]["isError"], msg=str(resp))

        mf = json.loads(responses[0]["result"]["content"][0]["text"])
        self.assertEqual(len(mf["cohorts"]), 13)

        ov = json.loads(responses[1]["result"]["content"][0]["text"])
        self.assertIn("pods", ov)

        camp = json.loads(responses[2]["result"]["content"][0]["text"])
        self.assertFalse(camp["publish_enabled"])

        agy = json.loads(responses[3]["result"]["content"][0]["text"])
        self.assertTrue(agy["dry_run"])
        self.assertEqual(agy["mode"], "plan")

    def test_publish_hard_locked_and_draft_storage(self) -> None:
        self.assertFalse(PUBLISH_ENABLED)
        with tempfile.TemporaryDirectory() as tmp:
            import campaign_client
            orig = campaign_client.DRAFTS_DIR
            try:
                campaign_client.DRAFTS_DIR = Path(tmp)
                res = save_campaign_draft(
                    campaign_name="Test Draft Campaign",
                    objective="Verify draft-only save",
                    target_cohorts=["cohort_1"],
                    posts=[{"title": "Post 1", "copy": "Test copy", "platform": "facebook"}],
                )
                self.assertTrue(res["saved"])
                self.assertFalse(res["published"])
                self.assertTrue(Path(res["draft_json"]).is_file())
                self.assertTrue(Path(res["draft_markdown"]).is_file())
            finally:
                campaign_client.DRAFTS_DIR = orig

    def test_pillow_image_forensics(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            img_path = Path(tmp) / "mint_card.jpg"
            Image.new("RGB", (1080, 1080), (245, 245, 244)).save(img_path, format="JPEG")
            forensics, data_url = inspect_image_forensics(img_path)
            self.assertEqual(forensics["width"], 1080)
            self.assertEqual(forensics["height"], 1080)
            self.assertGreater(forensics["wcag_contrast_dark_text_#141414"], 10.0)
            self.assertTrue(data_url.startswith("data:image/jpeg;base64,"))


if __name__ == "__main__":
    unittest.main(verbosity=2)
