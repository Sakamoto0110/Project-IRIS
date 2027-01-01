"""Synthetic VDR fixtures. A consumer audit must work without a local store."""
import contextlib
import hashlib
import io
import json
from pathlib import Path
import sys
import tempfile
import unittest

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "Coordination"))
from asset_checks import AssetChecks


class AssetTests(unittest.TestCase):
    def setUp(self):
        self.output = self.enterContext(contextlib.redirect_stdout(io.StringIO()))
        self.root = Path(self.enterContext(tempfile.TemporaryDirectory())).resolve()
        self.font = b"font\n"
        self.notice = b"terms\n"
        self.projects = {"vdr": {"root": "dev/.resources"}, "game": {"root": "dev/Game"}}
        self.edges = [{"from": "vdr", "to": "game", "state": "observed",
                       "copies": {"font": ["ui/display.ttf"]}}]
        self.registry = {
            "repository": "Sakamoto0110/vD-Resources", "commit": "a" * 40,
            "assets": {"font": {"path": "fonts/display.ttf", "notice": "terms",
                                "sha256": hashlib.sha256(self.font).hexdigest(), "license": "test"},
                       "terms": {"path": "fonts/license.txt",
                                 "sha256": hashlib.sha256(self.notice).hexdigest()}}}
        self.folder = self.root / "Game/ui"
        self.folder.mkdir(parents=True)
        (self.folder / "display.ttf").write_bytes(self.font)
        (self.folder / "license.txt").write_bytes(self.notice)

    def checks(self):
        return AssetChecks(self.registry, self.projects, self.edges)

    def test_standalone_receiver_and_line_endings_are_read_only(self):
        notice = self.folder / "license.txt"
        notice.write_bytes(b"terms\r\n")
        self.assertEqual(self.checks().verify(self.root), 2)
        self.assertIn("CRLF", self.output.getvalue())
        self.assertEqual(notice.read_bytes(), b"terms\r\n")
        self.assertFalse((self.root / ".resources").exists())
        (self.folder / "display.ttf").write_bytes(b"font\r\n")
        with self.assertRaisesRegex(ValueError, "SHA-256 mismatch.*display.ttf"):
            self.checks().verify(self.root, "game")

    def test_missing_and_edited_notices_stop_the_check(self):
        notice = self.folder / "license.txt"
        notice.write_bytes(b"different terms\n")
        with self.assertRaisesRegex(ValueError, "SHA-256 mismatch.*license.txt"):
            self.checks().verify(self.root)
        notice.unlink()
        with self.assertRaisesRegex(ValueError, "missing.*license.txt"):
            self.checks().verify(self.root)
        self.assertFalse(notice.exists())

    def test_catalog_checks_identity_license_and_content(self):
        store = self.root / ".resources"
        (store / "fonts").mkdir(parents=True)
        font = store / "fonts/display.ttf"
        font.write_bytes(self.font)
        (store / "fonts/license.txt").write_bytes(self.notice)
        items = [{"aliases": [name], "path": pin["path"], "sha256": pin["sha256"]}
                 for name, pin in self.registry["assets"].items()]
        items[0].update(license="test", license_file="fonts/license.txt")

        def save():
            data = {"schema_version": 1, "categories": {"fonts": {"items": items}}}
            (store / "manifest.json").write_text(json.dumps(data), encoding="utf-8")

        save()
        self.assertEqual(self.checks().verify(self.root, "vdr"), 2)
        for key in ("path", "license", "license_file", "sha256", "aliases"):
            original = items[0][key]
            items[0][key] = ["other"] if key == "aliases" else "different"
            save()
            with self.subTest(key=key), self.assertRaisesRegex(ValueError, "catalog changed"):
                self.checks().verify(self.root, "vdr")
            items[0][key] = original
        save()
        font.write_bytes(b"modified")
        with self.assertRaisesRegex(ValueError, "SHA-256 mismatch"):
            self.checks().verify(self.root, "vdr")

    def test_rejects_unsafe_paths_ambiguous_selections_and_unknown_consumers(self):
        with self.assertRaisesRegex(ValueError, "No VDR checks"):
            self.checks().verify(self.root, "unknown")
        for paths in (["../outside"], ["/absolute"], ["C:/outside"], ["a\\b"],
                      ["ui/a", "ui/a"], []):
            self.edges[0]["copies"] = {"font": paths}
            with self.subTest(paths=paths), self.assertRaises(ValueError):
                self.checks()
        self.edges[0]["copies"] = {"unknown": ["ui/a"]}
        with self.assertRaisesRegex(ValueError, "Invalid asset selection"):
            self.checks()
