"""Offline regression tests for public recovery. Never contact a Git remote."""
import contextlib
import io
import json
from pathlib import Path
import sys
import tempfile
import unittest
from unittest.mock import patch

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "Coordination"))
import restore


class RecoveryChecks(unittest.TestCase):
    def setUp(self):
        area = tempfile.TemporaryDirectory()
        self.addCleanup(area.cleanup)
        self.root = Path(area.name)
        self.enterContext(contextlib.redirect_stdout(io.StringIO()))
        self.enterContext(contextlib.redirect_stderr(io.StringIO()))

    def test_inventory_and_patch_identity(self):
        sources = dict(restore.selection(None))
        self.assertEqual(len(sources), 12)
        self.assertEqual(len({folder.name for folder in sources}), len(sources))
        self.assertEqual(set(restore.SOURCES["changes"]), {"PixieEngine", "PixieEditor"})
        for name in restore.SOURCES["changes"]:
            key = Path("PixieEngineWorkspace", name)
            spec, filename = restore.change(name, sources[key])
            patch_data = Path(filename).read_bytes()
            self.assertEqual(patch_data.count(b"diff --git "), spec["files"])
            self.assertRegex(spec["tree"], "^[0-9a-f]{40}$")
            with self.assertRaisesRegex(ValueError, "Wrong base"):
                restore.change(name, "0" * 40)

    def test_refuses_existing_root_before_any_git_operation(self):
        keep = self.root / "sentinel"
        keep.write_bytes(b"keep")
        with patch.object(restore, "git") as git:
            self.assertEqual(restore.main(["--restore", str(self.root)]), 1)
            self.assertEqual(restore.main([]), 0)
            git.assert_not_called()
        self.assertEqual(keep.read_bytes(), b"keep")

    def test_workspace_must_match_its_composition(self):
        root = self.root / "CatgirlsWorkspace"
        root.mkdir()
        members = restore.SOURCES["roots"][root.name]["members"]
        rows = [{"folder": key, "commit": value} for key, value in members.items()]
        composition = root / "composition.json"
        composition.write_text(json.dumps({"sources": rows}), encoding="utf-8")
        restore.verify_composition(root)
        rows.pop()
        composition.write_text(json.dumps({"sources": rows}), encoding="utf-8")
        with self.assertRaisesRegex(ValueError, "composition differs"):
            restore.verify_composition(root)

    def test_offline_inspection_rejects_local_work_without_touching_it(self):
        folder = self.root / "example"
        folder.mkdir()
        restore.git(folder, "init", "--quiet")
        file = folder / "data.txt"
        file.write_bytes(b"original\n")
        restore.git(folder, "add", "data.txt")
        restore.git(folder, "-c", "user.name=Fixture", "-c", "user.email=test@example.invalid",
                    "-c", "commit.gpgSign=false", "commit", "-qm", "Fixture")
        commit = restore.git(folder, "rev-parse", "HEAD")
        restore.inspect(folder, commit, False)
        work = folder / "new.txt"
        work.write_bytes(b"unfinished\n")
        with self.assertRaisesRegex(ValueError, "Untracked"):
            restore.inspect(folder, commit, False)
        self.assertEqual(work.read_bytes(), b"unfinished\n")
