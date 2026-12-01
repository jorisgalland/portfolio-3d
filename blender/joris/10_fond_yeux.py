"""Étape 10 : paroi intérieure des yeux (« fond_oeil_L/R »).

Chaque arête du bord de l'ouverture est prolongée en « coupe » qui épouse l'EXTÉRIEUR du globe
(à 1,5 mm de sa surface) et recule jusque derrière lui. Elle ne passe donc jamais devant le
blanc de l'œil, mais bouche les interstices par lesquels on voyait l'intérieur creux de la tête.
Ne dépend pas de l'ordre des sommets du bord. Relançable (objets recréés).
"""
import bmesh
import bpy
from mathutils import Vector

R_EYE = 0.037
GAP = 0.0015
j = bpy.data.objects["joris"]; me = j.data
mw = j.matrix_world; inv = mw.inverted()

# lissage du contour des ouvertures seul (Taubin, le long de la boucle) : supprime les sommets du bord
# de paupière qui « pendent » et feraient une pointe de paroi devant le globe
import numpy as np
_nv = len(me.vertices)
_co = np.zeros(_nv * 3, np.float32); me.vertices.foreach_get("co", _co); _co = _co.reshape(-1, 3)
_bm = bmesh.new(); _bm.from_mesh(me)
_bnd = np.array([[e.verts[0].index, e.verts[1].index] for e in _bm.edges if e.is_boundary]); _bm.free()
_EY = np.array([[0.0635, -0.1235, 0.6664], [-0.0635, -0.1235, 0.6664]])
_near = np.min(np.linalg.norm(_co[:, None, :] - _EY[None], axis=2), axis=1) < 0.055
_bnd = _bnd[_near[_bnd[:, 0]] & _near[_bnd[:, 1]]]
assert len(_bnd) < 400, "trop d'arêtes de bord près des yeux"
_bv = np.zeros(_nv, bool); _bv[_bnd.ravel()] = True
_deg = np.bincount(_bnd.ravel(), minlength=_nv).astype(np.float32)
for _ in range(15):
    for _lam in (0.5, -0.52):
        _s = np.zeros_like(_co); np.add.at(_s, _bnd[:, 0], _co[_bnd[:, 1]]); np.add.at(_s, _bnd[:, 1], _co[_bnd[:, 0]])
        _co[_bv] += _lam * (_s[_bv] / np.maximum(_deg, 1)[_bv, None] - _co[_bv])
me.vertices.foreach_set("co", _co.ravel()); me.update()

bm = bmesh.new(); bm.from_mesh(me)
mat = bpy.data.materials["orbite"]
# couleur de la peau autour des yeux (sRGB 0,76 / 0,55 / 0,47), pour que la paroi se fonde dans la paupière
_b = next(n for n in mat.node_tree.nodes if n.type == "BSDF_PRINCIPLED")
_lin = lambda v: ((v + 0.055) / 1.055) ** 2.4 if v > 0.04045 else v / 12.92
_b.inputs["Base Color"].default_value = (_lin(0.76), _lin(0.55), _lin(0.47), 1)
_b.inputs["Roughness"].default_value = 0.6
TS =(0.0, 0.2, 0.4, 0.6, 0.8, 1.0)

def path(p, c):
    """points de la coupe depuis le bord p jusqu'à l'arrière du globe"""
    # part du bord de la paupière (sinon on voit l'intérieur de la tête entre les deux), puis épouse le globe
    u = (p - c).normalized()
    back = Vector((u.x * 0.25, 1.0, u.z * 0.25)).normalized()
    r0 = max((p - c).length, R_EYE + GAP)
    pts = []
    for t in TS:
        ut = u.lerp(back, t).normalized()
        r = r0 * (1 - t) + (R_EYE + GAP) * t
        pts.append(c + ut * r if t > 0 else p.copy())
    # côté extérieur (tempe) : jamais devant le globe dans sa silhouette, sinon la paroi grignote le
    # blanc de l'œil. Côté nez on garde la paroi collée à la paupière (sinon on voit à travers la tête).
    outer = (p.x - c.x) * (1 if c.x > 0 else -1) > 0.008
    out = []
    for i, q in enumerate(pts):
        r2 = (q.x - c.x) ** 2 + (q.z - c.z) ** 2
        if outer and r2 < R_EYE ** 2:
            ys = c.y - (R_EYE ** 2 - r2) ** 0.5
            if q.y < ys + GAP:
                q = Vector((q.x, ys + GAP, q.z))
        out.append(q)
    return out

for name, eye_name in (("fond_oeil_L", "eye_L"), ("fond_oeil_R", "eye_R")):
    old = bpy.data.objects.get(name)
    if old:
        bpy.data.objects.remove(old, do_unlink=True)
    c = bpy.data.objects[eye_name].matrix_world.translation.copy()
    edges = [e for e in bm.edges if e.is_boundary
             and all((mw @ v.co - c).length < 0.06 for v in e.verts)]
    verts, faces = [], []
    k = len(TS)
    for e in edges:
        pa, pb = path(mw @ e.verts[0].co, c), path(mw @ e.verts[1].co, c)
        base = len(verts); verts += pa + pb
        for i in range(k - 1):
            faces.append((base + i, base + k + i, base + k + i + 1, base + i + 1))
    # bouchon arrière
    tip = c + Vector((0, R_EYE + GAP + 0.001, 0))
    verts.append(tip); ti = len(verts) - 1
    for e in edges:
        pa, pb = path(mw @ e.verts[0].co, c)[-1], path(mw @ e.verts[1].co, c)[-1]
        base = len(verts); verts += [pa, pb]
        faces.append((base, base + 1, ti))
    m = bpy.data.meshes.new(name)
    m.from_pydata([tuple(inv @ v) for v in verts], [], faces)
    m.materials.append(mat)
    o = bpy.data.objects.new(name, m)
    bpy.context.scene.collection.objects.link(o)
    o.parent = j
    bm2 = bmesh.new(); bm2.from_mesh(m)
    bmesh.ops.remove_doubles(bm2, verts=bm2.verts, dist=1e-7)
    bmesh.ops.recalc_face_normals(bm2, faces=bm2.faces)
    bm2.to_mesh(m); bm2.free()
    for p in m.polygons:
        p.use_smooth = True
    print(name, ":", len(edges), "arêtes de bord prolongées")
bm.free()
