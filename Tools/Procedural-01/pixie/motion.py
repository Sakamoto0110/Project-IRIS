"""Procedural in-place motion for the Iris rig.

Every joint is posed by a delta from the bind pose, written in model axes
(+X her left, +Y up, +Z forward) and carried by the parent joint.
"""
import numpy as np

from glb import axis_angle, matrix, quaternion, slerp

RATE = 30
WALK_SPEED, RUN_SPEED = 1.6, 4.0  # CdcView::Walk
REACH = 0.997  # Longest hip-to-ankle distance, as a share of the leg
HEEL = np.array([0.0, -0.1612, -0.035])  # Contact point relative to the ankle
FINGERS = ("index", "middle", "ring", "little")


def rx(a): return axis_angle((1, 0, 0), a)
def ry(a): return axis_angle((0, 1, 0), a)
def rz(a): return axis_angle((0, 0, 1), a)


def ease(x):
    x = np.clip(x, 0, 1)
    return x * x * x * (x * (6 * x - 15) + 10)


def partial(m, f):
    return matrix(slerp(np.array([0, 0, 0, 1.0]), quaternion(m), f))


class Rig:
    def __init__(self, glb):
        self.names = glb.joint_names
        self.rest = glb.rest()
        self.node = dict(zip(self.names, glb.joints))
        world = glb.world(self.rest)
        self.bind = {n: world[i][:3, 3] for n, i in self.node.items()}
        # World matrices carry rounding in scale; keep the pure rotations.
        self.turn = {n: matrix(quaternion(world[i][:3, :3])) for n, i in self.node.items()}
        self.parent = {n: next((p for p in self.names if self.node[p] == glb.parent.get(i)), None)
                       for n, i in self.node.items()}
        self.order = sorted(self.names, key=self.depth)
        self.glb = glb

    def depth(self, name):
        return 0 if self.parent[name] is None else 1 + self.depth(self.parent[name])


class Pose:
    def __init__(self, rig):
        self.rig, self.delta, self.shift = rig, {}, np.zeros(3)

    def world_delta(self, name):
        if name is None:
            return np.eye(3)
        return self.world_delta(self.rig.parent[name]) @ self.delta.get(name, np.eye(3))

    def set_world(self, name, turn):
        self.delta[name] = self.world_delta(self.rig.parent[name]).T @ turn

    def point(self, name):
        parent = self.rig.parent[name]
        if parent is None:
            return self.rig.bind[name] + self.shift
        return self.point(parent) + self.world_delta(parent) @ (self.rig.bind[name] - self.rig.bind[parent])

    def limb(self, upper, lower, end, target, pole):
        """Two-bone IK that keeps limb lengths and bends toward the pole."""
        bind = self.rig.bind
        a, b = np.linalg.norm(bind[lower] - bind[upper]), np.linalg.norm(bind[end] - bind[lower])
        root = self.point(upper)
        span = target - root
        length = np.linalg.norm(span)
        if length > (a + b) * 0.9999:
            raise ValueError(f"{end} target is {length:.4f} m away, limb reaches {a + b:.4f} m")
        axis = span / length
        bend = pole - axis * (pole @ axis)
        bend /= np.linalg.norm(bend)
        x = (a * a - b * b + length * length) / (2 * length)
        knee = root + axis * x + bend * np.sqrt(max(a * a - x * x, 0))
        old_axis = bind[end] - bind[upper]
        old_axis /= np.linalg.norm(old_axis)
        # The bind bend is small, so take its plane from the actual joint offset.
        old = bind[lower] - bind[upper]
        old = old - old_axis * (old @ old_axis)
        old_side, side = np.cross(old_axis, old / np.linalg.norm(old)), np.cross(axis, bend)
        for name, start, stop, was in ((upper, root, knee, bind[lower] - bind[upper]),
                                       (lower, knee, target, bind[end] - bind[lower])):
            self.set_world(name, frame(stop - start, side) @ frame(was, old_side).T)

    def locals(self):
        out = {}
        for name in self.rig.names:
            p = self.rig.parent[name]
            carry = self.rig.turn[p] if p else np.eye(3)
            q = quaternion(carry.T @ self.delta.get(name, np.eye(3)) @ self.rig.turn[name])
            out[name] = q
        return out


def frame(direction, side):
    y = direction / np.linalg.norm(direction)
    z = np.cross(side, y)
    z /= np.linalg.norm(z)
    return np.c_[np.cross(y, z), y, z]


def curl(pose, side, amount):
    """Close the fingers toward the palm by the same angle at each link."""
    axis = pose.rig.turn[f"hand.{side}"] @ np.array([1.0, 0, 0])
    for k, finger in enumerate(FINGERS):
        for link in (1, 2, 3):
            pose.delta[f"{finger}.{link}.{side}"] = axis_angle(axis, amount * (1 + 0.12 * k))


def tail(pose, phase, sway, lift=0.0):
    for k in range(1, 10):
        pose.delta[f"tail.0{k}"] = ry(sway * np.sin(2 * np.pi * (phase - 0.07 * k))) @ rx(lift if k < 4 else 0)


def look_ahead(pose, keep=np.eye(3)):
    """Neck and head share the correction that keeps the face forward."""
    correction = pose.world_delta("chest").T @ keep
    pose.delta["neck"] = partial(correction, 0.5)
    pose.set_world("head", keep)


def arms(pose, left, right, flex_left, flex_right, open_=4.0):
    for side, sign, swing, flex in (("L", 1, left, flex_left), ("R", -1, right, flex_right)):
        pose.delta[f"clavicle.{side}"] = ry(-sign * swing * 0.10)
        pose.delta[f"upper.{side}"] = rx(-swing) @ rz(sign * open_)
        pose.delta[f"fore.{side}"] = rx(-flex)


# Locomotion ---------------------------------------------------------------

# An even number of keys per cycle puts both foot contacts exactly on a key.
WALK = dict(cycle=24 / RATE, stance=0.58, speed=WALK_SPEED, width=0.062, strike=24, push=54, lift=0.065,
            bob=0.014, high=0.29, drop=0.0, yaw=7, roll=3, lean=3, arm=20, arm_bias=4, flex=16, flex_swing=12,
            open_=5, tail=4, travel=0, hips=0, feet=0, curl=9)
RUN = dict(cycle=18 / RATE, stance=0.31, speed=RUN_SPEED, width=0.045, strike=6, push=52, lift=0.20,
           bob=0.028, high=0.42, drop=0.010, yaw=9, roll=4, lean=11, arm=38, arm_bias=-8, flex=82, flex_swing=14,
           open_=9, tail=7, travel=0, hips=0, feet=0, curl=24)
BACK = dict(WALK, cycle=22 / RATE, stance=0.60, strike=10, push=40, lift=0.035, arm=14, lean=-1, yaw=5, bob=0.013)
STRAFE = dict(WALK, cycle=22 / RATE, stance=0.60, strike=10, push=40, lift=0.04, yaw=4, lean=2, arm=10, width=0.075,
              bob=0.013, open_=8)
RUN_BACK = dict(RUN, strike=4, push=44, lift=0.12, lean=2, arm=22, arm_bias=2, flex=62, bob=0.022, yaw=6)
RUN_STRAFE = dict(RUN, strike=4, push=46, lift=0.13, lean=5, arm=18, arm_bias=2, flex=58, bob=0.022, yaw=5,
                  width=0.075)


class Gait:
    """Phase 0 is left-foot contact. The planted sole moves at exactly -speed."""

    def __init__(self, rig, spec):
        self.rig, self.s = rig, spec
        self.direction = ry(spec["travel"]) @ np.array([0, 0, 1.0])
        self.span = spec["speed"] * spec["stance"] * spec["cycle"]
        self.level = 0.0
        phases = np.arange(240) / 240
        self.level = min(self.clearance(p) for p in phases)

    def foot(self, side, phase):
        """Return (ankle, foot pitch, toe pitch). Positive pitch lifts the heel."""
        s = self.s
        phase %= 1
        if phase < s["stance"]:
            return self.stance(side, phase / s["stance"])
        u = (phase - s["stance"]) / (1 - s["stance"])
        start, pitch, _ = self.stance(side, 1)
        stop, strike, _ = self.stance(side, 0)
        h = 1e-4
        seconds = s["cycle"] * (1 - s["stance"])
        slope = 1 / (h * s["stance"] * s["cycle"]) * seconds
        leave = (start - self.stance(side, 1 - h)[0]) * slope
        # A full-speed retraction would overshoot the step and pull the hips down.
        land = (self.stance(side, h)[0] - stop) * slope * 0.4
        u2, u3 = u * u, u * u * u
        ankle = ((2 * u3 - 3 * u2 + 1) * start + (u3 - 2 * u2 + u) * leave
                 + (3 * u2 - 2 * u3) * stop + (u3 - u2) * land)
        ankle[1] = start[1] * (1 - ease(u)) + stop[1] * ease(u) + s["lift"] * np.sin(np.pi * u ** 0.65) ** 2
        angle = pitch + (strike - pitch) * ease(u * 1.12)
        return ankle, angle, -pitch * (1 - ease(u * 2.5))

    def stance(self, side, t):
        s, bind = self.s, self.rig.bind
        sign = 1 if side == "L" else -1
        heel = -s["strike"] * (1 - ease(t / 0.22))
        push = s["push"] * ease((t - 0.45) / 0.62) / ease(0.55 / 0.62)
        ankle0 = bind[f"foot.{side}"]
        flat = ry(s["travel"]) @ np.array([sign * s["width"], 0, 0]) + self.direction * self.span * (0.5 - t)
        # Centre the shoe, whose ankle sits behind its middle, over the stride.
        flat += ry(s["feet"]) @ np.array([0, 0, -0.045])
        flat[1] = ankle0[1]
        pitch = heel + push
        turn = ry(s["feet"])
        pivot = HEEL if pitch < 0 else bind[f"toes.{side}"] - ankle0
        ankle = flat + turn @ (pivot - rx(pitch) @ pivot)
        return ankle, pitch, -max(pitch, 0)

    def pelvis(self, pose, phase):
        s = self.s
        c = np.cos(2 * np.pi * phase)
        pose.delta["pelvis"] = (ry(s["hips"] - s["yaw"] * c) @ rx(s["lean"] * 0.4)
                                @ rz(s["roll"] * np.sin(2 * np.pi * (phase + 0.05))))
        pose.shift = np.array([0, self.level + s["bob"] * np.cos(4 * np.pi * (phase - s["high"])), 0])
        pose.shift += ry(s["travel"]) @ np.array([0.012 * np.sin(2 * np.pi * phase), 0, 0])

    def clearance(self, phase):
        """Highest common pelvis level that keeps both ankles within reach."""
        pose, levels = Pose(self.rig), []
        self.pelvis(pose, phase)
        for side, offset in (("L", 0), ("R", 0.5)):
            bind = self.rig.bind
            length = sum(np.linalg.norm(bind[f"{a}.{side}"] - bind[f"{b}.{side}"])
                         for a, b in (("thigh", "calf"), ("calf", "foot"))) * REACH
            ankle, hip = self.foot(side, phase + offset)[0], pose.point(f"thigh.{side}")
            flat = np.hypot(ankle[0] - hip[0], ankle[2] - hip[2])
            levels.append(ankle[1] + np.sqrt(length ** 2 - flat ** 2) - hip[1])
        return min(levels) - self.s["drop"]

    def pose(self, phase):
        s, pose = self.s, Pose(self.rig)
        self.pelvis(pose, phase)
        c = np.cos(2 * np.pi * phase)
        for side, offset in (("L", 0), ("R", 0.5)):
            ankle, pitch, toes = self.foot(side, phase + offset)
            pole = ry((s["hips"] + s["feet"]) / 2) @ np.array([0, 0, 1.0])
            pose.limb(f"thigh.{side}", f"calf.{side}", f"foot.{side}", ankle, pole)
            pose.set_world(f"foot.{side}", ry(s["feet"]) @ rx(pitch))
            pose.delta[f"toes.{side}"] = rx(toes)
        chest = ry(s["yaw"] * 0.8 * c + s["hips"] * 0.10) @ rx(s["lean"])
        pose.delta["spine"] = partial(pose.world_delta("pelvis").T @ chest, 0.5)
        pose.set_world("chest", chest)
        look_ahead(pose, rx(s["lean"] * 0.25) @ ry(s["yaw"] * 0.15 * c))
        lag = np.cos(2 * np.pi * (phase - 0.04))
        arms(pose, s["arm_bias"] - s["arm"] * lag, s["arm_bias"] + s["arm"] * lag,
             s["flex"] - s["flex_swing"] * lag, s["flex"] + s["flex_swing"] * lag, s["open_"])
        for side in "LR":
            curl(pose, side, s["curl"])
        tail(pose, phase, s["tail"])
        # Turned hips would swing the tail through an arm, so keep it behind her.
        pose.delta["tail.01"] = ry(-0.85 * s["hips"]) @ pose.delta["tail.01"]
        return pose


def reverse(gait):
    return lambda phase: gait.pose(gait.s["stance"] - phase)


# Standing, waving and sitting --------------------------------------------

def idle(rig, phase):
    pose = Pose(rig)
    breath, sway = np.sin(2 * np.pi * phase), np.sin(2 * np.pi * phase + 0.8)
    pose.shift = np.array([0.006 * sway, -0.006 + 0.0015 * breath, 0])
    pose.delta["pelvis"] = rz(0.5 * sway)
    pose.delta["spine"] = rx(-0.4 * breath) @ rz(-0.4 * sway)
    pose.delta["chest"] = rx(-0.9 * breath)
    look_ahead(pose, ry(0.8 * sway) @ rx(0.5 * breath))
    arms(pose, 1 + 0.5 * breath, 1 + 0.5 * breath, 7 + breath, 7 + breath, 2.5 + 0.4 * breath)
    for side in "LR":
        curl(pose, side, 5)
        pose.limb(f"thigh.{side}", f"calf.{side}", f"foot.{side}", rig.bind[f"foot.{side}"], np.array([0, 0, 1.0]))
        pose.set_world(f"foot.{side}", np.eye(3))
    tail(pose, phase, 5)
    return pose


# Turning in place ----------------------------------------------------------

# Total keys, then swings as (leading foot?, foot yaw after the step, first key, last key).
# The foot on the turning side opens first, so the feet never cross.
TURNS = {
    20: (26, [(True, 20, 3, 12), (False, 20, 14, 23)]),
    45: (30, [(True, 45, 3, 13), (False, 45, 15, 26)]),
    90: (41, [(True, 70, 3, 14), (False, 90, 16, 28), (True, 90, 30, 38)]),
    180: (67, [(True, 70, 3, 14), (False, 95, 16, 28), (True, 165, 30, 42), (False, 180, 44, 55), (True, 180, 57, 64)]),
}


class Turn:
    """Step around a fixed root. Yaw is positive to her right, as in Lumen.

    Feet are placed in the world; the root yaw is then removed from the pose, so
    a foot stays planted only when the game applies exactly this root curve.
    """

    def __init__(self, rig, angle, sign):
        self.rig, self.angle, self.sign = rig, angle, sign
        self.keys, swings = TURNS[angle]
        lead, trail = ("R", "L") if sign > 0 else ("L", "R")
        self.steps = {"L": [], "R": []}
        for leading, yaw, start, stop in swings:
            steps = self.steps[lead if leading else trail]
            steps.append((steps[-1][1] if steps else 0, yaw, start, stop))

    def foot_yaw(self, side, key):
        """Return (unsigned yaw, swing progress), with no progress while planted."""
        yaw = 0
        for before, after, start, stop in self.steps[side]:
            if start < key < stop:
                u = (key - start) / (stop - start)
                return before + (after - before) * ease(u), u
            if key >= stop:
                yaw = after
        return yaw, None

    def root(self, key):
        """Unsigned root yaw: the mean of the feet, softened between steps."""
        feet = (self.foot_yaw("L", key)[0] + self.foot_yaw("R", key)[0]) / 2
        return 0.55 * feet + 0.45 * self.angle * ease(key / self.keys)

    def contacts(self):
        out = {}
        for side, steps in self.steps.items():
            edges = [0] + [k for s in steps for k in s[2:]] + [self.keys]
            out[side] = [[round(a / self.keys, 6), round(b / self.keys, 6)] for a, b in zip(edges[::2], edges[1::2])]
        return out

    def load(self, side, key):
        """How far the weight has left this foot, from just before to just after its swing."""
        total = 0
        for _, _, start, stop in self.steps[side]:
            u = np.clip((key - start + 3) / (stop - start + 6), 0, 1)
            total += np.sin(np.pi * u) ** 2
        return total

    def pose(self, key):
        rig, pose = self.rig, idle(self.rig, 0)
        yaw = self.root(key)
        remove = ry(self.sign * yaw)
        free = {side: self.load(side, key) for side in "LR"}
        ankles, turns = {}, {}
        for side in "LR":
            foot, u = self.foot_yaw(side, key)
            turn = ry(-self.sign * foot)
            ankle = turn @ rig.bind[f"foot.{side}"]
            pitch = 0
            if u is not None:
                ankle = ankle + [0, 0.045 * np.sin(np.pi * u) ** 2, 0]
                pitch = 16 * np.sin(np.pi * u) ** 2 * (1 - u)
            ankles[side], turns[side] = remove @ ankle, remove @ turn @ rx(pitch)
        # Lean over the standing foot and let the free hip drop a little.
        weight = 0.34 * (free["L"] * ankles["R"] + free["R"] * ankles["L"])
        pose.shift = pose.shift + [weight[0], -0.012 * (free["L"] + free["R"]), weight[2]]
        pose.delta["pelvis"] = pose.delta["pelvis"] @ rz(2.2 * (free["R"] - free["L"]))
        pose.delta["spine"] = pose.delta["spine"] @ rz(-1.8 * (free["R"] - free["L"]))
        # Arms and tail trail the turn, and rest on the first and last key.
        rate = (self.root(key + 1) - self.root(key - 1)) / 2 if 0 < key < self.keys else 0
        lag = self.sign * min(rate, 6)
        for side in "LR":
            pose.delta[f"upper.{side}"] = ry(1.5 * lag) @ rz((1 if side == "L" else -1) * abs(lag)) @ pose.delta[f"upper.{side}"]
        pose.delta["tail.01"] = ry(1.6 * lag) @ pose.delta["tail.01"]
        look_ahead(pose, idle(rig, 0).world_delta("head"))
        for side in "LR":
            ahead = turns[side] @ np.array([0, 0, 1.0]) + [0, 0, 1.0]
            pose.limb(f"thigh.{side}", f"calf.{side}", f"foot.{side}", ankles[side], ahead)
            pose.set_world(f"foot.{side}", turns[side])
        return pose


SEAT_OFFSET = 0.36  # The seated root sits this far behind the standing root
KNEES_SEATED = np.array([0.10, 1.0, 0.6])


def seated_foot(rig, side):
    return rig.bind[f"foot.{side}"] + [0, 0, SEAT_OFFSET]


def sit(rig, phase):
    pose = Pose(rig)
    breath = np.sin(2 * np.pi * phase)
    pose.shift = np.array([0, 0.575 - rig.bind["pelvis"][1], 0])
    pose.delta["pelvis"] = rx(-6)
    pose.delta["spine"] = rx(4 - 0.4 * breath)
    pose.delta["chest"] = rx(3 - 0.8 * breath)
    look_ahead(pose, rx(0.4 * breath))
    for side, sign in (("L", 1), ("R", -1)):
        pose.limb(f"thigh.{side}", f"calf.{side}", f"foot.{side}", seated_foot(rig, side), KNEES_SEATED * [sign, 1, 1])
        pose.set_world(f"foot.{side}", np.eye(3))
        wrist = np.array([sign * 0.125, 0.672, 0.205])
        pose.limb(f"upper.{side}", f"fore.{side}", f"hand.{side}", wrist, np.array([sign * 0.55, -0.4, -1.0]))
        flat = rz(sign * 80) @ rx(-84)
        pose.set_world(f"hand.{side}", flat)
        curl(pose, side, 6)
    tail(pose, phase, 3, -7)
    return pose


def seating(rig, down, lean):
    """Blend from standing (0) to seated (1) around the seat, feet planted."""
    stand, seat, pose = idle(rig, 0), sit(rig, 0), Pose(rig)
    settle = ease(down)
    for name in rig.names:
        a, b = (quaternion(p.delta.get(name, np.eye(3))) for p in (stand, seat))
        pose.delta[name] = matrix(slerp(a, b, settle))
    # The hips travel back before they drop, and the trunk leans to balance.
    back = ease(down * 1.15)
    start, stop = stand.shift + [0, 0, SEAT_OFFSET], seat.shift
    pose.shift = start + (stop - start) * [settle, settle, back]
    bow = lean * np.sin(np.pi * settle)
    pose.delta["pelvis"] = pose.delta["pelvis"] @ rx(0.5 * bow)
    pose.delta["spine"] = pose.delta["spine"] @ rx(0.3 * bow)
    pose.delta["chest"] = pose.delta["chest"] @ rx(0.2 * bow)
    for name in ("neck", "head"):
        pose.delta[name] = pose.delta[name] @ rx(-0.35 * bow)
    for side, sign in (("L", 1), ("R", -1)):
        # Swing the hands forward and out so they clear the thighs.
        pose.delta[f"upper.{side}"] = rx(-0.7 * bow) @ rz(sign * 0.25 * bow) @ pose.delta[f"upper.{side}"]
        pole = np.array([0, 0, 1.0]) * (1 - settle) + KNEES_SEATED * [sign, 1, 1] * settle
        pose.limb(f"thigh.{side}", f"calf.{side}", f"foot.{side}", seated_foot(rig, side), pole)
        pose.set_world(f"foot.{side}", np.eye(3))
    return pose


WAVE_JOINTS = ["spine", "chest", "clavicle.R", "upper.R", "fore.R", "hand.R"] + [
    f"{f}.{k}.R" for f in FINGERS + ("thumb",) for k in (1, 2, 3)]


def wave(rig, seconds, length):
    """Raise, wag and lower the right arm through poses of the authored clip."""
    base = idle(rig, 0).locals()
    keys = []
    for number in (25, 35):
        pose = rig.glb.sample(rig.glb.json["animations"][0]["name"], number / 24)[0]
        keys.append({n: pose[rig.node[n]][1] for n in WAVE_JOINTS})
    up = ease(seconds / 0.5) * ease((length - seconds) / 0.6)
    out = {}
    for n in WAVE_JOINTS[2:]:
        out[n] = slerp(base[n], keys[0][n], up / 0.5) if up < 0.5 else slerp(keys[0][n], keys[1][n], (up - 0.5) / 0.5)
    level = ease((seconds - 0.35) / 0.3) * ease((length - 0.45 - seconds) / 0.3)
    wag = np.sin(2 * np.pi * 2.1 * (seconds - 0.45)) * level
    late = np.sin(2 * np.pi * 2.1 * (seconds - 0.51)) * level
    lean = Pose(rig)
    for name, angle in (("spine", -1.0 * up), ("chest", -1.5 * up)):
        lean.delta[name] = rz(angle)
    lean = lean.locals()
    for n in ("spine", "chest"):
        out[n] = slerp(base[n], lean[n], up)
    # The palm faces forward here, so the wag turns about the hand's palm axis.
    out["fore.R"] = quaternion(matrix(out["fore.R"]) @ rz(15 * wag))
    palm = np.array([0, 0, 1.0])
    out["hand.R"] = quaternion(matrix(out["hand.R"]) @ axis_angle(palm, 9 * late))
    return out
