import bpy
print('Active', [s for s in bpy.types.ArmatureBones.bl_rna.properties.keys() if 'active' in s], [s for s in bpy.types.Pose.bl_rna.properties.keys() if 'active' in s])
print('Pose',list(k for k in bpy.types.PoseBone.bl_rna.properties.keys() if 'select' in k or 'custom_shape' in k))
print('Bone',list(k for k in bpy.types.Bone.bl_rna.properties.keys() if 'select' in k))
print('Scene',bpy.context.screen,bpy.context.workspace)
print('Screen names',bpy.data.screens.keys())
for area in bpy.context.screen.areas:
    print(area.type,area.spaces.active)
    sp=area.spaces.active
    if area.type=='VIEW_3D':
        print('3D',sp.clip_start,sp.region_3d.view_location,sp.region_3d.view_distance)
        print('Attributes',list(k for k in sp.bl_rna.properties.keys() if 'show' in k or 'camera' in k))
