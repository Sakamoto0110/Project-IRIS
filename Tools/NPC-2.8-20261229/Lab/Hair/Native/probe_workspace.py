import bpy
from pathlib import Path
lab = Path(__file__).resolve().parent
src = lab.parents[2] / 'artifacts' / 'Depth-Hair'
bpy.ops.wm.open_mainfile(filepath=str(src / 'Iris-pose.blend'), load_ui=True, use_scripts=False)
print('WINS',bpy.context.workspace,bpy.context.window,bpy.context.screen)
print('WORKSPACES',list(bpy.data.workspaces.keys()))
screen=next(iter(bpy.data.workspaces['Scripting'].screens))
area=next(a for a in screen.areas if a.type=='TEXT_EDITOR')
region=next(r for r in area.regions if r.type=='WINDOW')
print('TARGETS',screen,area,region,area.spaces.active.text)
print('ACTIVE',bpy.context.view_layer.objects.active.name,bpy.context.mode)
print('HAIR OB',[(o.name,len(o.data.vertices)) for o in bpy.context.scene.objects if o.type=='MESH' and any(g.name.startswith('Hair.') for g in o.vertex_groups)][:15])
text = bpy.data.texts['IrisHair.py']
assert not text.use_module
assert area.spaces.active.text == text
assert text.as_string().strip() == (src/'IrisHair.py').read_text(encoding='utf8').strip()
with bpy.context.temp_override(screen=screen):
    area.type='VIEW_3D'
    area.type='TEXT_EDITOR'
region=next(r for r in area.regions if r.type=='WINDOW')
with bpy.context.temp_override(screen=screen), bpy.context.temp_override(area=area,region=region):
    print('OVERRIDE',bpy.context.screen,bpy.context.workspace,bpy.context.area,bpy.context.mode,bpy.context.space_data.text)
    print('RUN',bpy.ops.text.run_script())
    print('STARTED',bpy.app.driver_namespace.get('Iris.A09.hair.controller.1'))
    fn = bpy.app.driver_namespace['Iris.A09.hair.controller.1']
    print('LIVE',fn.__globals__['_live'].name)
    print('STOP',bpy.ops.iris_a09.stop_bob())
