"""Étape 3 : stickers-logos collés sur la tête (à lancer après 02_camera.py).

Chaque sticker = une grille subdivisée posée au point focus-k, plaquée sur la peau (shrinkwrap,
1,2 mm au-dessus), texture PNG à liseré blanc (logos/stickers/*.png), alpha découpé net.
Les PNG sont générés par web/public/_logos/sticker.html (Chrome headless).
À exécuter dans Blender : exec(open(r"...\\03_stickers.py", encoding="utf-8").read())
"""
import math
import os
import bpy
from mathutils import Vector, Matrix

DIR = os.path.abspath(os.path.join(os.path.dirname(bpy.data.filepath), "..", "..", "logos", "stickers"))
# (fichier, point focus ou position, largeur en m, inclinaison en degrés, surface)
STICKERS = [
    ("intermarche", "focus-1", 0.125, -10, "joris"),
    ("esd",         "focus-2", 0.080,   8, "joris"),
    ("idooall",     "focus-3", 0.105,  14, "joris"),
    ("wedooall",    "focus-4", 0.078,  -8, "joris"),
    ("sainleau",    "focus-5", 0.095, -2, "joris"),   # en travers de l'arête du nez, comme un pansement
    # logos secondaires (compétences), plus petits ; position = (azimut°, hauteur z) :
    # azimut 0 = face, +90 = côté +X, 180 = nuque. Le point est pris sur la peau par lancer de rayon.
    ("claude",      ( 45, 0.528), 0.050,  -9, "joris"),   # bas de joue +X, sous Intermarché, devant ESD (choix de Joris)
    ("photoshop",   ( 22, 0.762), 0.040,  11, "joris"),   # front, côté +X
    ("adobe",       ( 44, 0.738), 0.036,  -7, "joris"),   # haut de la tempe +X
    ("figma",       (-69, 0.630), 0.034,  10, "joris"),   # joue -X, entre Wedooall et l'oreille (à -96° : oreille, à -78° : favori)
    ("seo",         ( 42, 0.405), 0.074,  -6, "joris"),   # cou, côté +X (plus haut ou plus au centre : caché par la barbe)
    ("reseaux",     (-45, 0.515), 0.074,   7, "joris"),   # bas de joue -X, sous Wedooall (choix de Joris, 01/12)
    ("prestashop",  (-46, 0.630), 0.050,  -6, "joris"),   # joue -X, au-dessus de Wedooall (choix de Joris)
]
OFFSET = 0.0012

scene = bpy.context.scene
scene.frame_set(0)
rig = bpy.data.objects.get("tete")
joris = bpy.data.objects["joris"]

# nettoyage
for o in list(bpy.data.objects):
    if o.name.startswith("sticker_"):
        bpy.data.objects.remove(o, do_unlink=True)

def material(name):
    mname = "sticker_" + name
    m = bpy.data.materials.get(mname)
    if m:
        bpy.data.materials.remove(m)
    m = bpy.data.materials.new(mname)
    m.use_nodes = True
    nt = m.node_tree
    bsdf = next(n for n in nt.nodes if n.type == "BSDF_PRINCIPLED")
    tex = nt.nodes.new("ShaderNodeTexImage")
    img = bpy.data.images.load(os.path.join(DIR, name + ".png"), check_existing=True)
    img.reload()
    img.pack()
    tex.image = img
    tex.interpolation = "Linear"
    rnd = nt.nodes.new("ShaderNodeMath")
    rnd.operation = "ROUND"                      # = alpha découpé (alphaMode MASK dans le glTF)
    nt.links.new(tex.outputs["Color"], bsdf.inputs["Base Color"])
    nt.links.new(tex.outputs["Alpha"], rnd.inputs[0])
    nt.links.new(rnd.outputs[0], bsdf.inputs["Alpha"])
    bsdf.inputs["Roughness"].default_value = 0.45   # vinyle légèrement satiné
    bsdf.inputs["Metallic"].default_value = 0.0
    try:
        m.surface_render_method = "DITHERED"
    except Exception:
        pass
    try:
        m.blend_method = "CLIP"
    except Exception:
        pass
    return m, img

def surface_point(target_obj, p):
    dg = bpy.context.evaluated_depsgraph_get()
    mi = target_obj.matrix_world.inverted()
    ok, loc, nrm, _ = target_obj.evaluated_get(dg).closest_point_on_mesh(mi @ p)
    mw = target_obj.matrix_world
    return mw @ loc, (mw.to_3x3().inverted().transposed() @ nrm).normalized()

for name, where, width, tilt, surf in STICKERS:
    tobj = bpy.data.objects[surf]
    if isinstance(where, str):
        p0 = bpy.data.objects[where].matrix_world.translation.copy()
    else:
        az, zz = where
        dvec = Vector((math.sin(math.radians(az)), -math.cos(math.radians(az)), 0))
        dg = bpy.context.evaluated_depsgraph_get()
        o_ = Vector((0, -0.02, zz)) + dvec * 0.5
        ok, p0, _, _ = tobj.evaluated_get(dg).ray_cast(tobj.matrix_world.inverted() @ o_, tobj.matrix_world.inverted().to_3x3() @ -dvec)
        assert ok, name
        p0 = tobj.matrix_world @ p0
    p, nrm = surface_point(tobj, p0)
    m, img = material(name)
    w_px, h_px = img.size
    height = width * h_px / w_px
    # grille : x = largeur, y = hauteur, z = normale
    nx = 48
    ny = max(8, round(nx * height / width))
    bpy.ops.mesh.primitive_grid_add(x_subdivisions=nx, y_subdivisions=ny, size=1.0, location=(0, 0, 0))
    o = bpy.context.active_object
    o.name = "sticker_" + name
    o.data.name = o.name
    for v in o.data.vertices:
        v.co.x *= width
        v.co.y *= height
    # repère local : z = normale, y = « haut » (z monde projeté), puis inclinaison
    up = Vector((0, 0, 1))
    up = (up - nrm * up.dot(nrm)).normalized()
    right = up.cross(nrm).normalized()
    rot = Matrix((right, up, nrm)).transposed().to_4x4()
    lift = 0.04 if name == "sainleau" else 0.01
    o.matrix_world = Matrix.Translation(p + nrm * lift) @ rot @ Matrix.Rotation(math.radians(tilt), 4, "Z")
    o.data.materials.append(m)
    sw = o.modifiers.new("plaquer", "SHRINKWRAP")
    sw.target = tobj
    sw.wrap_method = "PROJECT"
    sw.use_project_z = True
    sw.use_negative_direction = True
    sw.use_positive_direction = name != "sainleau"   # nez : projeter uniquement vers la peau
    sw.offset = OFFSET
    sw.wrap_mode = "ON_SURFACE"
    if name == "sainleau":
        # comme un vrai autocollant sur le nez : il « ponte » au lieu d'épouser chaque creux
        cs = o.modifiers.new("detendre", "CORRECTIVE_SMOOTH")
        cs.use_only_smooth = True
        cs.use_pin_boundary = False
        cs.smooth_type = "LENGTH_WEIGHTED"
        cs.factor = 0.9
        cs.iterations = 40
        out = o.modifiers.new("dehors", "SHRINKWRAP")
        out.target = tobj
        out.wrap_method = "NEAREST_SURFACEPOINT"
        out.wrap_mode = "OUTSIDE_SURFACE"
        out.offset = OFFSET
    bpy.context.view_layer.objects.active = o
    for mod in list(o.modifiers):
        bpy.ops.object.modifier_apply(modifier=mod.name)
    bpy.ops.object.shade_smooth()
    # suit la tête pendant le tour final
    mw = o.matrix_world.copy()
    o.parent = joris
    o.matrix_world = mw
    print("%-12s %.3f x %.3f m  au point (%.3f, %.3f, %.3f)" % (name, width, height, p.x, p.y, p.z))
