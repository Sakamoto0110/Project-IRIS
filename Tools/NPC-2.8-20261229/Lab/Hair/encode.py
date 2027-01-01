"""Encode the two real 3D views as a single silent clip and re-open its header."""
from pathlib import Path
import bpy,sys,json
here=Path(__file__).resolve().parent
sys.path.insert(0,str(here.parent/'Depth'))
import movie
dest=here.parents[1]/'artifacts'/'Depth-Hair'
scene=bpy.context.scene
scene.render.resolution_x=1280
scene.render.resolution_y=720
scene.render.resolution_percentage=100
scene.view_settings.view_transform='Standard'
scene.frame_start=1;scene.frame_end=258
frames=[here/'tmp'/'reel'/f'{i:04d}.png' for i in range(258)]
assert all(src.is_file() for src in frames)
seq=scene.sequence_editor_create()
strip=seq.strips.new_image('Iris',str(frames[0]),channel=1,frame_start=1)
for source in frames[1:]:strip.elements.append(source.name)
strip.frame_final_duration=len(frames)
out=dest/'Iris-motion.mp4'
movie.encoder(scene,out)
scene.render.fps=30
bpy.ops.render.render(animation=True)
clip=bpy.data.movieclips.load(str(out))
check={'width':clip.size[0],'height':clip.size[1],'frames':clip.frame_duration,'fps':scene.render.fps,'seconds':clip.frame_duration/scene.render.fps,'source':'WebGL2 / 60 Hz solver / old and new geometry, shared camera and pose'}
assert tuple(clip.size)==(1280,720) and clip.frame_duration==258
print(check)
(dest/'movie.json').write_text(json.dumps(check,indent=2))
