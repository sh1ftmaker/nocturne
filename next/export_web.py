import bpy as b,os
for obj in b.context.scene.objects:
 obj.select_set(obj.visible_get() and obj.type in {'MESH','FONT'})
b.ops.export_scene.gltf(filepath=os.path.abspath('site/eclipse.glb'),use_selection=True,export_apply=True,export_yup=True,export_texcoords=False,export_extras=False)
import gzip, pathlib
model=pathlib.Path('site/eclipse.glb')
model.with_suffix('.bin').write_bytes(gzip.compress(model.read_bytes(),compresslevel=6,mtime=0))
model.unlink()
