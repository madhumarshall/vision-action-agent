from __future__ import annotations

import base64
import json
import sys
import tempfile
import threading
import unittest
import urllib.request
from pathlib import Path

import cv2
import numpy as np

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT / "src"))

from vision_agent.actions import ActionRegistry
from vision_agent.camera.capture import decode_base64_jpeg
from vision_agent.core.agent import VisionAgent
from vision_agent.core.audit import AuditLog
from vision_agent.core.types import ActionStatus, Detection
from vision_agent.core.agent import VisionAgent
from vision_agent.server import VisionServer


class FakeDetector:
    name = "fake-local"

    def detect(self, frame):
        return [Detection("person", 0.91, 10, 10, 100, 200), Detection("chair", 0.72, 300, 100, 80, 90)]


class VisionAgentTests(unittest.TestCase):
    def test_analysis_is_local_structured_and_prompt_aware(self) -> None:
        report = VisionAgent(FakeDetector()).analyze(
            np.zeros((480, 640, 3), dtype=np.uint8),
            "Find the person",
        )
        self.assertEqual(1, len(report.detections))
        self.assertEqual("person", report.detections[0].label)
        self.assertIn("person", report.summary)
        self.assertEqual("fake-local", report.provider)

    def test_jpeg_decode_and_audit_do_not_store_images(self) -> None:
        frame = np.zeros((20, 30, 3), dtype=np.uint8)
        ok, encoded = cv2.imencode(".jpg", frame)
        self.assertTrue(ok)
        value = base64.b64encode(encoded.tobytes()).decode()
        decoded = decode_base64_jpeg("data:image/jpeg;base64," + value)
        self.assertEqual((20, 30, 3), decoded.shape)
        with tempfile.TemporaryDirectory() as directory:
            audit = AuditLog(Path(directory) / "audit.jsonl")
            VisionAgent(FakeDetector(), audit).analyze(frame, "objects")
            text = (Path(directory) / "audit.jsonl").read_text(encoding="utf-8")
            self.assertIn("[NOT STORED]", text)
            self.assertNotIn(value, text)

    def test_actions_default_inactive_and_physical_types_blocked(self) -> None:
        with tempfile.TemporaryDirectory() as directory:
            config = Path(directory) / "actions.json"
            config.write_text(json.dumps({"actions": {
                "inactive": {"active": False, "type": "http", "url": "http://127.0.0.1:9"},
                "robot": {"active": True, "type": "robot", "url": "http://127.0.0.1:9"},
                "external": {"active": True, "type": "http", "url": "https://example.com/action"},
            }}), encoding="utf-8")
            registry = ActionRegistry(config)
            self.assertEqual(ActionStatus.INACTIVE, registry.execute("inactive").status)
            self.assertEqual(ActionStatus.DENIED, registry.execute("robot", approved=True).status)
            self.assertEqual(ActionStatus.DENIED, registry.execute("external").status)

    def test_action_requires_approval_and_external_host_is_rejected(self) -> None:
        with tempfile.TemporaryDirectory() as directory:
            config = Path(directory) / "actions.json"
            config.write_text(json.dumps({"actions": {
                "notify": {"active": True, "type": "http", "url": "http://127.0.0.1:9"},
                "public": {"active": True, "type": "http", "url": "https://example.com"},
            }}), encoding="utf-8")
            registry = ActionRegistry(config)
            self.assertEqual(ActionStatus.DENIED, registry.execute("notify").status)
            self.assertEqual(ActionStatus.DRY_RUN, registry.execute("notify", approved=True, dry_run=True).status)
            self.assertEqual(ActionStatus.FAILED, registry.execute("public", approved=True, dry_run=False).status)

    def test_browser_analysis_api_never_requires_camera_or_model(self) -> None:
        server = VisionServer(("127.0.0.1", 0), VisionAgent(FakeDetector()))
        thread = threading.Thread(target=server.serve_forever, daemon=True)
        thread.start()
        host, port = server.server_address
        try:
            frame = np.zeros((20, 30, 3), dtype=np.uint8)
            ok, encoded = cv2.imencode(".jpg", frame)
            self.assertTrue(ok)
            body = json.dumps({
                "prompt": "person",
                "image": base64.b64encode(encoded.tobytes()).decode(),
            }).encode()
            request = urllib.request.Request(
                f"http://{host}:{port}/api/analyze",
                data=body,
                headers={"Content-Type": "application/json"},
                method="POST",
            )
            with urllib.request.urlopen(request, timeout=5) as response:
                result = json.loads(response.read())
            self.assertEqual("fake-local", result["provider"])
            self.assertEqual("person", result["detections"][0]["label"])
        finally:
            server.shutdown()
            server.server_close()
            thread.join(timeout=5)

    def test_one_command_launchers_exist_and_are_portable(self) -> None:
        for name in ("runManually.py", "runManuallyUi.py", "runManuallyUi.sh", "runManuallyUi.cmd"):
            self.assertTrue((ROOT / name).is_file(), name)
        self.assertIn("#!/usr/bin/env bash", (ROOT / "runManuallyUi.sh").read_text())
        self.assertIn("runManually.py", (ROOT / "runManuallyUi.py").read_text())


if __name__ == "__main__":
    unittest.main()
