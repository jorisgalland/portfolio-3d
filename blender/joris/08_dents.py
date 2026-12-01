"""Étape 8 : dents en matériau uni « dents » (la texture d'origine y mélange des bouts de chair).

Repère les faces des dents (bande de la bouche, vote majoritaire « blanc » sur la texture d'origine,
puis lissage du vote sur les faces voisines) et leur assigne le matériau `dents`.
Relançable : les faces déjà en `dents` sont recalculées.
"""
import os
import numpy as np
import bpy

HERE = os.path.dirname(bpy.data.filepath)
ORIG = os.path.join(HERE, "tex_joris_orig.png")

j = bpy.data.objects["joris"]; me = j.data
src = bpy.data.images.load(ORIG); W, H = src.size
T = np.array(src.pixels[:], dtype=np.float32).reshape(H, W, 4)[:, :, :3]
bpy.data.images.remove(src)

# matériau dents
md = bpy.data.materials.get("dents") or bpy.data.materials.new("dents")
md.use_nodes = True
bsdf = next(n for n in md.node_tree.nodes if n.type == "BSDF_PRINCIPLED")
bsdf.inputs["Base Color"].default_value = (0.80, 0.78, 0.74, 1)     # linéaire ≈ sRGB 0,91 / 0,90 / 0,88
bsdf.inputs["Roughness"].default_value = 0.35
bsdf.inputs["Metallic"].default_value = 0.0
if me.materials.find("dents") < 0:
    me.materials.append(md)
mi_dents = me.materials.find("dents")
mi_joris = me.materials.find(j.data.materials[0].name)

nf = len(me.polygons)
cen = np.zeros(nf * 3, np.float32); me.polygons.foreach_get("center", cen); cen = cen.reshape(-1, 3)
mw = np.array(j.matrix_world); cen = cen @ mw[:3, :3].T + mw[:3, 3]
cx, cy, cz = cen[:, 0], cen[:, 1], cen[:, 2]
band = (np.abs(cx) < 0.065) & (cy < -0.155) & (cy > -0.205) & (cz > 0.522) & (cz < 0.552)

# vote « blanc » par face : 3 sommets + centre en UV
uvl = me.uv_layers.active.data
li_start = np.zeros(nf, np.int32); me.polygons.foreach_get("loop_start", li_start)
li_tot = np.zeros(nf, np.int32); me.polygons.foreach_get("loop_total", li_tot)
uv = np.zeros(len(me.loops) * 2, np.float32); uvl.foreach_get("uv", uv); uv = uv.reshape(-1, 2)
def white_at(u):
    px = np.clip((u[:, 0] * W).astype(int), 0, W - 1); py = np.clip((u[:, 1] * H).astype(int), 0, H - 1)
    c = T[py, px]
    return (c.min(1) > 0.60) & ((c.max(1) - c.min(1)) < 0.16)
score = np.zeros(nf, np.float32)
for k in range(3):
    score += white_at(uv[li_start + np.minimum(k, li_tot - 1)])
score += 2 * white_at(sum(uv[li_start + k] for k in range(3)) / 3.0)
score /= 5.0

# voisinage des faces (par arête)
ek = {}
for f in np.nonzero(band)[0]:
    for e in me.polygons[f].edge_keys:
        ek.setdefault(e, []).append(f)
nbrs = {f: set() for f in np.nonzero(band)[0]}
for fs in ek.values():
    for a in fs:
        for b in fs:
            if a != b: nbrs[a].add(b)

tooth = band & (score >= 0.6)
for it in range(6):           # lissage du vote : une face suit la majorité de ses voisines
    new = tooth.copy()
    for f, ns in nbrs.items():
        if not ns: continue
        frac = np.mean([tooth[n] for n in ns])
        if frac >= 0.67: new[f] = True
        elif frac <= 0.2 and score[f] < 0.8: new[f] = False
    tooth = new
# croissance : les faces voisines des dents, couleur chair/grise (pas le rouge des lèvres) -> dents
def mean_col(f):
    us = np.array([uv[li_start[f] + k] for k in range(li_tot[f])] + [sum(uv[li_start[f] + k] for k in range(li_tot[f])) / li_tot[f]])
    px = np.clip((us[:, 0] * W).astype(int), 0, W - 1); py = np.clip((us[:, 1] * H).astype(int), 0, H - 1)
    return T[py, px].mean(0)
for it in range(4):
    add = []
    for f, ns in nbrs.items():
        if tooth[f] or not any(tooth[n] for n in ns):
            continue
        c = mean_col(f)
        lip_red = c[0] > c[1] * 1.32
        if not lip_red and c.max() > 0.30:
            add.append(f)
    if not add:
        break
    tooth[add] = True
    print("croissance", it, ":", len(add))
# croissance géométrique : faces dans le prolongement de la surface des dents (même plan), même roses
fn = np.zeros(nf * 3, np.float32); me.polygons.foreach_get("normal", fn); fn = fn.reshape(-1, 3)
for it in range(6):
    add = []
    for f, ns in nbrs.items():
        if tooth[f]:
            continue
        tn = [n for n in ns if tooth[n]]
        if len(tn) < 1:
            continue
        nmean = fn[tn].mean(0); nmean /= np.linalg.norm(nmean) + 1e-9
        plane_d = np.abs(np.dot(cen[f] - cen[tn].mean(0), nmean))
        c = mean_col(f)
        # langue / intérieur des lèvres : on n'y touche pas (la langue est sous z = 0,533)
        very_red = c[0] > c[1] * 1.65 and cen[f, 2] < 0.533
        if np.dot(fn[f], nmean) > 0.85 and plane_d < 0.0012 and not very_red:
            add.append(f)
    if not add:
        break
    tooth[add] = True
    print("croissance géométrique", it, ":", len(add))
# bouchage : une face encadrée par des dents sur au moins 2 côtés devient dent
for it in range(3):
    add = [f for f, ns in nbrs.items() if not tooth[f] and sum(tooth[n] for n in ns) >= 2]
    if not add:
        break
    tooth[add] = True
    print("bouchage", it, ":", len(add))
mats = np.zeros(nf, np.int32); me.polygons.foreach_get("material_index", mats)
mats[mats == mi_dents] = mi_joris
mats[tooth] = mi_dents
me.polygons.foreach_set("material_index", mats)
me.update()
print("faces dents :", int(tooth.sum()), "/ bande", int(band.sum()))
