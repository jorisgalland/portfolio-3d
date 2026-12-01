"""Étape 14 : ombres et lumière du t-shirt façon Sen (01/12).

Vu dans la même visionneuse que le nôtre, le t-shirt de Sen doit son rendu à :
  1. de vrais drapés dans la forme (plis de plusieurs cm, poitrine et diagonales depuis les épaules) ;
  2. des ombres et reflets peints dans la couleur : creux sombres, sommets des plis plus clairs,
     légères marbrures claires de tissu porté ;
  3. un contraste fort creux / sommets.
Ce script :
  1. drapés : déplacement le long de la normale (bruit de Perlin étiré vers le bas), estompé près du col ;
  2. relance 12_tshirt_matiere.py (UV + normal map des plis fins) ;
  3. calcule (bake Cycles) une texture de couleur avec occlusion ambiante + convexité + marbrures,
     branchée dans la matière finale (export glTF).
Sauvegarde avant : joris_avant_plis.blend.
"""
import os
import bmesh
import bpy
import numpy as np
from mathutils import Vector, noise

HERE = os.path.dirname(bpy.data.filepath)
AMPL = 0.0075                   # amplitude des plis (m)
COULEUR = (0.205, 0.218, 0.190) # sRGB : anthracite olive (plus sombre : les reflets sont dans la texture)
OUT_COL = os.path.join(HERE, "tex_tshirt_couleur.png")

def lin(c):
    return ((c + 0.055) / 1.055) ** 2.4 if c > 0.04045 else c / 12.92

t = bpy.data.objects["tshirt"]; me = t.data; j = bpy.data.objects["joris"]

# ---- 1. drapés ----
bm = bmesh.new(); bm.from_mesh(me); bm.verts.ensure_lookup_table(); bm.normal_update()
co = np.array([v.co[:] for v in bm.verts]); nr = np.array([v.normal[:] for v in bm.verts])
isb = np.array([v.is_boundary for v in bm.verts])
loopv = np.array([v.index for v in bm.verts if v.is_boundary and v.co.z > 0.3]); bm.free()
dcol = np.min(np.linalg.norm(co[:, None, :] - co[loopv][None], axis=2), axis=1)
fade = np.clip((dcol - 0.03) / 0.04, 0, 1)            # rien à moins de 3 cm du col, plein à 7 cm
# Vrais plis (pas des bosses) : profil |sin| = creux en pointe + sommet arrondi, plis orientés en
# diagonale depuis les épaules vers le centre (V), déformés et modulés par du bruit.
LAMBDA = 0.065                                          # écart entre deux plis (m)
disp = np.zeros(len(co))
for i, p in enumerate(co):
    x, y, z = p
    sx = 1.0 if x >= 0 else -1.0
    # direction des plis : de l'épaule (±0,20 ; 0,33) vers le bas-centre ; u = coordonnée perpendiculaire
    dx, dz = -0.20 * sx, -0.30
    L = (dx * dx + dz * dz) ** 0.5; px, pz = -dz / L, dx / L
    u = (x * px + z * pz) * sx
    warp = 1.4 * noise.noise(Vector((x * 7.0, y * 7.0, z * 7.0)))
    prof = abs(np.sin(np.pi * u / LAMBDA + warp))       # 0 au fond du pli, 1 au sommet
    mod = np.clip(0.55 + 0.9 * noise.noise(Vector((x * 4.0 + 3.0, y * 4.0, z * 4.0 + 1.0))), 0.0, 1.0)
    disp[i] = mod * (prof - 0.62) + 0.25 * noise.noise(Vector((x * 18.0, y * 18.0, z * 9.0)))
disp = np.clip(disp, -0.45, 1.0)                       # creux limités : la peau des bras reste dessous
co += (AMPL * disp * fade)[:, None] * nr
ev = np.zeros(len(me.edges) * 2, np.int32); me.edges.foreach_get("vertices", ev); ev = ev.reshape(-1, 2)
n = np.bincount(ev.ravel(), minlength=len(co)).astype(float)
movable = ~isb
for _ in range(1):                                     # adoucit les facettes (peu : garder les creux nets)
    for lam in (0.5, -0.52):
        s = np.zeros_like(co); np.add.at(s, ev[:, 0], co[ev[:, 1]]); np.add.at(s, ev[:, 1], co[ev[:, 0]])
        co[movable] += lam * (s[movable] / n[movable, None] - co[movable])
me.vertices.foreach_set("co", co.ravel().astype(np.float32)); me.update()
print("drapés : amplitude %.1f mm" % (AMPL * 1000))

# peau éventuellement découverte (bras sous les manches) -> 2 mm sous le tissu
dg = bpy.context.evaluated_depsgraph_get(); te = t.evaluated_get(dg)
k = 0
for v in j.data.vertices:
    if v.co.z > 0.33:
        continue
    ok, loc, nrm, _ = te.closest_point_on_mesh(v.co)
    if ok and (v.co - loc).length < 0.008 and (v.co - loc).dot(nrm) > -0.001:
        v.co = loc - nrm * 0.002; k += 1
j.data.update()
print("peau rentrée sous le tissu :", k)

# ---- 2. UV + normal map (plis fins) ----
src = open(os.path.join(HERE, "12_tshirt_matiere.py"), encoding="utf-8").read()
src = src.replace("PLIS = 0.017 ", "PLIS = 0.008 ")
src = src.replace("COULEUR = (0.235, 0.245, 0.225)", "COULEUR = %r" % (COULEUR,))
exec(src)

# ---- 3. couleur avec ombres / reflets ----
mat = t.data.materials[0]; nt = mat.node_tree
bsdf = next(nd for nd in nt.nodes if nd.type == "BSDF_PRINCIPLED")
out = next(nd for nd in nt.nodes if nd.type == "OUTPUT_MATERIAL")
img = bpy.data.images.get("tex_tshirt_couleur")
if img:
    bpy.data.images.remove(img)
img = bpy.data.images.new("tex_tshirt_couleur", 2048, 2048)
base = [lin(c) for c in COULEUR]
ao = nt.nodes.new("ShaderNodeAmbientOcclusion"); ao.inputs["Distance"].default_value = 0.025; ao.samples = 16
geo = nt.nodes.new("ShaderNodeNewGeometry")
# convexité : pointiness 0,5 = plat ; > 0,5 = sommet de pli
cv = nt.nodes.new("ShaderNodeMapRange")
cv.inputs["From Min"].default_value = 0.485; cv.inputs["From Max"].default_value = 0.515
cv.inputs["To Min"].default_value = 0.0; cv.inputs["To Max"].default_value = 1.0
nt.links.new(geo.outputs["Pointiness"], cv.inputs["Value"])
tc = nt.nodes.new("ShaderNodeTexCoord")
mo = nt.nodes.new("ShaderNodeTexNoise"); mo.inputs["Scale"].default_value = 55.0; mo.inputs["Detail"].default_value = 3.0
nt.links.new(tc.outputs["Object"], mo.inputs["Vector"])
mor = nt.nodes.new("ShaderNodeMapRange")                # marbrures : seulement les taches claires
mor.inputs["From Min"].default_value = 0.55; mor.inputs["From Max"].default_value = 0.75
nt.links.new(mo.outputs["Fac"], mor.inputs["Value"])
# luminance = (0,35 + 0,65·AO) · (0,70 + 0,60·convexité) · (1 + 0,18·marbrures)
m1 = nt.nodes.new("ShaderNodeMath"); m1.operation = "MULTIPLY_ADD"
m1.inputs[1].default_value = 0.65; m1.inputs[2].default_value = 0.35
nt.links.new(ao.outputs["AO"], m1.inputs[0])
m2 = nt.nodes.new("ShaderNodeMath"); m2.operation = "MULTIPLY_ADD"
m2.inputs[1].default_value = 0.60; m2.inputs[2].default_value = 0.70
nt.links.new(cv.outputs["Result"], m2.inputs[0])
m3 = nt.nodes.new("ShaderNodeMath"); m3.operation = "MULTIPLY_ADD"
m3.inputs[1].default_value = 0.18; m3.inputs[2].default_value = 1.0
nt.links.new(mor.outputs["Result"], m3.inputs[0])
p1 = nt.nodes.new("ShaderNodeMath"); p1.operation = "MULTIPLY"
nt.links.new(m1.outputs[0], p1.inputs[0]); nt.links.new(m2.outputs[0], p1.inputs[1])
p2 = nt.nodes.new("ShaderNodeMath"); p2.operation = "MULTIPLY"
nt.links.new(p1.outputs[0], p2.inputs[0]); nt.links.new(m3.outputs[0], p2.inputs[1])
rgb = nt.nodes.new("ShaderNodeVectorMath"); rgb.operation = "SCALE"
rgb.inputs[0].default_value = base
nt.links.new(p2.outputs[0], rgb.inputs["Scale"])
em = nt.nodes.new("ShaderNodeEmission")
nt.links.new(rgb.outputs["Vector"], em.inputs["Color"])
nt.links.new(em.outputs[0], out.inputs["Surface"])
tex = nt.nodes.new("ShaderNodeTexImage"); tex.image = img
nt.nodes.active = tex
scn = bpy.context.scene; eng = scn.render.engine
scn.render.engine = "CYCLES"; scn.cycles.samples = 64
bpy.ops.object.select_all(action="DESELECT"); t.select_set(True); bpy.context.view_layer.objects.active = t
bpy.ops.object.bake(type="EMIT", margin=16, use_clear=True)
scn.render.engine = eng
img.filepath_raw = OUT_COL; img.file_format = "PNG"; img.save(); img.pack()
for nd in (ao, geo, cv, tc, mo, mor, m1, m2, m3, p1, p2, rgb, em):
    nt.nodes.remove(nd)
nt.links.new(bsdf.outputs[0], out.inputs["Surface"])
nt.links.new(tex.outputs["Color"], bsdf.inputs["Base Color"])
print("texture de couleur :", OUT_COL)
