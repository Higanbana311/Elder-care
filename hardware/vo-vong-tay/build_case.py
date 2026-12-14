# Demo case for the ElderCare band. Run: blender --background --python build_case.py -- <out_dir>
# 1 Blender unit = 1 mm. Exports base.stl, lid.stl, the .blend and preview renders.
import bpy, bmesh, math, sys, os
from mathutils import Vector

OUT = sys.argv[sys.argv.index('--') + 1]
os.makedirs(OUT, exist_ok=True)

# ---- parts (mm): battery 702025 + protection board, SuperMini, GY-521, purple MAX30102, 6x6 button
BAT = (28, 20, 7)
SMN = (33, 18, 1.0)      # board only; USB-C sits on top
GY = (21, 16, 1.6)
MAX = (14, 14, 1.6)

WALL, FLOOR = 2.0, 1.6
IL, IW, IH = 58, 24, 16          # inside of the base
OL, OW = IL + 2 * WALL, IW + 2 * WALL
BH = FLOOR + IH                  # base height
LID_T, LIP_H, LIP_W, FIT = 2.0, 2.5, 1.2, 0.2
X_MAX = -IL / 2 + 1 + MAX[0] / 2           # sensor end
X_BAT = IL / 2 - BAT[0] / 2                # battery against the USB end
Z_SMN = FLOOR + BAT[2]                     # SuperMini rests on the battery
USB_Z = Z_SMN + SMN[2] + 1.6               # USB-C centre height
LUG = 8                                    # strap tabs beyond each end

for o in list(bpy.data.objects):
    bpy.data.objects.remove(o)
sc = bpy.context.scene
sc.unit_settings.system = 'METRIC'
sc.unit_settings.scale_length = 0.001
sc.unit_settings.length_unit = 'MILLIMETERS'


def rrect(name, L, W, H, r, x=0, y=0, z=0, seg=10):
    """Rounded-rectangle prism, bottom at z."""
    bm = bmesh.new()
    pts = []
    for cx, cy, a0 in ((L/2-r, W/2-r, 0), (-L/2+r, W/2-r, 90), (-L/2+r, -W/2+r, 180), (L/2-r, -W/2+r, 270)):
        for i in range(seg + 1):
            a = math.radians(a0 + 90 * i / seg)
            pts.append((x + cx + r * math.cos(a), y + cy + r * math.sin(a)))
    bot = [bm.verts.new((px, py, z)) for px, py in pts]
    top = [bm.verts.new((px, py, z + H)) for px, py in pts]
    bm.faces.new(bot[::-1]); bm.faces.new(top)
    n = len(pts)
    for i in range(n):
        j = (i + 1) % n
        bm.faces.new((bot[i], bot[j], top[j], top[i]))
    me = bpy.data.meshes.new(name); bm.to_mesh(me); bm.free()
    ob = bpy.data.objects.new(name, me); sc.collection.objects.link(ob)
    return ob


def box(name, L, W, H, x, y, z):
    return rrect(name, L, W, H, min(L, W) * 0.08, x, y, z, seg=2)


def cyl(name, d, H, x, y, z, seg=32):
    bpy.ops.mesh.primitive_cylinder_add(vertices=seg, radius=d / 2, depth=H, location=(x, y, z + H / 2))
    ob = bpy.context.active_object; ob.name = name
    return ob


def text(name, s, size, x, y, z, depth):
    cu = bpy.data.curves.new(name, 'FONT'); cu.body = s; cu.size = size
    cu.font = bpy.data.fonts.load('C:/Windows/Fonts/arialbd.ttf', check_existing=True)
    cu.align_x = 'CENTER'; cu.align_y = 'CENTER'; cu.extrude = depth / 2
    ob = bpy.data.objects.new(name, cu); sc.collection.objects.link(ob)
    ob.location = (x, y, z)
    bpy.context.view_layer.objects.active = ob
    for o in sc.objects: o.select_set(o is ob)
    bpy.ops.object.convert(target='MESH')
    return bpy.context.active_object


def apply(ob, other, op):
    m = ob.modifiers.new('b', 'BOOLEAN'); m.operation = op; m.object = other; m.solver = 'EXACT'
    bpy.context.view_layer.objects.active = ob
    for o in sc.objects: o.select_set(o is ob)
    bpy.ops.object.modifier_apply(modifier=m.name)
    bpy.data.objects.remove(other)


# ---- base: shell + strap tabs, minus cavity, sensor window, USB slot, strap slots
base = rrect('base', OL, OW, BH, 3)
for s in (1, -1):
    apply(base, rrect('tab', LUG + 4, OW, 3, 2.5, x=s * (OL / 2 + LUG / 2 - 2)), 'UNION')
    apply(base, rrect('strap', 3, 22, 10, 1.2, x=s * (OL / 2 + LUG / 2), z=-2), 'DIFFERENCE')
apply(base, rrect('cavity', IL, IW, IH + 2, 1.5, z=FLOOR), 'DIFFERENCE')
apply(base, rrect('window', 9, 7, 6, 1.5, x=X_MAX, z=-2), 'DIFFERENCE')
apply(base, rrect('usb', 6, 13, 7.5, 2.5, x=IL / 2 + WALL / 2, z=USB_Z - 3.75), 'DIFFERENCE')

# ---- lid: plate + inner lip, minus button hole, ring and lettering
lid = rrect('lid', OL, OW, LID_T, 3, z=BH)
lip = rrect('lip', IL - 2 * FIT, IW - 2 * FIT, LIP_H + 0.5, 1.3, z=BH - LIP_H)
apply(lip, rrect('lipin', IL - 2 * FIT - 2 * LIP_W, IW - 2 * FIT - 2 * LIP_W, LIP_H + 2, 0.5, z=BH - LIP_H - 1), 'DIFFERENCE')
apply(lid, lip, 'UNION')
apply(lid, cyl('btn', 4.2, 10, X_MAX, 0, BH - 5), 'DIFFERENCE')
ring = cyl('ring', 10, 1, X_MAX, 0, BH + LID_T - 0.6)
apply(ring, cyl('ringin', 8.4, 3, X_MAX, 0, BH + LID_T - 1.5), 'DIFFERENCE')
apply(lid, ring, 'DIFFERENCE')
apply(lid, text('t1', 'ElderCare', 6, 8, 0, BH + LID_T, 1.2), 'DIFFERENCE')
apply(lid, text('t2', 'SOS', 3.6, X_MAX, -9.2, BH + LID_T, 1.2), 'DIFFERENCE')

# ---- self-check: printable parts must be closed meshes
for ob in (base, lid):
    bm = bmesh.new(); bm.from_mesh(ob.data)
    bad = sum(1 for e in bm.edges if not e.is_manifold); bm.free()
    d = ob.dimensions
    print(f'{ob.name}: {d.x:.1f} x {d.y:.1f} x {d.z:.1f} mm, non-manifold edges {bad}')
    assert bad == 0, ob.name + ' is not watertight'

# ---- export STL (raw units = mm)
for ob in (base, lid):
    for o in sc.objects: o.select_set(o is ob)
    bpy.context.view_layer.objects.active = ob
    bpy.ops.wm.stl_export(filepath=os.path.join(OUT, ob.name + '.stl'), export_selected_objects=True, global_scale=1.0)

# ---- mock parts, only for the preview pictures
def mat(name, rgb):
    m = bpy.data.materials.new(name); m.diffuse_color = (*rgb, 1); return m

mock = [
    (box('pin 702025', *BAT, X_BAT, 0, FLOOR), (0.78, 0.8, 0.84)),
    (box('MAX30102', *MAX, X_MAX, 0, FLOOR), (0.45, 0.25, 0.65)),
    (box('GY-521', *GY, X_MAX + 2, 0, FLOOR + 4.5), (0.12, 0.34, 0.76)),
    (box('SuperMini', *SMN, IL / 2 - SMN[0] / 2, 0, Z_SMN), (0.1, 0.1, 0.12)),
    (box('USB-C', 7.5, 9, 3.2, IL / 2 - 3.5, 0, Z_SMN + SMN[2]), (0.75, 0.76, 0.78)),
    (box('nut', 6, 6, 5, X_MAX, 0, BH - 5), (0.2, 0.2, 0.22)),
]
for ob, rgb in mock:
    ob.data.materials.append(mat(ob.name, rgb))
base.data.materials.append(mat('base', (0.93, 0.62, 0.25)))
lid.data.materials.append(mat('lid', (0.96, 0.93, 0.88)))
bpy.ops.wm.save_as_mainfile(filepath=os.path.join(OUT, 'vo-vong-tay.blend'))

# ---- previews (Workbench, object colours)
sc.render.engine = 'BLENDER_WORKBENCH'
sh = sc.display.shading
sh.light = 'STUDIO'; sh.color_type = 'MATERIAL'; sh.show_cavity = True; sh.show_shadows = True
sc.render.resolution_x, sc.render.resolution_y = 1400, 1000
sc.render.film_transparent = False
sc.world = sc.world or bpy.data.worlds.new('w')
cam = bpy.data.objects.new('cam', bpy.data.cameras.new('cam')); sc.collection.objects.link(cam); sc.camera = cam
cam.data.lens = 60; cam.data.clip_end = 5000


def shot(fname, eye, target=(0, 0, 8)):
    cam.location = eye
    cam.rotation_euler = (Vector(target) - Vector(eye)).to_track_quat('-Z', 'Y').to_euler()
    sc.render.filepath = os.path.join(OUT, fname)
    bpy.ops.render.render(write_still=True)

lid.location.z = 22                      # exploded: lift the lid
shot('xem-ben-trong.png', (95, -120, 120))
lid.location.z = 0
for ob, _ in mock: ob.hide_render = True
shot('xem-dong-nap.png', (90, -110, 85))
shot('xem-mat-duoi.png', (70, -90, -90), (0, 0, 4))
print('DONE', OUT)
