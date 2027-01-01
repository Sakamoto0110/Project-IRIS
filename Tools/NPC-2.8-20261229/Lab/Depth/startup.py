"""Leave a clean, ready-to-pose Layout workspace and an internal guide."""
from geometry import *
from mathutils import Quaternion

GUIDE="""IRIS · DEPTH STUDY
Source   A09, enlarged 2× with Real-ESRGAN TTA before rigging
Scale    1 source pixel = 1.25 mm. +Z is up. Iris faces −Y.
Scope    Body depth, rear silhouette, hair and unseen joint surfaces are inferred.
         This is an authored 3D interpretation of a frontal drawing.

Open Iris-pose.blend to start unkeyed. Iris-depth.blend contains the 292-frame demo.
Space starts the demo. Timeline markers identify the gestures.
F12 renders the pose with native cel materials and Freestyle outlines.
The solid viewport previews geometry and joints under neutral lighting.
No auto-run Python, add-on, external image or network access is required.

In front view, select a slider diamond. Press G, X and drag right or left.
The sliders add to the current values on the bone and work over existing animation.
Alt+G resets a selected slider. Hide 08 · Front sliders to declutter the view.

In Pose Mode, select a sphere and press G to move it, or R to rotate the hand or shoe.
The diamonds guide the corresponding elbow and knee. Use a side view for depth.
Mint controls are Iris' anatomical left. Apricot controls are her right.
Ctrl+Tab toggles Pose Mode. Numpad 1 is front. Numpad 3 is side.
On the selected bone, open Bone Properties > Custom Properties.

IK.Hand.R / IK.Hand.L
  Grip   0 opens all fingers. 1 closes the hand.
  Index, Middle, Ring, Little, Thumb   Signed trims, added to Grip then limited.
  Fan    Signed finger spread in an open hand.
  Point  Choose Grip 1, Index −1, Thumb −0.25.
  V sign Choose Grip 1, Index −1, Middle −1, Fan 1.

IK.Hand.* / IK.Foot.*
  Lock angle controls target-space orientation.
  IK 0 releases the chain to FK. Show the 05 · FK limbs bone collection.

FACE   Smiley beside the head. Blink.L and Blink.R, individual brow height,
       Tense, Smile, Frown, Open and Round control sculpted blend shapes.
Gaze   Crosshair between the eyes. G in front view directs the pupils.
Body   Pelvis moves the hips over planted feet. Rotate spine, chest, neck and head.
Tail   Nine local links. The ears rotate individually.

Native volume-preserving skin and linear GLB skin can differ around bends.
There is no automatic collision response. Inspect custom poses from multiple angles.
The 2D A09 rig remains the reference for exact frontal illustration fidelity.
"""

def prepare(scene,rig):
    if bpy.context.mode!='OBJECT':bpy.ops.object.mode_set(mode='OBJECT')
    bpy.ops.object.select_all(action='DESELECT')
    rig.select_set(True)
    bpy.context.view_layer.objects.active=rig
    bpy.ops.object.mode_set(mode='POSE')
    for b in rig.pose.bones:
        b.select=False
        if b.custom_shape:b.custom_shape_wire_width=1.35
    rig.data.bones.active=rig.data.bones['IK.Hand.R']
    rig.pose.bones['IK.Hand.R'].select=True
    text=bpy.data.texts.get('START HERE • Iris') or bpy.data.texts.new('START HERE • Iris')
    text.clear();text.write(GUIDE);text.use_fake_user=True
    for screen in bpy.data.screens:
        for a in screen.areas:
            space=a.spaces.active
            if a.type=='VIEW_3D':
                space.clip_start=.01;space.clip_end=150
                space.region_3d.view_location=world((513,768,0))
                space.region_3d.view_rotation=Quaternion((1,0,0),PI/2)
                space.region_3d.view_perspective='ORTHO'
                space.region_3d.view_distance=2.24
                space.shading.type='SOLID';space.shading.light='STUDIO'
                space.shading.studio_light='paint.sl'
                space.shading.color_type='MATERIAL';space.shading.show_specular_highlight=False
                space.shading.show_cavity=True;space.shading.cavity_type='WORLD'
                space.shading.cavity_ridge_factor=.15;space.shading.cavity_valley_factor=.61
                space.shading.background_type='VIEWPORT';space.shading.background_color=(.037,.055,.06)
                space.overlay.show_relationship_lines=False;space.overlay.show_cursor=False
                space.overlay.show_floor=False;space.overlay.show_ortho_grid=False
                space.overlay.show_axis_x=False;space.overlay.show_axis_y=False;space.overlay.show_axis_z=False
                space.overlay.show_extras=False;space.overlay.show_text=True
                space.show_object_viewport_camera=False;space.show_object_viewport_light=False
            elif a.type=='TEXT_EDITOR':space.text=text
            elif a.type=='PROPERTIES' and screen.name=='Layout':
                try:space.context='BONE'
                except (ValueError,TypeError):pass
    rig.data.collections['08 · Front sliders'].is_visible=not bool(rig.animation_data and rig.animation_data.action)
    scene.camera.data.passepartout_alpha=.84
    scene.render.filepath='//renders/frame-'
    scene.tool_settings.use_keyframe_insert_auto=False
    scene.tool_settings.transform_pivot_point='INDIVIDUAL_ORIGINS'
    scene.frame_set(1)
    bpy.context.view_layer.update()
