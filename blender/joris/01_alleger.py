"""Étape 1 : importe la tête générée par l'IA, l'allège pour le web et exporte un .glb léger.

Usage (en ligne de commande, sans ouvrir Blender) :
  blender --background --factory-startup --python 01_alleger.py -- <entrée.glb> <sortie.glb> [triangles_cible] [taille_texture]
"""
import sys
import bpy

args = sys.argv[sys.argv.index("--") + 1:]
src, dst = args[0], args[1]
target_tris = int(args[2]) if len(args) > 2 else 150_000
max_tex = int(args[3]) if len(args) > 3 else 2048

bpy.ops.wm.read_factory_settings(use_empty=True)
bpy.ops.import_scene.gltf(filepath=src)

meshes = [o for o in bpy.context.scene.objects if o.type == "MESH"]
assert len(meshes) == 1, f"Un seul maillage attendu, trouvé {len(meshes)}"
obj = meshes[0]
obj.name = "joris"
obj.data.name = "joris"

# Le glTF découpe le maillage le long des coutures de texture : on ressoude d'abord
# (distance très fine, sinon on crée des arêtes non manifold), sinon l'allègement ouvre des fentes.
import bmesh
bm = bmesh.new(); bm.from_mesh(obj.data)
bmesh.ops.remove_doubles(bm, verts=bm.verts, dist=1e-6)
print("arêtes ouvertes après soudure :", sum(1 for e in bm.edges if e.is_boundary))
bm.to_mesh(obj.data); bm.free(); obj.data.update()

def tri_count(o):
    return sum(len(p.vertices) - 2 for p in o.data.polygons)

before = tri_count(obj)

# Simplification (collapse) en gardant les UV pour que les textures restent en place
ratio = min(1.0, target_tris / before)
mod = obj.modifiers.new("alleger", "DECIMATE")
mod.decimate_type = "COLLAPSE"
mod.ratio = ratio
mod.use_collapse_triangulate = True
bpy.context.view_layer.objects.active = obj
bpy.ops.object.modifier_apply(modifier=mod.name)
after = tri_count(obj)

# Pâte à modeler : pas de métal
for slot in obj.material_slots:
    mat = slot.material
    if not mat or not mat.use_nodes:
        continue
    for node in mat.node_tree.nodes:
        if node.type == "BSDF_PRINCIPLED":
            metal = node.inputs["Metallic"]
            for link in list(metal.links):
                mat.node_tree.links.remove(link)
            metal.default_value = 0.0

# Textures réduites
tex_info = []
for img in bpy.data.images:
    w, h = img.size
    if max(w, h) > max_tex:
        s = max_tex / max(w, h)
        img.scale(int(w * s), int(h * s))
    tex_info.append(f"{img.name}: {w}x{h} -> {img.size[0]}x{img.size[1]}")

dims = obj.dimensions
bpy.ops.export_scene.gltf(
    filepath=dst,
    export_format="GLB",
    export_image_format="JPEG",
    export_jpeg_quality=85,
    export_draco_mesh_compression_enable=True,
    export_draco_mesh_compression_level=6,
    export_apply=True,
)

print("=== RÉSULTAT ===")
print(f"triangles : {before} -> {after} (ratio {ratio:.4f})")
print(f"dimensions : {dims.x:.3f} x {dims.y:.3f} x {dims.z:.3f}")
for t in tex_info:
    print("texture", t)
print("export :", dst)
