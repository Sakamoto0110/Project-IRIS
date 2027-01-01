"""Keep the maintainer guide usable from a Git clone without neighboring projects."""
import json
import posixpath
import re
import subprocess
import unittest
from pathlib import Path
from urllib.parse import unquote, urlsplit

ROOT = Path(__file__).resolve().parents[1]


def read(path):
    return (ROOT / path).read_text(encoding="utf-8")


def records(name):
    return json.loads(read(f"Coordination/{name}.json"))[name]


def rows(document, section):
    """Read the first cell and remaining content of ID rows in a named table."""
    body = document.split(f"## {section}\n", 1)[1].split("\n## ", 1)[0]
    return re.findall(r"^\| `([^`]+)` \| (.+)$", body, re.MULTILINE)


def evidence(path):
    root, relative = path.split("/", 1)
    return {"dev": f"`{relative}`", "iris": f"](../{relative})"}[root]


class GuideTests(unittest.TestCase):
    def test_project_ids_and_anchors(self):
        projects = records("projects")
        index = rows(read("Docs/Contracts.md"), "Project lookup")
        self.assertCountEqual([key for key, _ in index], projects.keys())
        for key, row in index:
            project = projects[key]
            self.assertIn(evidence(f"{project['root']}/{project['anchor']}"), row, key)

    def test_connections_and_proof(self):
        register = read("Docs/Contracts.md")
        actual = re.findall(r"^\| `([^`]+)` \| `([^`]+)` \| `([^`]+)` \| .*? \| (.+) \|$",
                            register, re.MULTILINE)
        expected = [(edge["from"], edge["to"], edge["state"], evidence(edge["proof"]))
                    for edge in records("relations")]
        # IRIS files have descriptive Markdown link labels. Compare their destinations.
        actual = [(src, dst, state, re.sub(r"^\[[^]]+", "", proof))
                  for src, dst, state, proof in actual]
        self.assertCountEqual(actual, expected)

    def test_plan_index(self):
        index = rows(read("Coordination/README.md"), "Choose a plan")
        self.assertCountEqual([key for key, _ in index], records("pipelines").keys())

    def test_navigation_in_a_clean_checkout(self):
        names = subprocess.check_output(["git", "ls-files", "-z"], cwd=ROOT)
        tracked = set(names.decode("utf-8").strip("\0").split("\0"))
        pages = {name: read(name) for name in tracked if name.endswith(".md")}
        for name, body in pages.items():
            if name.startswith("Docs/") or name == "Coordination/README.md":
                self.assertIn(f"]({name})", pages["README.md"])
            # Only prose links count. Examples can mention generated and local files.
            prose = re.sub(r"^```.*?^```\s*$", "", body, flags=re.MULTILINE | re.DOTALL)
            for href in re.findall(r"\[[^]\n]*\]\(([^)\n]+)\)", prose):
                link = urlsplit(href)
                if link.scheme in ("https", "http", "mailto"):
                    continue
                with self.subTest(page=name, href=href):
                    target = name
                    if link.path:
                        target = posixpath.normpath(posixpath.join(posixpath.dirname(name),
                                                                  unquote(link.path)))
                    exists = target in tracked or any(p.startswith(target + "/") for p in tracked)
                    self.assertTrue(exists, f"Missing tracked file or directory {target}")
                    if link.fragment and target in pages:
                        titles = re.findall(r"^#{1,6} (.+)$", pages[target], re.MULTILINE)
                        anchors = [re.sub(r"[^\w -]", "", title.lower()).replace(" ", "-")
                                   for title in titles]
                        self.assertIn(unquote(link.fragment), anchors)
