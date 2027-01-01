"""Offline checks for the repository and local machine boundary."""
import contextlib
import io
import json
import shutil
import sys
import tempfile
import unittest
from pathlib import Path
from unittest.mock import patch

REPO = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(REPO / "Coordination"))
import iris
import stage


class IrisTests(unittest.TestCase):
    def setUp(self):
        self.enterContext(contextlib.redirect_stdout(io.StringIO()))
        temp = tempfile.TemporaryDirectory()
        self.addCleanup(temp.cleanup)
        self.root = Path(temp.name).resolve()
        self.here = self.root / "Coordination"
        self.here.mkdir()
        for name in ("resources", "projects", "relations", "pipelines", "assets"):
            shutil.copyfile(iris.HERE / f"{name}.json", self.here / f"{name}.json")
        self.enterContext(patch.object(iris, "HERE", self.here))

    def api(self, *args):
        with patch.object(sys, "argv", ["iris.py", "api", *args]):
            return iris.main()

    def test_clone_defaults_and_local_edits(self):
        defaults = self.here / "resources.json"
        before = defaults.read_bytes()
        local = self.here / "provider.local.json"
        self.assertEqual(iris.Map().tool_status("isolation", "openai-images"), "paused")
        self.assertIsNone(iris.Map().provider["balance"])
        self.api()
        self.assertFalse(local.exists())
        self.api("--balance", "4.25", "--source", "owner")
        self.assertEqual(iris.Map().provider["balance"]["amount"], "4.25")
        self.api("--availability", "unavailable")
        self.assertEqual(iris.Map().provider["use"], "paused")
        self.assertEqual(iris.Map().provider["balance"]["amount"], "4.25")
        self.assertEqual(before, defaults.read_bytes())
        current = local.read_bytes()
        with self.assertRaises(ValueError):
            self.api("--balance", "-1")
        self.assertEqual(current, local.read_bytes())

    def test_invalid_local_state_does_not_reset_decisions(self):
        path = self.here / "provider.local.json"
        path.write_text("broken", encoding="utf-8")
        with self.assertRaises(json.JSONDecodeError):
            self.api("--use", "eligible")
        self.assertEqual(path.read_text(), "broken")

    def test_repository_paths(self):
        board = iris.Map()
        for row in board.projects.values():
            if row["root"].startswith("iris/"):
                self.assertTrue((iris.local(row["root"]) / row["anchor"]).is_file())
        for row in board.edges:
            if row["proof"].startswith("iris/"):
                self.assertTrue(iris.local(row["proof"]).is_file())
        for entry in [*board.artifacts.values(), *board.tools.values()]:
            if entry.get("path", "").startswith("iris/"):
                self.assertTrue(iris.local(entry["path"]).is_file())
        with self.assertRaises(ValueError):
            iris.local("iris/../external")

    def test_vdr_project_and_manual_asset_review(self):
        board = iris.Map()
        self.assertEqual(set(board.assets.public), {
            "catgirls-studio", "pixieengine", "pixieeditor", "lumen", "nekolib"})
        self.assertEqual(sum(len(board.assets.copies[key]) for key in board.assets.public), 21)
        self.assertIn("vaw", board.assets.copies)
        self.assertNotIn("vdr", board.scope("nekolib"))
        self.assertEqual(board.projects["vdr"]["root"], "dev/.resources")
        with patch.dict(iris.ROOTS, {"dev": self.root}):
            self.assertEqual(board.plan("asset-review"), 2)
            store = self.root / ".resources"
            for name in ("AGENTS.md", "manifest.json", "tools/vdr.py", "vdr.cmd"):
                path = store / name
                path.parent.mkdir(exist_ok=True, parents=True)
                path.touch()
            (self.root / "AGENTS.md").touch()
            (self.root / "CLAUDE.md").touch()
            with patch("iris.importlib.util.find_spec", return_value=True), \
                    patch("iris.shutil.which", return_value="available"):
                self.assertEqual(board.plan("asset-review"), 3)
            board.resources["disabledByProject"]["vdr"] = ["vdr"]
            self.assertEqual(board.plan("asset-review"), 2)

    def test_stage_and_repeat(self):
        dest = self.root / "study"
        stage.stage(dest, dry_run=True)
        self.assertFalse(dest.exists())
        stage.stage(dest)
        actual = {p.relative_to(dest) for p in dest.rglob("*") if p.is_file()}
        self.assertEqual((dest / "LICENSE").read_bytes(), (REPO / "LICENSE").read_bytes())
        self.assertEqual(set(stage.files()), actual)
        self.assertTrue((dest / "Isolation/Studio.targets").is_file())
        self.assertTrue((dest / "Lumen/LICENSE").is_file())
        self.assertFalse(any(p.suffix in {".png", ".glb", ".zip", ".dll"} for p in actual))
        stage.stage(dest)

    def test_stage_preserves_existing_work(self):
        dest = self.root / "study"
        conflict = dest / "Procedural-01/app.py"
        conflict.parent.mkdir(parents=True)
        conflict.write_bytes(b"owner edits")
        with self.assertRaises(ValueError):
            stage.stage(dest)
        self.assertEqual(conflict.read_bytes(), b"owner edits")
        self.assertFalse((dest / "Iris-Base").exists())
        with self.assertRaises(ValueError):
            stage.stage(REPO / "Tools")


if __name__ == "__main__":
    unittest.main()
