#!/usr/bin/env python3
"""Regression tests for scripts/capture_transcript.py spool-then-flush behavior (UGT-TRV-019 C5)."""

from __future__ import annotations

import hashlib
import io
import json
import sys
import tempfile
import unittest
from contextlib import redirect_stdout
from pathlib import Path
from unittest import mock

REPO_ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(REPO_ROOT / "scripts"))

import capture_transcript as ct  # noqa: E402


class CaptureTranscriptSpoolTests(unittest.TestCase):
    def setUp(self) -> None:
        self._tmp = tempfile.TemporaryDirectory()
        self.root = Path(self._tmp.name)
        self.spool_dir = self.root / ".tryavarta" / "transcript-spool"
        self.index_path = self.root / "transcripts" / "index.jsonl"
        self.sessions_dir = self.root / "transcripts" / "sessions"
        self.src_path = self.root / "native.jsonl"

        self._patches = [
            mock.patch.object(ct, "REPO_ROOT", self.root),
            mock.patch.object(ct, "SPOOL_DIR", self.spool_dir),
            mock.patch.object(ct, "INDEX_PATH", self.index_path),
            mock.patch.object(ct, "SESSIONS_DIR", self.sessions_dir),
        ]
        for p in self._patches:
            p.start()

    def tearDown(self) -> None:
        for p in reversed(self._patches):
            p.stop()
        self._tmp.cleanup()

    def _run_hook(self, payload: dict[str, object], *, agent: str = "copilot", event: str = "agentStop") -> dict[str, object]:
        out = io.StringIO()
        with mock.patch.object(sys, "stdin", io.StringIO(json.dumps(payload))), redirect_stdout(out):
            rc = ct._handle_hook(agent, event)
        self.assertEqual(rc, 0)
        return json.loads(out.getvalue())

    def test_hook_spools_without_modifying_tracked_files(self) -> None:
        self.src_path.write_text('{"turn": 1, "type": "user.message"}\n', encoding="utf-8")
        res = self._run_hook({"sessionId": "conv-123", "transcriptPath": str(self.src_path)})
        self.assertEqual(res, {})
        self.assertFalse(self.index_path.exists())
        self.assertFalse(self.sessions_dir.exists())

        spooled = ct.list_spool()
        self.assertEqual(len(spooled), 1)
        self.assertEqual(spooled[0]["conversation_id"], "conv-123")
        self.assertEqual(
            spooled[0]["transcript_sha256"],
            hashlib.sha256(self.src_path.read_bytes()).hexdigest(),
        )
        self.assertTrue(ct.spool_has_conversation("conv-123"))

    def test_hook_updates_spool_idempotently_and_on_growth(self) -> None:
        self.src_path.write_text('{"turn": 1}\n', encoding="utf-8")
        self._run_hook({"sessionId": "conv-grow", "transcriptPath": str(self.src_path)})
        first = ct.list_spool()[0]

        # Same bytes -> identical metadata object kept
        self._run_hook({"sessionId": "conv-grow", "transcriptPath": str(self.src_path)})
        second = ct.list_spool()[0]
        self.assertEqual(first, second)

        # Appended event -> spool updated, still zero tracked files touched
        self.src_path.write_text('{"turn": 1}\n{"turn": 2}\n', encoding="utf-8")
        self._run_hook({"sessionId": "conv-grow", "transcriptPath": str(self.src_path)})
        third = ct.list_spool()[0]
        self.assertNotEqual(first["transcript_sha256"], third["transcript_sha256"])
        self.assertEqual(third["transcript_sha256"], hashlib.sha256(self.src_path.read_bytes()).hexdigest())
        self.assertFalse(self.index_path.exists())

    def test_hook_fails_closed_on_secret(self) -> None:
        fake_key = "ghp_" + "A" * 36
        self.src_path.write_text(json.dumps({"msg": fake_key}) + "\n", encoding="utf-8")
        res_cp = self._run_hook(
            {"sessionId": "conv-sec", "transcriptPath": str(self.src_path)},
            agent="copilot",
            event="agentStop",
        )
        self.assertEqual(res_cp.get("decision"), "block")
        self.assertEqual(ct.list_spool(), [])

        res_agy = self._run_hook(
            {"conversationId": "conv-sec", "transcriptPath": str(self.src_path)},
            agent="antigravity",
            event="Stop",
        )
        self.assertEqual(res_agy.get("decision"), "continue")
        self.assertEqual(ct.list_spool(), [])

    def test_flush_spool_promotes_and_is_idempotent(self) -> None:
        self.src_path.write_text('{"turn": 1}\n{"turn": 2}\n', encoding="utf-8")
        expected_sha = hashlib.sha256(self.src_path.read_bytes()).hexdigest()
        self._run_hook({"sessionId": "conv-flush", "transcriptPath": str(self.src_path)})

        flushed = ct.flush_spool(rebuild_artifacts=False)
        self.assertEqual(len(flushed), 1)
        self.assertEqual(flushed[0]["transcript_sha256"], expected_sha)
        self.assertEqual(ct.list_spool(), [])

        idx_rows = [json.loads(line) for line in self.index_path.read_text(encoding="utf-8").splitlines() if line.strip()]
        self.assertEqual(len(idx_rows), 1)
        target = self.root / idx_rows[0]["transcript_path"]
        self.assertEqual(target.read_bytes(), self.src_path.read_bytes())

        # Re-spooling identical bytes and flushing drops spool without rewriting index
        before_text = self.index_path.read_text(encoding="utf-8")
        self._run_hook({"sessionId": "conv-flush", "transcriptPath": str(self.src_path)})
        self.assertEqual(len(ct.list_spool()), 1)
        flushed_again = ct.flush_spool(rebuild_artifacts=False)
        self.assertEqual(flushed_again, [])
        self.assertEqual(ct.list_spool(), [])
        self.assertEqual(self.index_path.read_text(encoding="utf-8"), before_text)

    def test_flush_rejects_tampered_secret_in_spool(self) -> None:
        self.src_path.write_text('{"turn": 1}\n', encoding="utf-8")
        self._run_hook({"sessionId": "conv-tamper", "transcriptPath": str(self.src_path)})
        meta = ct.list_spool()[0]
        spool_file = self.spool_dir / meta["spool_file"]
        spool_file.write_text(json.dumps({"msg": "AKIA" + "B" * 16}) + "\n", encoding="utf-8")

        with self.assertRaises(ValueError):
            ct.flush_spool(rebuild_artifacts=False)
        self.assertFalse(self.index_path.exists())

    def test_conversation_id_traversal_is_confined_to_spool_dir(self) -> None:
        self.src_path.write_text('{"turn": 1}\n', encoding="utf-8")
        self._run_hook({"sessionId": "../../escape/id", "transcriptPath": str(self.src_path)})
        meta = ct.list_spool()[0]
        target = self.spool_dir / meta["spool_file"]
        self.assertEqual(target.resolve().parent, self.spool_dir.resolve())

    def test_build_world_graph_ignores_spool_dir(self) -> None:
        import build_world_graph as bwg

        self.assertIn(".tryavarta", bwg.IGNORED_DIRS)
        self.src_path.write_text('{"turn": 1}\n', encoding="utf-8")
        self._run_hook({"sessionId": "conv-wg", "transcriptPath": str(self.src_path)})
        with mock.patch.object(bwg, "REPO_ROOT", self.root):
            artifacts = bwg._discover_artifacts()
        self.assertFalse(any(a.startswith(".tryavarta/") for a in artifacts))

    def test_missing_transcript_path_fallback(self) -> None:
        dirty = mock.Mock(stdout=" M README.md\n")
        clean = mock.Mock(stdout="")

        # Dirty working tree + unlogged conversation -> continue (antigravity) / block (copilot)
        with mock.patch.object(ct.subprocess, "run", return_value=dirty):
            res_agy = self._run_hook({"conversationId": "conv-remote"}, agent="antigravity", event="Stop")
            self.assertEqual(res_agy.get("decision"), "continue")
            self.assertIn("in_session_summary", str(res_agy.get("reason", "")))

            res_cp = self._run_hook({"sessionId": "conv-remote"}, agent="copilot", event="agentStop")
            self.assertEqual(res_cp.get("decision"), "block")
            self.assertIn("in_session_summary", str(res_cp.get("reason", "")))

            # Continuation guard prevents infinite Stop loop
            res_cont = self._run_hook(
                {"conversationId": "conv-remote", "continuationActive": True},
                agent="antigravity",
                event="Stop",
            )
            self.assertEqual(res_cont, {})

        # Clean working tree -> no interruption
        with mock.patch.object(ct.subprocess, "run", return_value=clean):
            self.assertEqual(self._run_hook({"conversationId": "conv-remote"}, agent="antigravity", event="Stop"), {})

        # Already logged in transcripts/index.jsonl -> no interruption even when dirty
        self.index_path.parent.mkdir(parents=True, exist_ok=True)
        self.index_path.write_text(json.dumps({"conversation_id": "conv-remote"}) + "\n", encoding="utf-8")
        with mock.patch.object(ct.subprocess, "run", return_value=dirty):
            self.assertEqual(self._run_hook({"conversationId": "conv-remote"}, agent="antigravity", event="Stop"), {})


if __name__ == "__main__":
    unittest.main()
