import bpy,bmesh
for typ in [bpy.types.MeshPolygon,bpy.types.MeshEdge,bpy.types.Mesh,bpy.types.FreestyleLineSet]:
    print(typ.__name__,','.join(typ.bl_rna.properties.keys()))
bm=bmesh.new();print('bmface',dir(bm.faces.layers));bm.free()
m=bpy.data.objects['Cube'].data
print('before',[(x.name,x.data_type) for x in m.attributes])
bpy.ops.object.mode_set(mode='EDIT')
bpy.ops.mesh.select_all(action='SELECT')
bpy.ops.mesh.mark_freestyle_face(clear=False)
bpy.ops.object.mode_set(mode='OBJECT')
print('after',[(x.name,x.data_type) for x in m.attributes])
