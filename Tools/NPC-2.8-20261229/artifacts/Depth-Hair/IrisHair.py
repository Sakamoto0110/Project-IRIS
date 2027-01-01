"""Iris · Blender hair motion.

Run this text once (Alt+P inside the Text Editor) on Iris-pose.blend.
The Iris panel is in the 3D View sidebar. Stop restores hand-edited rotations.
The public bake(scene, rig) entry adds keys to a new motion build only.
"""
import math
import re
import time
import bpy
from mathutils import Vector, Quaternion

bl_info = {
    "name": "Iris • Cabelo solto",
    "version": (1, 0, 0),
    "blender": (5, 3, 0),
    "category": "Animation",
    "location": "3D View > Sidebar > Iris",
    "description": "Movimento local das mechas durante a edição e a reprodução",
}

_ZERO = Vector((0.0, 0.0, 0.0))
_DOWN = Vector((0.0, 0.0, -9.81))
_NAMESPACE = "Iris.A09.hair.controller.1"
_PATTERN = re.compile(r"^Hair\.(\d+)\.A$")


def hair_names(rig):
    pairs = []
    for b in rig.data.bones:
        match = _PATTERN.fullmatch(b.name)
        if match and rig.data.bones.get(b.name[:-1] + "B"):
            pairs.append((int(match[1]), b.name, b.name[:-1] + "B"))
    return sorted(pairs)


def compatible(rig):
    return (rig is not None and rig.type == 'ARMATURE' and
            rig.data.bones.get('head') is not None and
            rig.data.bones.get('Hair.01.A') is not None)


def _bound(v, size):
    if v.length_squared > size * size:
        return v.normalized() * size
    return v


class Link:
    """Spring displacement in the head's neutral metric coordinate frame.

    Each link follows a slightly different frequency. Motion comes from actual
    acceleration of the rotated anchor, not from a repeating head animation.
    """
    def __init__(self, rig, name, section, distal, center):
        bone = rig.data.bones[name]
        self.name = name
        self.end = bone.tail_local.copy()
        self.axis = (self.end - bone.head_local).normalized()
        self.length = max(0.001, bone.length)
        self.inv = bone.matrix_local.to_quaternion().inverted()
        outward = self.end - center
        outward.z = 0
        outward.y *= .89
        self.radial = (outward - self.axis * outward.dot(self.axis)).normalized()
        fringe = 18 <= section <= 20
        temple = section in (16, 17)
        loose = section in (21, 22)
        section_rate = 1.17 if fringe else (1.06 if temple else (.90 if loose else 1.0))
        self.phase = section * 2.39996 + (.25 if distal else 0)
        self.frequency = (19.4 if distal else 26.2) * section_rate * (1 + .052 * math.sin(self.phase))
        self.factor = (.69 if distal else .54) * (.75 if fringe else (1.13 if loose else 1.0))
        # One-sided contact envelope, measured from the authored rest strand.
        # The face, inner locks and fringe tolerate less inward motion.
        self.clearance = (.00075 if fringe else .00115 if section in (12, 13, 16, 17)
                          else .0037 if loose else .00205) * (1.12 if distal else .82)
        self.max_angle = math.radians((13.0 if distal else 8.5) *
                                      (.66 if fringe else .79 if temple else 1.18 if loose else 1.0))
        self.omega = self.frequency
        self.reset()

    def reset(self, matrix=None):
        self.anchor = matrix @ self.end if matrix is not None else None
        self.raw = _ZERO.copy()
        self.speed = _ZERO.copy()
        self.offset = _ZERO.copy()

    def integrate(self, transform, inv, gravity, wind, delta, count, strength, drag):
        p = transform @ self.end
        if self.anchor is None:
            self.anchor = p.copy()
        velocity = (p - self.anchor) / delta
        self.anchor = p
        # Short one-pole filtering reduces frame-quantization kicks. A separate
        # bound handles large edit jumps and reversed playback.
        accel = _bound((velocity - self.raw) / (delta + .024), 29.)
        self.raw = self.raw.lerp(velocity, delta / (delta + .024))
        force = (gravity - inv @ accel + wind) * (strength * self.factor)
        axis = self.axis
        normal = self.radial
        force -= axis * axis.dot(force)
        # The links push out slightly while sweeping around the cranium.
        tangential = force - normal * normal.dot(force)
        force += normal * min(2.15, .014 * tangential.length_squared)
        dt = delta / count
        w = self.frequency
        spring, damper = w * w, drag * w * 2.
        limit = math.tan(self.max_angle) * self.length
        floor = -self.clearance
        v = self.speed
        x = self.offset
        for _ in range(count):
            v += (force - spring * x - damper * v) * dt
            x += v * dt
            # The root is locked by hierarchy. Preserve both physical link
            # lengths by converting the tangent offsets to rotations only.
            depth = x.dot(normal)
            if depth < floor:
                x += normal * (floor - depth)
                v -= normal * min(0., v.dot(normal))
            if x.length_squared > limit * limit:
                outward = x.normalized()
                v -= outward * max(0., v.dot(outward))
                x = outward * limit
        self.speed = v
        self.offset = x
        if x.length_squared < 1.e-14:
            return Quaternion()
        # Convert shortest-arc swing to the actual bone's arbitrarily rolled
        # rest frame. No twist is induced around the strand.
        local = self.inv @ x
        norm = math.sqrt(self.length * self.length + local.x**2 + local.z**2)
        return Quaternion((norm + self.length, local.z, 0., -local.x)).normalized()


class Dynamics:
    """Client code may drive either an editable rig or a sampled animation."""
    def __init__(self, rig):
        head = rig.data.bones['head']
        self.rest_inverse = head.matrix_local.inverted()
        self.pivot = head.head_local.lerp(head.tail_local, .5)
        pairs = hair_names(rig)
        if not pairs:
            raise ValueError("No Iris hair chains found")
        self.links = [Link(rig, key, number, i == 1, self.pivot)
                      for number, a, b in pairs for i, key in enumerate((a, b))]
        self.names = [part.name for part in self.links]
        self.previous = None
        self.now = 0.
        self.integrations = 0
        self.sleeping = False
        self.quiet = 0.

    def transform(self, rig):
        return rig.matrix_world @ rig.pose.bones['head'].matrix @ self.rest_inverse

    def step(self, transform, dt, strength=1.0, damping=.53, air=0.0):
        dt = min(.10, max(dt, .001))
        self.now += dt
        # Substep by at most 1/120 s even when the viewport is slow.
        substeps = math.ceil(dt * 120. - 1.e-6)
        self.integrations += substeps
        q = transform.to_quaternion().normalized()
        inv = q.inverted()
        gravity = (inv @ _DOWN - _DOWN) * .75
        wind = _ZERO
        if air:
            wave = 2.75 * air * (math.sin(self.now * 3.32) + .48 * math.sin(self.now * 5.31 + .53))
            wind = inv @ Vector((wave, -1.6 * air, .21 * wave))
        result = [part.integrate(transform, inv, gravity, wind, dt, substeps, strength, damping)
                  for part in self.links]
        self.previous = transform.copy()
        return result


def bake(scene, rig):
    """Preserve an animated body and key only the new hair rotations.

    Caller owns the Blender scene. This function saves no files, registers no
    handlers, changes no user preferences and never replaces the active action.
    """
    if not rig.animation_data or not rig.animation_data.action:
        raise ValueError("Bake requires the new animated rig with an active action")
    action = rig.animation_data.action
    initial = scene.frame_current
    dt = scene.render.fps_base / scene.render.fps
    solver = Dynamics(rig)
    start, end = scene.frame_start, scene.frame_end
    track = []
    peak = 0.
    identity = Quaternion()
    then = time.perf_counter()
    try:
        for frame in range(start, end + 1):
            scene.frame_set(frame)
            sample = solver.step(solver.transform(rig), dt)
            # The original study ends in the starting neutral pose.
            fade = min(1., (end - frame) / 5., (frame - start) / 3.)
            fade = fade * fade * (3 - 2 * fade)
            if fade < 1.:
                sample = [identity.slerp(v, fade) for v in sample]
            peak = max(peak, max(v.angle for v in sample))
            track.append(sample)
        # Store all keys on the same action. No frame evaluations are needed
        # while inserting this series of independently computed samples.
        for i, name in enumerate(solver.names):
            bone = rig.pose.bones[name]
            assert bone.rotation_mode == 'QUATERNION', name
            for frame, sample in enumerate(track, start):
                bone.rotation_quaternion = sample[i]
                if not bone.keyframe_insert('rotation_quaternion', frame=frame, group=name):
                    raise RuntimeError("Hair key insertion failed on " + name)
        for layer in action.layers:
            for strip in layer.strips:
                for bag in strip.channelbags:
                    for fc in bag.fcurves:
                        if not fc.data_path.startswith('pose.bones["Hair.'):
                            continue
                        for key in fc.keyframe_points:
                            key.interpolation = 'LINEAR'
                        fc.update()
    finally:
        scene.frame_set(initial)
    if rig.animation_data.action != action:
        raise RuntimeError("Body action changed during hair bake")
    summary = dict(links=len(solver.links), frames=len(track), peakAngleDegrees=math.degrees(peak),
                   seconds=round(time.perf_counter()-then, 4), steps=solver.integrations)
    print("Iris hair bake:", summary, flush=True)
    return summary

# Everything below is optional. A baked file and the exported GLB never need
# script execution. The live controller is active only on explicit launch.
def has_hair_keys(rig):
    animation = rig.animation_data
    if not animation:
        return False
    action = animation.action
    if not action:
        return False
    return any(fc.data_path.startswith('pose.bones["Hair.')
               for layer in action.layers for strip in layer.strips
               for bag in strip.channelbags for fc in bag.fcurves)


def _find(context):
    if compatible(context.active_object):
        return context.active_object
    return next((ob for ob in context.scene.objects if compatible(ob)), None)


def _redraw(context):
    if context.screen:
        for area in context.screen.areas:
            if area.type == 'VIEW_3D':
                area.tag_redraw()


def _settings(context):
    wm = context.window_manager
    return wm.iris_a09_looseness, wm.iris_a09_damping, wm.iris_a09_air


class Live:
    """One local session. No network, file writes or saved preference changes."""
    def __init__(self):
        self.name = None
        self.timer = self.tick
        self.solver = None
        self.note = ""
        self.origin = {}
        self.idle = 0.
        self.config = None
        self.count = 0

    def start(self, rig):
        if self.name:
            self.stop()
        if not compatible(rig):
            raise ValueError("Abra o arquivo Iris-pose.blend desta versão.")
        if rig.mode not in {'POSE', 'OBJECT'}:
            raise ValueError("Volte ao modo Pose ou Objeto.")
        if has_hair_keys(rig):
            raise ValueError("O movimento já está gravado. Para editar ao vivo, abra Iris-pose.blend.")
        solver = Dynamics(rig)
        bones = rig.pose.bones
        if any(bones[k].rotation_mode != 'QUATERNION' for k in solver.names):
            raise ValueError("As mechas precisam usar rotação por quatérnios.")
        self.origin = {key: bones[key].rotation_quaternion.copy() for key in solver.names}
        self.solver = solver
        self.name = rig.name
        self.count = 0
        self.idle = 0.
        self.config = None
        self.note = ""
        self.last = time.perf_counter()
        self.last_action_check = self.last
        self.apply(rig, solver.transform(rig), 1/60, _settings(bpy.context))
        if not bpy.app.timers.is_registered(self.timer):
            bpy.app.timers.register(self.timer, first_interval=1/60, persistent=False)
        _redraw(bpy.context)

    def apply(self, rig, matrix, dt, config):
        solver = self.solver
        resting = (self.config == config and solver.previous is not None and
                   matrix == solver.previous and config[2] == 0.)
        if resting and self.idle > .3:
            return False
        if not resting:
            self.idle = 0.
        self.config = config
        result = solver.step(matrix, dt, *config)
        self.count += 1
        largest = 0.
        bones = rig.pose.bones
        for key, delta in zip(solver.names, result):
            q = self.origin[key] @ delta
            p = bones[key]
            old = p.rotation_quaternion
            # Quaternion component deltas remain accurate near identity, unlike
            # angles obtained by acos in a single-precision math library.
            distance = sum((a-b)*(a-b) for a,b in zip(q, old))
            largest = max(distance, largest)
            if distance > 1.e-12:
                p.rotation_quaternion = q
        if largest < 3.e-10 and resting:
            self.idle += dt
        else:
            self.idle = 0.
        return largest > 1.e-12

    def stop(self, restore=True, from_tick=False):
        if not from_tick and bpy.app.timers.is_registered(self.timer):
            bpy.app.timers.unregister(self.timer)
        rig = bpy.data.objects.get(self.name) if self.name else None
        if restore and rig and compatible(rig) and rig.mode in {'POSE','OBJECT'}:
            for name, rot in self.origin.items():
                bone = rig.pose.bones.get(name)
                if bone:
                    bone.rotation_quaternion = rot
        self.name = None
        self.origin.clear()
        self.solver = None

    def tick(self):
        if not self.name:
            return None
        try:
            context = bpy.context
            now = time.perf_counter()
            dt = now - self.last
            self.last = now
            if bpy.app.is_job_running('RENDER') or context.scene is None:
                return .08
            rig = context.scene.objects.get(self.name)
            if not compatible(rig):
                self.stop(False, True)
                return None
            if rig.mode not in {'POSE','OBJECT'}:
                return .08
            if now - self.last_action_check > .33:
                self.last_action_check = now
                if has_hair_keys(rig):
                    self.stop(False, True)
                    self.note = "Movimento gravado nas mechas."
                    _redraw(context)
                    return None
            dg = context.evaluated_depsgraph_get()
            matrix = self.solver.transform(rig.evaluated_get(dg))
            if self.apply(rig, matrix, dt, _settings(context)):
                _redraw(context)
            return 1/30 if self.idle > .3 else 1/60
        except (RuntimeError, ValueError, AttributeError, ReferenceError, KeyError, TypeError) as err:
            self.stop(False, True)
            self.note = "Reinicie o movimento após editar a estrutura."
            print("Iris hair paused:", str(err))
            return None


_live = Live()


class IRISA09_OT_start_bob(bpy.types.Operator):
    bl_idname = "iris_a09.start_bob"
    bl_label = "Ativar movimento"
    bl_description = "Simular o cabelo enquanto você edita o corpo ou a cabeça"

    def execute(self, context):
        try:
            _live.start(_find(context))
        except ValueError as err:
            self.report({'WARNING'}, str(err))
            return {'CANCELLED'}
        return {'FINISHED'}


class IRISA09_OT_stop_bob(bpy.types.Operator):
    bl_idname = "iris_a09.stop_bob"
    bl_label = "Parar"
    bl_description = "Parar e restaurar as mechas ou congelar a pose atual"
    freeze: bpy.props.BoolProperty(default=False, options={'SKIP_SAVE'})

    def execute(self, context):
        _live.stop(restore=not self.freeze)
        _live.note = "Pose das mechas preservada." if self.freeze else ""
        _redraw(context)
        return {'FINISHED'}


class IRISA09_PT_bob_panel(bpy.types.Panel):
    bl_space_type = "VIEW_3D"
    bl_region_type = "UI"
    bl_category = "Iris"
    bl_label = "Cabelo solto"

    @classmethod
    def poll(cls, context):
        return _find(context) is not None

    def draw(self, context):
        ui = self.layout
        wm = context.window_manager
        rig = _find(context)
        if has_hair_keys(rig):
            ui.label(text="Movimento gravado na animação.")
            ui.label(text="Para editar ao vivo, abra")
            ui.label(text="Iris-pose.blend.")
            return
        if _live.name:
            ui.label(text="Movimento ativo", icon='PLAY')
            ui.operator("iris_a09.stop_bob", text="Parar e restaurar", icon='LOOP_BACK').freeze = False
            ui.operator("iris_a09.stop_bob", text="Congelar nesta pose", icon='PAUSE').freeze = True
        else:
            ui.operator("iris_a09.start_bob", icon='PLAY')
            if _live.note:
                ui.label(text=_live.note)
        ui.separator()
        for prop in _PROPS:
            ui.prop(wm, prop, slider=True)
        ui.separator()
        ui.label(text="Gire a cabeça ou mova o corpo.")
        ui.label(text="A brisa funciona em repouso.")


_TYPES = (IRISA09_OT_start_bob, IRISA09_OT_stop_bob, IRISA09_PT_bob_panel)
_PROPS = {
    'iris_a09_looseness': ('Soltura', 0., 1.8, 1., "Intensidade da reação ao movimento e à gravidade"),
    'iris_a09_damping': ('Amortecimento', .26, 1., .53, "Aumente para reduzir o balanço residual"),
    'iris_a09_air': ('Brisa', 0., 1.25, 0., "Brisa leve enquanto a cabeça estiver parada"),
}


def register():
    previous = bpy.app.driver_namespace.pop(_NAMESPACE, None)
    if previous:
        previous()
    for name, (label, low, high, init, description) in _PROPS.items():
        setattr(bpy.types.WindowManager, name,
                bpy.props.FloatProperty(name=label, description=description, min=low, max=high,
                                        default=init, options={'SKIP_SAVE'}, precision=2))
    for cls in _TYPES:
        bpy.utils.register_class(cls)
    session = _live
    classes = _TYPES
    props = tuple(_PROPS)

    def cleanup(*_):
        session.stop()
        for cls in reversed(classes):
            if cls.is_registered:
                bpy.utils.unregister_class(cls)
        for name in props:
            if hasattr(bpy.types.WindowManager, name):
                delattr(bpy.types.WindowManager, name)
        if cleanup in bpy.app.handlers.load_pre:
            bpy.app.handlers.load_pre.remove(cleanup)
        if bpy.app.driver_namespace.get(_NAMESPACE) is cleanup:
            bpy.app.driver_namespace.pop(_NAMESPACE, None)

    bpy.app.driver_namespace[_NAMESPACE] = cleanup
    bpy.app.handlers.load_pre.append(cleanup)


def unregister():
    cleanup = bpy.app.driver_namespace.pop(_NAMESPACE, None)
    if cleanup:
        cleanup()


if __name__ == '__main__':
    register()
    current_rig = _find(bpy.context)
    if current_rig and not has_hair_keys(current_rig):
        _live.start(current_rig)
    else:
        print("Open Iris-pose.blend to start live motion. A keyed file already includes baked motion.")
