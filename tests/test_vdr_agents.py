"""Exercise agent discovery installs in empty, customized and incomplete recovery trees."""
import contextlib
import io
import json
from pathlib import Path
import sys
import tempfile
import unittest
from unittest.mock import patch

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "Coordination"))
import vdr_agents
from package_vdr import public_records


class DiscoveryTests(unittest.TestCase):
    def setUp(self):
        self.enterContext(contextlib.redirect_stdout(io.StringIO()))
        self.root = Path(self.enterContext(tempfile.TemporaryDirectory())).resolve()
        self.parent = self.root / "all projects"
        self.parent.mkdir()
        self.store = self.parent / ".resources"

    def make_store(self, path):
        data = {"AGENTS.md": b"Local contract", "CLAUDE.md": b"@AGENTS.md",
                "manifest.json": b'{"schema_version":1,"categories":{"logos":{}}}',
                "vdr.cmd": b"fixture", "tools/vdr.py": b"fixture"}
        for name, contents in data.items():
            file = path / name
            file.parent.mkdir(parents=True, exist_ok=True)
            file.write_bytes(contents)
        return {name: vdr_agents.digest(contents) for name, contents in data.items()}

    def test_common_parent_instructions_and_launcher(self):
        self.make_store(self.store)
        folder = self.parent / "Lumen"
        folder.mkdir()
        instructions = folder / "AGENTS.md"
        instructions.write_text("Keep the game instructions.")
        with self.assertRaisesRegex(ValueError, "Missing discovery"):
            vdr_agents.prepare(self.parent)
        self.assertFalse((self.parent / "AGENTS.md").exists())
        vdr_agents.prepare(self.parent, install=True)
        before = {name: (self.parent / name).stat().st_mtime_ns for name in vdr_agents.guides()}
        self.assertIn("vD-Resources", (self.parent / "AGENTS.md").read_text(encoding="utf-8"))
        link = (self.parent / "CLAUDE.md").read_text(encoding="utf-8").splitlines()[-1]
        self.assertEqual(link, "@.resources/AGENTS.md")
        self.assertTrue((self.parent / link[1:]).samefile(self.store / "AGENTS.md"))
        launcher = (self.parent / "codex-vdr.cmd").read_text(encoding="ascii")
        self.assertIn(r'project_root_markers=[\"codex-vdr.cmd\"]', launcher)
        vdr_agents.prepare(self.parent, install=True)
        vdr_agents.prepare(self.parent)
        for name, stamp in before.items():
            self.assertEqual((self.parent / name).stat().st_mtime_ns, stamp)
        self.assertEqual(instructions.read_text(), "Keep the game instructions.")

    def test_custom_file_prevents_all_writes_and_can_be_merged_manually(self):
        self.make_store(self.store)
        custom = self.parent / "CLAUDE.md"
        custom.write_bytes(b"Local agreements\n")
        with self.assertRaisesRegex(ValueError, "Existing instructions"):
            vdr_agents.prepare(self.parent, install=True)
        self.assertEqual(custom.read_bytes(), b"Local agreements\n")
        self.assertFalse((self.parent / "AGENTS.md").exists())
        self.assertFalse((self.parent / "codex-vdr.cmd").exists())
        content = custom.read_bytes() + vdr_agents.guides()["CLAUDE.md"]
        custom.write_bytes(content)
        vdr_agents.prepare(self.parent, install=True)
        self.assertEqual(custom.read_bytes(), content)

    def test_refuse_checkout_missing_store_and_escaping_paths(self):
        with self.assertRaisesRegex(ValueError, "Missing"):
            vdr_agents.prepare(self.parent, install=True)
        (self.parent / ".git").mkdir()
        with self.assertRaisesRegex(ValueError, "common parent"):
            vdr_agents.prepare(self.parent, install=True)
        for name in ("../outside", "/outside", "C:/outside", ".git/config", "tools\\bad"):
            with self.subTest(name=name), self.assertRaises(ValueError):
                vdr_agents.member(self.parent, name)

    def test_offline_payload_preflight_and_repeated_check(self):
        originals = vdr_agents.guides()
        kit = self.root / "kit"
        entries = self.make_store(kit / "Store")
        manifest = kit / "VDR-CONTENTS.json"
        manifest.write_text(json.dumps({"schema": "iris.offline-vdr/1", "files": entries}))
        script = kit / "Store/tools/vdr.py"
        with patch.object(vdr_agents, "HERE", kit), patch.object(vdr_agents, "guides", return_value=originals):
            script.write_bytes(b"unreviewed")
            with self.assertRaisesRegex(ValueError, "Damaged"):
                vdr_agents.prepare(self.parent, install=True)
            self.assertEqual(list(self.parent.iterdir()), [])
            script.write_bytes(b"fixture")
            vdr_agents.prepare(self.parent, install=True)
            vdr_agents.prepare(self.parent)
            existing = self.store / "AGENTS.md"
            existing.write_bytes(b"Custom store")
            with self.assertRaisesRegex(ValueError, "Another VDR"):
                vdr_agents.prepare(self.parent, install=True)
            self.assertEqual(existing.read_bytes(), b"Custom store")

    def test_published_consumer_selection_excludes_local_routes(self):
        records = public_records()
        self.assertEqual(len(records["edges"]), 5)
        self.assertEqual(len(records["registry"]["assets"]), 5)
        self.assertNotIn("vaw", records["projects"])
        self.assertTrue(all(edge["from"] == "vdr" for edge in records["edges"]))
