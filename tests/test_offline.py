"""Offline kit regressions using temporary fixtures and no remote repositories."""
import contextlib
import hashlib
import io
import json
import os
from pathlib import Path
import stat
import sys
import tempfile
import unittest
from unittest.mock import patch
from zipfile import ZipFile, ZipInfo

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "Coordination"))
import recover


class OfflineKitTests(unittest.TestCase):
    def setUp(self):
        temp = tempfile.TemporaryDirectory()
        self.addCleanup(temp.cleanup)
        self.kit = Path(temp.name)
        self.enterContext(patch.object(recover, "KIT", self.kit))
        self.enterContext(contextlib.redirect_stdout(io.StringIO()))
        self.enterContext(contextlib.redirect_stderr(io.StringIO()))
        for item in recover.PAYLOAD:
            (self.kit / item).write_bytes(b"fixture\n")
        self.snapshot = {"schema": "iris.offline/1", "version": "test", "irisCommit": "0" * 40}
        (self.kit / "snapshot.json").write_text(json.dumps(self.snapshot), encoding="utf-8")
        self.manifest = self.kit / "CONTENTS.sha256"
        self.manifest.write_text("".join(
            f"{recover.digest(self.kit / name)}  {name}\n" for name in sorted(recover.PAYLOAD)
        ), encoding="ascii")

    def test_verify_without_git_and_reject_damage(self):
        with patch.object(recover, "git") as git:
            self.assertEqual(recover.main(["--verify-only"]), 0)
            (self.kit / "Sources-and-Lumen-LFS.zip").write_bytes(b"damaged")
            output = self.kit / "new"
            self.assertEqual(recover.main([str(output)]), 1)
            self.assertFalse(output.exists())
            git.assert_not_called()

    def test_require_complete_inventory(self):
        lines = self.manifest.read_text().splitlines()
        for invalid in (lines[1:], lines + [lines[0]], [lines[0][:66] + "../outside", *lines[1:]]):
            self.manifest.write_text("\n".join(invalid), encoding="ascii")
            with self.assertRaises(ValueError):
                recover.check_kit(self.kit)

    def test_existing_output_is_untouched(self):
        sentinel = self.kit / "do-not-change"
        sentinel.write_bytes(b"old work")
        with patch.object(recover, "git") as git:
            self.assertEqual(recover.main([str(self.kit), "--local-pixie"]), 1)
            git.assert_not_called()
        self.assertEqual(sentinel.read_bytes(), b"old work")

    def test_disallow_ambiguous_members_before_writing(self):
        for name in ("Lumen/../file", "Lumen/./file", "Other/file", "Lumen/a:b",
                     "Lumen/FILE", "Lumen/escape\\test", "/file", "Lumen/link"):
            with self.subTest(name=name), ZipFile(io.BytesIO(), "w") as archive:
                archive.writestr("Lumen/file", "original")
                entry = ZipInfo(name)
                if name == "Lumen/link":
                    entry.external_attr = (stat.S_IFLNK | 0o777) << 16
                archive.writestr(entry, "test")
                with self.assertRaises(ValueError):
                    recover.check_names(archive, {"Lumen"})

    def test_local_git_environment(self):
        with patch.dict(os.environ, {"GIT_DIR": "foreign", "GIT_CONFIG_COUNT": "2"}):
            recover.local_environment()
            self.assertNotIn("GIT_DIR", os.environ)
            self.assertNotIn("GIT_CONFIG_COUNT", os.environ)
            self.assertEqual(os.environ["GIT_ALLOW_PROTOCOL"], "file")

    def test_hydration_checks_every_file_even_for_shared_objects(self):
        data = b"same model"
        oid = hashlib.sha256(data).hexdigest()
        files = f"{oid} * a.glb\n{oid} * b.glb"
        expected = {"files": 2, "objects": 1}
        for name in ("a.glb", "b.glb"):
            (self.kit / name).write_bytes(data)
        with patch.object(recover, "git", return_value=files) as git:
            recover.hydrate(self.kit, expected)
            (self.kit / "b.glb").write_bytes(b"wrong model")
            with self.assertRaisesRegex(ValueError, "b.glb"):
                recover.hydrate(self.kit, expected)
            git.return_value = files.replace(" * b.glb", " - b.glb")
            with self.assertRaisesRegex(ValueError, "pointer"):
                recover.hydrate(self.kit, expected)
