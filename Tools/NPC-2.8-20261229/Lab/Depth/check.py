import bpy, sys
print('Blender',bpy.app.version, bpy.app.tempdir)
print('Renderer', bpy.context.scene.render.engine)
print('Raw use autoexec', bpy.context.preferences.filepaths.use_scripts_auto_execute)
print('GLB', 'export_scene' in dir(bpy.ops), bpy.ops.export_scene.gltf.get_rna_type().properties.keys())
print('Workbench studio lights', [l.name for l in bpy.context.preferences.studio_lights if l.type=='STUDIO'])
print('Color management',bpy.context.scene.view_settings.view_transform)
