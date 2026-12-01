"""Reconstruit caméra + stickers puis exporte me.glb (utilisable sans interface).

blender -b blender/joris/joris.blend --python blender/joris/04_rebuild_export.py
"""
import os
import bpy

HERE = os.path.dirname(bpy.data.filepath)   # dossier de joris.blend (marche aussi via le MCP)
ROOT = os.path.abspath(os.path.join(HERE, "..", ".."))
for script in ("02_camera.py", "03_stickers.py"):
    exec(open(os.path.join(HERE, script), encoding="utf-8").read())

bpy.ops.wm.save_mainfile()
out = os.path.join(ROOT, "web", "public", "models", "me.glb")
bpy.ops.object.select_all(action="DESELECT")
bpy.ops.export_scene.gltf(
    filepath=out, export_format="GLB", export_image_format="JPEG", export_jpeg_quality=85,
    export_draco_mesh_compression_enable=True, export_draco_mesh_compression_level=6, export_apply=True,
    export_cameras=True, export_animations=True, export_animation_mode="ACTIONS", export_force_sampling=True)
print("EXPORT OK", out, os.path.getsize(out))
