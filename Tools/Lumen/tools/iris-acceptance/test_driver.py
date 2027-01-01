"""Offline contract tests. They never run the game, SDK or MCP server."""
import base64
import ctypes
import io
import json
from pathlib import Path
import struct
from types import SimpleNamespace
import unittest
from unittest.mock import Mock, patch
import zlib

from desktop import Desktop, Process, Startup, key_message
from mirror import SIGNATURE, blocks, chunk, encode
from routes import HZ, KEY, plans
from run import (ASSETS, BRIDGE_BYSTANDERS, Client, LAB_STUDY, PROTOCOL, REQUIRED, VIOLETA,
                 capture, digest, player_inventory, run, run_case)
from shipping import Player


def timeline(plan):
    tick = 0
    for tool, params in plan.commands:
        yield tick, tool, params
        if tool == "world.step":
            tick += params["count"]


class DriverTests(unittest.TestCase):
    def test_coverage_and_control_edges(self):
        coverage, filenames = set(), set()
        for plan, checks in plans(None, 12):
            coverage.update(checks)
            held = set()
            for tick, tool, params in timeline(plan):
                self.assertIn(tool, REQUIRED)
                if tool == "world.step":
                    self.assertIn(params["count"], range(1, HZ + 1))
                elif tool == "world.capture":
                    name = params["name"]
                    self.assertRegex(name, r"^[A-Za-z0-9_-]{1,64}$")
                    self.assertNotIn(name, filenames)
                    filenames.add(name)
                elif tool in ("world.key", "world.mouse_button"):
                    code = (tool, params.get("key", params.get("button")))
                    self.assertNotEqual(params["down"], code in held)
                    if params["down"]:
                        held.add(code)
                    else:
                        held.remove(code)
            self.assertFalse(held, plan.prefix)
        self.assertEqual(coverage, {f"CAM-{i:02}" for i in range(1, 11)})

    def test_mirror_sampling_never_changes_inputs(self):
        baseline = None
        for fps in (0, 5, 10, 12, 15, 20, 30, 60):
            plan, _ = next(plans(["07"], fps))
            edges = [(t, p["key"], p["down"]) for t, tool, p in timeline(plan) if tool == "world.key"]
            if baseline is None:
                baseline = edges
            self.assertEqual(edges, baseline)
            waves = [t for t, key, down in edges if down and key == KEY["L"]]
            switches = [t for t, key, down in edges if down and key == KEY["X"]]
            self.assertEqual(len(waves), 2)
            self.assertEqual([switches[i] - waves[i] for i in range(2)], [46, 46])
            frames = [t for t, tool, p in timeline(plan) if tool == "world.capture" and "-seq-" in p["name"]]
            if fps:
                self.assertEqual(frames, list(range(waves[0], waves[0] + 301, HZ // fps)))
            else:
                self.assertFalse(frames)

    def test_number_selection(self):
        self.assertEqual([r.prefix for r, _ in plans(["reflection", "03"], 0)],
                         ["07-reflection", "03-free-look"])
        for invalid in (["01", "entry"], ["unknown"]):
            with self.assertRaises(ValueError):
                list(plans(invalid, 12))

    def test_handshake_and_stale_receipt(self):
        hello = {"project": "Lumen", "capabilities": dict(capture=True, world=True, transport=True)}
        native = {"result": {"value": hello, "session": "example", "sequence": 2, "frame": 10}}
        reply = {"content": [{"type": "text", "text": json.dumps(native)}]}
        results = [{"protocolVersion": PROTOCOL}, {"tools": [{"name": t} for t in REQUIRED]}, reply, reply]
        messages = [dict(jsonrpc="2.0", id=i, result=r) for i, r in enumerate(results, 1)]
        messages.insert(1, dict(jsonrpc="2.0", method="notifications/tools/list_changed"))
        proc = SimpleNamespace(stdin=io.BytesIO(), stdout=io.BytesIO(
            b"".join(json.dumps(m).encode() + b"\n" for m in messages)))
        client = Client(proc, io.StringIO(), 1)
        self.assertEqual(client.open()[1], hello)
        requests = list(map(json.loads, proc.stdin.getvalue().splitlines()))
        self.assertEqual([r["method"] for r in requests],
                         ["initialize", "notifications/initialized", "tools/list", "tools/call"])
        self.assertNotIn("id", requests[1])
        self.assertEqual(requests[-1]["params"], {"name": "world.hello", "arguments": {"parameters": {}}})
        with self.assertRaisesRegex(RuntimeError, "stale native"):
            client.call("world.stats")

    def test_failed_step_ends_case(self):
        def call(tool, **params):
            if tool == "world.cursor":
                return {"queued_for_step": True}, []
            if tool == "world.reset":
                return {"stats": {"paused": True, "mode": "play", "steps": 0}}, []
            self.assertEqual(tool, "world.step")
            return {"steps_run": 0}, []

        plan, _ = next(plans(["entry"], 0))
        with self.assertRaisesRegex(RuntimeError, "fixed-step"):
            run_case(SimpleNamespace(call=call), Path.cwd(), plan, {})

    def test_capture_must_match_step_and_mcp_bytes(self):
        root = Path.cwd().resolve()
        receipt = dict(path=str(root / "example.png"), alpha=1.0, steps=3, width=1, height=1)
        data = "iVBORw0KGgoAAAANSUhEUgAAAAEAAAABCAQAAAC1HAwCAAAAC0lEQVR42mP8/x8AAwMCAO+X2KkAAAAASUVORK5CYII="
        content = [dict(type="image", mimeType="image/png", data=data)]
        with patch.object(Path, "read_bytes", return_value=base64.b64decode(data)):
            self.assertEqual(capture(root, "example", 3, receipt, content)["size"], (1, 1))
            with self.assertRaisesRegex(RuntimeError, "step"):
                capture(root, "example", 4, receipt, content)
            content[0]["data"] = ""
            with self.assertRaisesRegex(RuntimeError, "mismatched"):
                capture(root, "example", 3, receipt, content)


class VioletaTests(unittest.TestCase):
    def setUp(self):
        self.root = Path("virtual-export")
        self.model = VIOLETA["playerModel"]
        self.mapping = VIOLETA["playerMapping"]
        glb = b"player fixture"
        self.config = {"id": VIOLETA["playerId"], "model": self.model, "asset": "gameplay.glb",
                       "runtime": {"sha256": digest(glb), "bytes": len(glb)}}
        self.files = {name: b"iris" for name in ASSETS}
        self.files.update({self.model: glb, self.mapping: json.dumps(self.config).encode()})
        self.hashes = {name: digest(raw) for name, raw in self.files.items()}

    def inventory(self, required=False, manifest=None):
        def key(path):
            return path.relative_to(self.root).as_posix()

        with patch.object(Path, "is_file", lambda p: key(p) in self.files), \
             patch.object(Path, "read_bytes", lambda p: self.files[key(p)]):
            return player_inventory(self.root, required, manifest)

    def test_packaged_player_and_preserved_iris(self):
        evidence = self.inventory(True, self.hashes)
        self.assertEqual(evidence["expectedPlayer"], VIOLETA)
        self.assertEqual(evidence["playerAssetHashes"], {k: self.hashes[k] for k in (self.model, self.mapping)})
        self.assertEqual(self.inventory(), evidence)
        for name in (self.model, self.mapping):
            with self.assertRaisesRegex(RuntimeError, "digest mismatch"):
                self.inventory(manifest={**self.hashes, name: "incorrect"})
            with self.assertRaisesRegex(RuntimeError, "Incomplete"):
                self.inventory(manifest={k: v for k, v in self.hashes.items() if k != name})
        del self.files["assets/npcs/iris-gameplay/Iris-gameplay.glb"]
        with self.assertRaisesRegex(RuntimeError, "Iris assets"):
            self.inventory()

    def test_current_inventory_rejects_lab_study_in_files_or_manifest(self):
        historic = {**self.hashes, LAB_STUDY: digest(b"lab only")}
        with self.assertRaisesRegex(RuntimeError, "1,536-strand study"):
            self.inventory(True, historic)
        self.files[LAB_STUDY] = b"lab only"
        for manifest in (self.hashes, None):
            with self.assertRaisesRegex(RuntimeError, "1,536-strand study"):
                self.inventory(True, manifest)
        self.assertEqual(self.inventory(False, historic)["expectedPlayer"], VIOLETA)

    def test_stale_model_or_wrong_mapping_cannot_be_the_player(self):
        for field in ("asset", "model", "id"):
            self.files[self.mapping] = json.dumps({**self.config, field: "iris"}).encode()
            with self.assertRaisesRegex(RuntimeError, "mapping identity"):
                self.inventory()
        self.files[self.mapping] = json.dumps(self.config).encode()
        self.files[self.model] = b"another player"
        with self.assertRaisesRegex(RuntimeError, "mapping does not match"):
            self.inventory()

    def test_legacy_is_distinct_from_incomplete_and_strict_runs(self):
        del self.files[self.model]
        with self.assertRaisesRegex(RuntimeError, "Incomplete"):
            self.inventory()
        del self.files[self.mapping]
        self.assertEqual(self.inventory(), {})
        with self.assertRaisesRegex(RuntimeError, "Incomplete"):
            self.inventory(True)
        with self.assertRaisesRegex(RuntimeError, "Incomplete"):
            self.inventory(manifest=self.hashes)
        with patch("run.evidence", return_value={}), patch("run.connection") as launch:
            with self.assertRaisesRegex(RuntimeError, "Violeta demonstration"):
                run(SimpleNamespace(), plans(["violeta"], 12, include_violeta=True))
            launch.assert_not_called()

    def test_every_current_native_sample_identifies_the_bridge_bystanders(self):
        actors = [{"role": role, "model": name, "submitted": False} for role, name in BRIDGE_BYSTANDERS.items()]

        def poll(*rows):
            report = {**self.inventory(True), "requireBridgeRoster": True}
            player = Player(Mock(), self.root, io.StringIO(), report)
            lines = b"".join(json.dumps(dict(VIOLETA, tick=i, **row)).encode() + b"\n" for i, row in enumerate(rows))
            with patch.object(Path, "open", return_value=io.BytesIO(lines)):
                player.poll()
            return report

        current = {"bridgeBystanders": actors}
        report = poll(current, dict(current, showcase=True))
        self.assertEqual(report["bridgeModels"], BRIDGE_BYSTANDERS)
        self.assertEqual(report["rosterSamples"], 2)
        for bad in ([], actors[:1], actors + [actors[0]], [actors[0], dict(actors[1], model=LAB_STUDY)]):
            with self.assertRaisesRegex(RuntimeError, "bridge bystanders at tick 1"):
                poll(current, {"bridgeBystanders": bad})
        with self.assertRaisesRegex(RuntimeError, "bridge bystanders at tick 0"):
            poll({})
        with self.assertRaisesRegex(RuntimeError, "Showcase submitted"):
            poll({"bridgeBystanders": [dict(actors[0], submitted=True), actors[1]], "showcase": True})

    def test_every_native_sample_must_identify_the_playable_actor(self):
        def poll(*rows):
            player = Player(Mock(), self.root, io.StringIO(), self.inventory())
            lines = b"".join(json.dumps(dict(row, tick=i)).encode() + b"\n" for i, row in enumerate(rows))
            with patch.object(Path, "open", return_value=io.BytesIO(lines)):
                player.poll()
            return player.report

        report = poll(VIOLETA, VIOLETA)
        self.assertEqual(report["playerIdentity"], VIOLETA)
        self.assertEqual(report["identitySamples"], 2)
        for field in VIOLETA:
            with self.assertRaisesRegex(RuntimeError, "playable character at tick 1"):
                poll(VIOLETA, {**VIOLETA, field: "iris"})
            with self.assertRaisesRegex(RuntimeError, "playable character at tick 0"):
                poll({k: v for k, v in VIOLETA.items() if k != field})

    def test_deterministic_optional_mcp_route(self):
        self.assertEqual(len(list(plans(None, 12, include_violeta=True))), 8)
        plan, _ = next(plans(["violeta"], 0, include_violeta=True))
        second, _ = next(plans(["09"], 60, include_violeta=True))
        self.assertEqual(plan.commands, second.commands)
        held, shots = set(), {}
        for tick, tool, params in timeline(plan):
            if tool == "world.key":
                self.assertNotEqual(params["down"], params["key"] in held)
                (held.add if params["down"] else held.remove)(params["key"])
            if tool == "world.capture":
                name = params["name"]
                self.assertRegex(name, r"^[A-Za-z0-9_-]{1,64}$")
                self.assertNotIn(name, shots)
                shots[name] = (tick, set(held))
        self.assertFalse(held)
        times = [tick for tick, _ in shots.values()]
        self.assertEqual(times, sorted(set(times)))
        for label in ("face", "side", "front", "three-quarter", "wave"):
            self.assertIn(KEY["alt"], shots[f"09-violeta-{label}"][1])
        self.assertEqual(shots["09-violeta-walk-diagonal"][1], {KEY["W"], KEY["D"]})
        self.assertEqual(shots["09-violeta-run-diagonal"][1], {KEY["W"], KEY["D"], KEY["shift"]})
        for label in ("turn-left-45", "turn-right-90", "stop"):
            self.assertFalse(shots["09-violeta-" + label][1])


class MirrorTests(unittest.TestCase):
    @staticmethod
    def image(payload):
        return (SIGNATURE + chunk(b"IHDR", struct.pack(">IIBBBBB", 1, 1, 8, 6, 0, 0, 0))
                + chunk(b"IDAT", zlib.compress(payload, level=0)) + chunk(b"IEND"))

    def test_uneven_tick_timing_and_lossless_frames(self):
        output = io.BytesIO()
        pixels = [bytes([0, index, 18, 24, 255]) for index in range(3)]
        frames = [{"tick": t, "file": i} for i, t in enumerate((90, 96, 105))]
        encode(output, frames, lambda i: self.image(pixels[i]))
        parts = list(blocks(output.getvalue()))
        self.assertEqual([tag for tag, _ in parts], [b"IHDR", b"acTL", b"fcTL", b"IDAT",
                                                      b"fcTL", b"fdAT", b"fcTL", b"fdAT", b"IEND"])
        self.assertEqual(struct.unpack(">II", parts[1][1]), (3, 0))
        ids = [struct.unpack_from(">I", p)[0] for tag, p in parts if tag in (b"fcTL", b"fdAT")]
        self.assertEqual(ids, list(range(5)))
        delays = [struct.unpack_from(">HH", p, 20) for tag, p in parts if tag == b"fcTL"]
        self.assertEqual(delays, [(6, HZ), (9, HZ), (9, HZ)])
        actual = [zlib.decompress(parts[3][1]), zlib.decompress(parts[5][1][4:]), zlib.decompress(parts[7][1][4:])]
        self.assertEqual(actual, pixels)

    def test_reject_broken_timing_and_corruption(self):
        frames = [{"tick": 10, "file": "one.png"}, {"tick": 10, "file": "two.png"}]
        with self.assertRaisesRegex(ValueError, "increase"):
            encode(io.BytesIO(), frames, lambda _: b"")
        frames[1]["tick"] = 17
        data = bytearray(self.image(bytes(5)))
        data[-1] ^= 1
        with self.assertRaisesRegex(ValueError, "Corrupt"):
            encode(io.BytesIO(), frames, lambda _: data)


class ShippingTests(unittest.TestCase):
    def test_private_startup(self):
        # Exercise startup ordering with mocked handles only. No user32 call,
        # desktop creation, process launch or filesystem mutation takes place.
        desktop = Mock(name="private")
        desktop.name = "LumenIrisFixture"
        desktop.current.return_value = 1
        desktop.create.return_value = 2
        desktop.process = Process()

        def create(exe, cmd, ps, ts, inherit, flags, env, cwd, startup, proc):
            self.assertEqual(exe, "Lumen.exe")
            self.assertFalse(inherit)
            self.assertNotIn("--dev-", cmd.value)
            self.assertEqual(cwd, "empty")
            self.assertEqual(ctypes.cast(startup, ctypes.POINTER(Startup)).contents.desktop, "LumenIrisFixture")
            self.assertIn("LUMEN_CAPTURE_DIR=output", env[:len(env)])
            return True

        desktop.launch.side_effect = create
        with Desktop.open(desktop, "Lumen.exe", "empty", "output", "1280x720", 10):
            desktop.attach.assert_called_once_with(10)
        self.assertEqual([args.args[0] for args in desktop.assign.call_args_list], [2, 1])
        self.assertEqual(desktop.create.call_args.args[4] & 0x0100, 0)
        desktop.stop.assert_called_once()
        desktop.close.assert_called_once_with(2)

    def test_scancodes_and_key_edges(self):
        for code in [*KEY.values(), "shot", "burst", "right-ctrl", "showcase", "pause-npc"]:
            press, vk, flags = key_message(code, True)
            release, vk2, up = key_message(code, False)
            self.assertEqual((press, release, vk), (0x0100, 0x0101, vk2))
            self.assertEqual(up ^ flags, 0xC0000000)
            self.assertTrue((flags >> 16) & 0xFF)
        self.assertEqual(key_message("shot", True)[1], 0x6B)
        self.assertEqual(key_message("burst", True)[1], 0x6D)
        self.assertEqual(key_message("right-ctrl", True)[2] >> 16, 0x11D)
        self.assertEqual(key_message("pause-npc", True)[:2], (0x0100, 0x73))

    def test_npc_binding_cannot_become_a_system_shortcut(self):
        game = Mock()
        player = Player(game, Path.cwd(), io.StringIO(), {})
        player.key("alt", True)
        with self.assertRaisesRegex(RuntimeError, "Alt"):
            player.key("pause-npc", True)
        self.assertEqual(game.key.call_count, 1)
        player.key("alt", False)
        player.key("pause-npc", True)
        with self.assertRaisesRegex(RuntimeError, "Alt"):
            player.key("alt", True)

    def test_only_window_route_uses_the_run_alias(self):
        game = Mock()
        player = Player(game, Path.cwd(), io.StringIO(), {})
        player.key(KEY["shift"], True)
        game.key.assert_called_once_with("right-ctrl", True)
        player.key(KEY["shift"], False)
        self.assertFalse(player.held)
        plan, _ = next(plans(["entry"], 0))
        self.assertTrue(any(tool == "world.key" and p == {"key": 340, "down": True}
                            for tool, p in plan.commands))

    def test_only_complete_frame_rows_are_consumed(self):
        p = Player(Mock(), Path.cwd(), io.StringIO(), {})
        first = b'{"tick": 2}\r\n{"tick": 3'
        with patch.object(Path, "open", side_effect=[io.BytesIO(first), io.BytesIO(first + b'}\r\n')]):
            p.poll()
            self.assertEqual(p.state["tick"], 2)
            p.poll()
        self.assertEqual([frame["tick"] for frame in p.frames], [2, 3])


if __name__ == "__main__":
    unittest.main()
