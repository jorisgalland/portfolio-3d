"""Étape 2 : points de mise au point (focus-*), caméra « CameraAction » et rotation de la tête.

Chorégraphie dans l'esprit du site de Sen (recréée, aucune donnée de son fichier n'est reprise) :
  0   accueil : buste de face, de loin
  50  étape 1 : plongée en spirale vers le côté +X de la tête (3/4, légère contre-plongée)
  100 étape 2 : on glisse jusqu'au profil +X, plus bas
  150 étape 3 : on traverse devant le visage vers le côté -X, un peu au-dessus
  200 étape 4 : on descend sous le menton côté -X (forte contre-plongée)
  250 étape 5 : recul en plan large de face
  250-350 projets : la tête fait un tour complet (-330°) pendant que la caméra glisse sur le côté

Convention du site (web/src/scene/Scene.tsx) : 24 images/s, étape k à l'image 50·k.
Blender : z vers le haut, le visage regarde vers -Y, +X = côté gauche du personnage.
À exécuter dans Blender : exec(open(r"...\\02_camera.py", encoding="utf-8").read())
"""
import math
import bpy
from mathutils import Vector
from mathutils.bvhtree import BVHTree

FPS = 24
FRAMES_PER_NODE = 50
FOV_DEG = 23.0
PIVOT = Vector((-0.003, -0.001, 0.0))   # axe vertical du cou
EYE_Z = 0.666                           # hauteur des yeux

# Emplacements des stickers : (focus, azimut du point sur la tête en degrés depuis la face, hauteur z)
SPOTS = [
    ("focus-1",  42, 0.625),   # Intermarché : joue côté +X
    ("focus-2",  72, 0.560),   # ESD : bas du côté +X, vers la mâchoire
    ("focus-3", -48, 0.735),   # Idooall : tempe côté -X
    ("focus-4", -38, 0.570),   # Wedooall : bas de joue côté -X
    ("focus-5",   0, 0.648),   # Sainleau : pansement sur l'arête du nez -> plan large
]
# Plans caméra : (azimut, élévation par rapport aux yeux, distance à l'axe), en degrés / mètres
SHOTS = {
    0: (0, -3, 2.30),
    1: (46, -14, 1.05),
    2: (70, -18, 0.85),
    3: (-40, 6, 0.85),
    4: (-30, -32, 0.82),
    5: (3, 1, 0.95),         # face au sticker Sainleau (façon « ZOOOP » de Sen)
}
WIDE = (4, 2, 1.75)            # recul en plan large au début des projets, pendant le tour de tête
WIDE_TARGET = Vector((0.0, -0.05, 0.54))
HERO_TARGET = Vector((0.0, -0.12, 0.62))

scene = bpy.context.scene
scene.render.fps = FPS
n = len(SPOTS)
resume_end = n * FRAMES_PER_NODE          # 250
last = resume_end + 100                   # 350
scene.frame_start, scene.frame_end = 0, last

# --- nettoyage d'un ancien passage
for name in ["Camera", "focus-0", "focus-works", "focus-1", "focus-2", "focus-3", "focus-4", "focus-5"]:
    o = bpy.data.objects.get(name)
    if o:
        bpy.data.objects.remove(o, do_unlink=True)
for an in ("CameraAction", "teteAction"):
    a = bpy.data.actions.get(an)
    if a:
        bpy.data.actions.remove(a)

# --- pivot « tete » qui porte tout le personnage (pour le tour final)
rig = bpy.data.objects.get("tete")
if rig is None:
    rig = bpy.data.objects.new("tete", None)
    rig.empty_display_type = "PLAIN_AXES"
    rig.empty_display_size = 0.1
    scene.collection.objects.link(rig)
rig.animation_data_clear()
rig.rotation_mode = "XYZ"
rig.location = PIVOT
rig.rotation_euler = (0, 0, 0)
bpy.context.view_layer.update()
joris = bpy.data.objects["joris"]
if joris.parent != rig:
    mw = joris.matrix_world.copy()
    joris.parent = rig
    joris.matrix_world = mw
bpy.context.view_layer.update()

dg = bpy.context.evaluated_depsgraph_get()
meshes = [bpy.data.objects[nm] for nm in ("joris", "tshirt") if bpy.data.objects.get(nm)]
trees = [(o, BVHTree.FromObject(o, dg)) for o in meshes]

def cast(origin, direction):
    best = None
    for o, t in trees:
        mi = o.matrix_world.inverted()
        lo, ld = mi @ origin, (mi.to_3x3() @ direction).normalized()
        h = t.ray_cast(lo, ld, 5.0)
        if h[0] is not None:
            p = o.matrix_world @ h[0]
            nrm = (o.matrix_world.to_3x3().inverted().transposed() @ h[1]).normalized()
            dist = (p - origin).length
            if best is None or dist < best[2]:
                best = (p, nrm, dist)
    return best

def min_clearance(p):
    d = 9.0
    for o, t in trees:
        mi = o.matrix_world.inverted()
        r = t.find_nearest(mi @ p)
        if r[0] is not None:
            d = min(d, ((o.matrix_world @ r[0]) - p).length)
    return d

def horiz(az_deg):
    a = math.radians(az_deg)
    return Vector((math.sin(a), -math.cos(a), 0.0))

def surface(az_deg, z):
    h = horiz(az_deg)
    origin = Vector((PIVOT.x, PIVOT.y, z)) + h * 1.0
    p, nrm, _ = cast(origin, -h)
    return p, nrm

def cam_pos(az, el, dist):
    h = horiz(az)
    e = math.radians(el)
    return Vector((PIVOT.x, PIVOT.y, EYE_Z)) + h * dist * math.cos(e) + Vector((0, 0, 1)) * dist * math.sin(e)

def empty(name, loc):
    e = bpy.data.objects.new(name, None)
    e.empty_display_type = "SPHERE"
    e.empty_display_size = 0.008
    e.location = loc
    scene.collection.objects.link(e)
    return e

# --- points de mise au point + cibles
targets = {0: HERO_TARGET}
empty("focus-0", HERO_TARGET)
for k, (name, az, z) in enumerate(SPOTS, start=1):
    p, nrm = surface(az, z)
    empty(name, p + nrm * 0.002)
    if k == n:                                        # dernier sticker : bien centré, face caméra
        # sticker dans le tiers gauche de l'écran, à côté de la colonne de texte
        targets[k] = p + Vector((0.09, 0, -0.025))
        continue
    # le point visé est décalé pour que le sticker tombe un peu à gauche de l'écran (texte à droite)
    cp = cam_pos(*SHOTS[k])
    fwd = (p - cp).normalized()
    right = fwd.cross(Vector((0, 0, 1))).normalized()
    targets[k] = p + right * 0.045
empty("focus-works", Vector((0.0, -0.13, 0.60)))

# --- caméra
cd = bpy.data.cameras.new("Camera")
cd.sensor_fit = "VERTICAL"
cd.sensor_height = 24.0
cd.lens = (cd.sensor_height / 2) / math.tan(math.radians(FOV_DEG) / 2)
cd.clip_start, cd.clip_end = 0.01, 50
cam = bpy.data.objects.new("Camera", cd)
scene.collection.objects.link(cam)
scene.camera = cam
cam.rotation_mode = "QUATERNION"

def ease(u):
    u = min(max(u, 0.0), 1.0)
    return u * u * u * (u * (u * 6 - 15) + 10)         # smootherstep : arrêt net sur chaque étape

def shot_at(f):
    k = min(int(f // FRAMES_PER_NODE), n - 1)
    u = ease((f - k * FRAMES_PER_NODE) / FRAMES_PER_NODE)
    a0, e0, d0 = SHOTS[k]
    a1, e1, d1 = SHOTS[k + 1]
    # distance interpolée en log pour une approche régulière
    d = math.exp(math.log(d0) + (math.log(d1) - math.log(d0)) * u)
    pos = cam_pos(a0 + (a1 - a0) * u, e0 + (e1 - e0) * u, d)
    tgt = targets[k].lerp(targets[k + 1], u)
    return pos, tgt

worst = (9.0, -1)
for f in range(0, last + 1):
    if f <= resume_end:
        pos, tgt = shot_at(min(f, resume_end - 1e-6)) if f < resume_end else (cam_pos(*SHOTS[n]), targets[n])
        c = min_clearance(pos)
        if c < worst[0]:
            worst = (c, f)
    else:
        # recul vers le plan large (pendant que la tête tourne), puis glissement latéral
        u = ease((f - resume_end) / 45)
        a0, e0, d0 = SHOTS[n]
        a1, e1, d1 = WIDE
        d = math.exp(math.log(d0) + (math.log(d1) - math.log(d0)) * u)
        pos = cam_pos(a0 + (a1 - a0) * u, e0 + (e1 - e0) * u, d)
        tgt = targets[n].lerp(WIDE_TARGET, u)
        s = max(0.0, (f - (resume_end + 40)) / (last - resume_end - 40))
        slide = 0.85 * s ** 2.2
        rot = (tgt - pos).to_track_quat("-Z", "Y")
        cam.location = pos + Vector((slide, 0, 0))
        cam.rotation_quaternion = rot
        cam.keyframe_insert("location", frame=f)
        cam.keyframe_insert("rotation_quaternion", frame=f)
        continue
    cam.location = pos
    cam.rotation_quaternion = (tgt - pos).to_track_quat("-Z", "Y")
    cam.keyframe_insert("location", frame=f)
    cam.keyframe_insert("rotation_quaternion", frame=f)
cam.animation_data.action.name = "CameraAction"

# --- tour de la tête pendant l'entrée des projets
for f in range(resume_end, last + 1):
    u = ease((f - resume_end) / (last - 4 - resume_end))
    rig.rotation_euler = (0, 0, math.radians(-330.0) * u)
    rig.keyframe_insert("rotation_euler", frame=f)
rig.animation_data.action.name = "teteAction"
rig.rotation_euler = (0, 0, 0)

# focus-* suivent la tête quand elle tourne
scene.frame_set(0)
bpy.context.view_layer.update()
for o in bpy.data.objects:
    if o.name.startswith("focus-"):
        mw = o.matrix_world.copy()
        o.parent = rig
        o.matrix_world = mw

def set_linear(action):
    fcs = getattr(action, "fcurves", None)
    if fcs is None:  # Blender 5 : actions en couches
        fcs = [fc for l in action.layers for s in l.strips for cb in s.channelbags for fc in cb.fcurves]
    for fc in fcs:
        for kp in fc.keyframe_points:
            kp.interpolation = "LINEAR"
set_linear(cam.animation_data.action)
set_linear(rig.animation_data.action)
scene.frame_set(0)
print("caméra OK :", last, "images | dégagement mini %.3f m à l'image %d" % worst)
