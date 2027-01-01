"""Minimal GLB reader/writer and linear-skinning evaluator for the Iris tools.

Edits stay at the container level: untouched accessors keep their exact bytes.
Needs only NumPy (Blender's bundled Python already has it).
"""
import json
import struct

import numpy as np

COMPONENT = {5120: np.int8, 5121: np.uint8, 5122: np.int16, 5123: np.uint16, 5125: np.uint32, 5126: np.float32}
WIDTH = {"SCALAR": 1, "VEC2": 2, "VEC3": 3, "VEC4": 4, "MAT4": 16}


class Glb:
    def __init__(self, path):
        with open(path, "rb") as stream:
            data = stream.read()
        magic, version, length = struct.unpack_from("<4sII", data)
        if magic != b"glTF" or version != 2 or length != len(data):
            raise ValueError(f"{path} is not a complete GLB 2.0 file")
        size, kind = struct.unpack_from("<I4s", data, 12)
        if kind != b"JSON":
            raise ValueError("first GLB chunk must be JSON")
        self.json = json.loads(data[20:20 + size])
        size_bin, kind = struct.unpack_from("<I4s", data, 20 + size)
        if kind != b"BIN\0":
            raise ValueError("second GLB chunk must be BIN")
        start = 28 + size
        self.bin = bytearray(data[start:start + size_bin][:self.json["buffers"][0]["byteLength"]])
        self.nodes = self.json["nodes"]
        self.parent = {c: i for i, n in enumerate(self.nodes) for c in n.get("children", [])}

    def _view(self, view, offset, dtype, count, width):
        view = self.json["bufferViews"][view]
        dtype = np.dtype(dtype)
        stride = view.get("byteStride", dtype.itemsize * width)
        start = view.get("byteOffset", 0) + offset
        return np.ndarray((count, width), dtype, self.bin, start, (stride, dtype.itemsize)).copy()

    def read(self, index):
        a = self.json["accessors"][index]
        width, dtype = WIDTH[a["type"]], COMPONENT[a["componentType"]]
        if "bufferView" in a:
            out = self._view(a["bufferView"], a.get("byteOffset", 0), dtype, a["count"], width)
        else:
            out = np.zeros((a["count"], width), dtype)
        if "sparse" in a:
            s = a["sparse"]
            ix = self._view(s["indices"]["bufferView"], s["indices"].get("byteOffset", 0),
                            COMPONENT[s["indices"]["componentType"]], s["count"], 1)[:, 0]
            out[ix] = self._view(s["values"]["bufferView"], s["values"].get("byteOffset", 0), dtype, s["count"], width)
        return out

    def append(self, array, kind, bounds=False, target=None):
        """Append a dense accessor and return its index."""
        array = np.asarray(array)
        self.bin.extend(b"\0" * (-len(self.bin) % 4))
        view = {"buffer": 0, "byteOffset": len(self.bin), "byteLength": array.nbytes}
        if target:
            view["target"] = target
        self.json["bufferViews"].append(view)
        self.bin.extend(array.tobytes())
        code = next(k for k, v in COMPONENT.items() if v == array.dtype.type)
        flat = array.reshape(len(array), -1)
        accessor = {"bufferView": len(self.json["bufferViews"]) - 1, "componentType": code, "count": len(array), "type": kind}
        if bounds:
            accessor["min"] = [float(x) for x in flat.min(0)]
            accessor["max"] = [float(x) for x in flat.max(0)]
        self.json["accessors"].append(accessor)
        return len(self.json["accessors"]) - 1

    def save(self, path):
        self.bin.extend(b"\0" * (-len(self.bin) % 4))
        self.json["buffers"][0]["byteLength"] = len(self.bin)
        text = json.dumps(self.json, ensure_ascii=False, separators=(",", ":")).encode()
        text += b" " * (-len(text) % 4)
        with open(path, "wb") as stream:
            stream.write(struct.pack("<4sII", b"glTF", 2, 28 + len(text) + len(self.bin)))
            stream.write(struct.pack("<I4s", len(text), b"JSON") + text)
            stream.write(struct.pack("<I4s", len(self.bin), b"BIN\0") + self.bin)

    # Rig access -----------------------------------------------------------

    @property
    def joints(self):
        return self.json["skins"][0]["joints"]

    @property
    def joint_names(self):
        return [self.nodes[j]["name"] for j in self.joints]

    def inverse_bind(self):
        return self.read(self.json["skins"][0]["inverseBindMatrices"]).reshape(-1, 4, 4).transpose(0, 2, 1).astype(float)

    def rest(self):
        """Default local TRS, keyed by node index."""
        return {i: [np.array(n.get("translation", (0, 0, 0)), float), np.array(n.get("rotation", (0, 0, 0, 1)), float),
                    np.array(n.get("scale", (1, 1, 1)), float)] for i, n in enumerate(self.nodes)}

    def animation(self, name):
        return next(a for a in self.json["animations"] if a["name"] == name)

    def sample(self, name, time):
        """Return (local TRS by node, morph weights by mesh) for a clip time."""
        pose, weights = self.rest(), {}
        for i, m in enumerate(self.json["meshes"]):
            count = len(m["primitives"][0].get("targets", []))
            if count:
                weights[i] = np.array(m.get("weights", [0] * count), float)
        clip = self.animation(name)
        for channel in clip["channels"]:
            s = clip["samplers"][channel["sampler"]]
            node, path = channel["target"]["node"], channel["target"]["path"]
            key = ("translation", "rotation", "scale", "weights").index(path)
            value = interpolate(self.read(s["input"])[:, 0].astype(float), self.read(s["output"]).astype(float),
                                time, s.get("interpolation", "LINEAR"), path == "rotation")
            if path == "weights":
                weights[self.nodes[node]["mesh"]] = value
            else:
                pose[node][key] = value
        return pose, weights

    def world(self, pose):
        out = {}

        def visit(i):
            if i not in out:
                local = trs(*pose[i])
                out[i] = visit(self.parent[i]) @ local if i in self.parent else local
            return out[i]

        for i in range(len(self.nodes)):
            visit(i)
        return out

    def skin_matrices(self, pose):
        world = self.world(pose)
        return np.array([world[j] for j in self.joints]) @ self.inverse_bind()

    def deform(self, mesh, primitive, skin, weights=None):
        p = self.json["meshes"][mesh]["primitives"][primitive]
        points = self.read(p["attributes"]["POSITION"]).astype(float)
        if weights is not None:
            for w, t in zip(weights, p.get("targets", [])):
                if w and "POSITION" in t:
                    points += w * self.read(t["POSITION"])
        joints = self.read(p["attributes"]["JOINTS_0"])
        w = self.read(p["attributes"]["WEIGHTS_0"]).astype(float)
        points = np.c_[points, np.ones(len(points))]
        return np.einsum("vk,vkij,vj->vi", w, skin[joints], points)[:, :3]


def interpolate(times, values, time, mode, rotation):
    values = values.reshape(len(times), -1)
    if time <= times[0]:
        return values[0].copy()
    if time >= times[-1]:
        return values[-1].copy()
    k = int(np.searchsorted(times, time, "right")) - 1
    if mode == "STEP":
        return values[k].copy()
    f = (time - times[k]) / (times[k + 1] - times[k])
    return slerp(values[k], values[k + 1], f) if rotation else values[k] * (1 - f) + values[k + 1] * f


# Quaternions are XYZW, as in glTF ------------------------------------------

def slerp(a, b, f):
    d = float(a @ b)
    if d < 0:
        b, d = -b, -d
    if d > 0.9995:
        q = a + f * (b - a)
    else:
        t = np.arccos(d)
        q = (np.sin((1 - f) * t) * a + np.sin(f * t) * b) / np.sin(t)
    return q / np.linalg.norm(q)


def matrix(q):
    x, y, z, w = q / np.linalg.norm(q)
    return np.array([[1 - 2 * (y * y + z * z), 2 * (x * y - z * w), 2 * (x * z + y * w)],
                     [2 * (x * y + z * w), 1 - 2 * (x * x + z * z), 2 * (y * z - x * w)],
                     [2 * (x * z - y * w), 2 * (y * z + x * w), 1 - 2 * (x * x + y * y)]])


def quaternion(m):
    k = np.array([[m[0, 0] - m[1, 1] - m[2, 2], 0, 0, 0],
                  [m[0, 1] + m[1, 0], m[1, 1] - m[0, 0] - m[2, 2], 0, 0],
                  [m[0, 2] + m[2, 0], m[1, 2] + m[2, 1], m[2, 2] - m[0, 0] - m[1, 1], 0],
                  [m[2, 1] - m[1, 2], m[0, 2] - m[2, 0], m[1, 0] - m[0, 1], np.trace(m)]]) / 3
    values, vectors = np.linalg.eigh(k)
    q = vectors[:, np.argmax(values)]
    return q if q[3] >= 0 else -q


def trs(t, r, s):
    out = np.eye(4)
    out[:3, :3] = matrix(r) * s
    out[:3, 3] = t
    return out


def axis_angle(axis, degrees):
    axis = np.asarray(axis, float)
    half = np.radians(degrees) / 2
    q = np.r_[axis / np.linalg.norm(axis) * np.sin(half), np.cos(half)]
    return matrix(q)
