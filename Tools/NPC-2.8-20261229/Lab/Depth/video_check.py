import bpy
s=bpy.context.scene
print('RenderSettings', [p for p in s.render.bl_rna.properties.keys() if 'ffmpeg' in p or 'video' in p or 'media' in p or 'fps' in p])
print('ImageSettings',s.render.image_settings.bl_rna.properties.keys())
if hasattr(s.render.image_settings,'media_type'):s.render.image_settings.media_type='VIDEO'
print('file format',s.render.image_settings.file_format)
if hasattr(s.render,'ffmpeg'):print('ffmpeg',s.render.ffmpeg.bl_rna.properties.keys())
print('GLB modifiers',bpy.ops.export_scene.gltf.get_rna_type().properties['export_animation_mode'].enum_items.keys())
