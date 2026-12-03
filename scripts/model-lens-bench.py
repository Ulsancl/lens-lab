"""Generate the editable Lens Lab assembly and its runtime GLB with Blender 4.4."""

import math
from pathlib import Path

import bpy
from mathutils import Vector


ROOT = Path(__file__).resolve().parents[1]
AXIS = .130
TAU = math.tau
bpy.ops.wm.read_factory_settings(use_empty=True)
bpy.context.scene.unit_settings.system = 'METRIC'
bpy.context.preferences.filepaths.save_version = 0


def xyz(point):
    x, y, z = point
    return (x, -z, y)  # Map the application's Y-up metres to Blender Z-up.


def material(name, rgb, metal, roughness):
    mat = bpy.data.materials.new(name)
    mat.diffuse_color = (*rgb, 1)
    mat.use_nodes = True
    bsdf = mat.node_tree.nodes.get('Principled BSDF')
    bsdf.inputs['Base Color'].default_value = mat.diffuse_color
    bsdf.inputs['Metallic'].default_value = metal
    bsdf.inputs['Roughness'].default_value = roughness
    return mat


ink = material('Midnight anodized aluminium', (.038, .060, .079), .72, .36)
navy = material('Ceramic-coated steel', (.061, .105, .13), .43, .45)
steel = material('Satin stainless steel', (.43, .49, .53), .86, .28)
brass = material('Machined bronze', (.58, .31, .108), .78, .29)
rubber = material('Carbon elastomer', (.014, .019, .023), .0, .85)
ivory = material('Matte ceramic index', (.76, .76, .68), .08, .6)
glass = material('Optical crown glass', (.26, .60, .68), .05, .12)
glass.node_tree.nodes.get('Principled BSDF').inputs['Transmission Weight'].default_value = .88
glass.node_tree.nodes.get('Principled BSDF').inputs['IOR'].default_value = 1.52


def node(name, parent=None, position=(0, 0, 0)):
    obj = bpy.data.objects.new(name, None)
    bpy.context.collection.objects.link(obj)
    obj.parent = parent
    obj.location = xyz(position)
    obj.empty_display_size = .010
    return obj


def finish(obj, name, parent, center, mat, bevel=0, smooth=False):
    obj.name = name
    obj.parent = parent
    obj.location = xyz(center)
    obj.data.materials.append(mat)
    if smooth:
        for face in obj.data.polygons:
            face.use_smooth = True
    if bevel:
        edge = obj.modifiers.new('Machined edge break', 'BEVEL')
        edge.width = bevel
        edge.segments = 2
        edge.angle_limit = .45
        edge.harden_normals = True
        normals = obj.modifiers.new('Weighted face normals', 'WEIGHTED_NORMAL')
        normals.keep_sharp = True
    return obj


def mesh(name, parent, center, verts, faces, mat, bevel=0, smooth=False):
    data = bpy.data.meshes.new(name)
    data.from_pydata([xyz(v) for v in verts], [], faces)
    data.update()
    obj = bpy.data.objects.new(name, data)
    bpy.context.collection.objects.link(obj)
    return finish(obj, name, parent, center, mat, bevel, smooth)


def block(name, parent, center, size, mat, bevel=.001):
    a, b, c = (d / 2 for d in size)
    verts = [(-a,-b,-c), (a,-b,-c), (a,b,-c), (-a,b,-c),
             (-a,-b,c), (a,-b,c), (a,b,c), (-a,b,c)]
    faces = [(3,2,1,0), (4,5,6,7), (0,1,5,4), (1,2,6,5), (2,3,7,6), (3,0,4,7)]
    return mesh(name, parent, center, verts, faces, mat, bevel)


def round_part(name, parent, center, radius, depth, mat, axis='x', sides=24):
    bpy.ops.mesh.primitive_cylinder_add(vertices=sides, radius=radius, depth=depth,
                                       rotation={'x': (0, math.pi / 2, 0), 'y': (0,0,0), 'z': (math.pi / 2,0,0)}[axis])
    obj = bpy.context.object
    bpy.ops.object.transform_apply(location=False, rotation=True, scale=False)
    return finish(obj, name, parent, center, mat, min(depth * .12, radius * .14), sides > 12)


def turned(name, parent, center, profile, mat, sides=64, teeth=0):
    verts, rings = [], []
    outside = max(r for _, r in profile)
    for x, radius in profile:
        rings.append(list(range(len(verts), len(verts) + (sides if radius else 1))))
        for i in range(sides if radius else 1):
            a = i * TAU / sides
            radius_at = radius * (1 - .022 * (i % 2)) if teeth and radius == outside else radius
            verts.append((x, radius_at * math.cos(a), radius_at * math.sin(a)))
    faces = []
    for a, b in zip(rings, rings[1:] + rings[:1]):
        for i in range(sides):
            j = (i + 1) % sides
            if len(a) == len(b) == 1:
                break
            faces.append((a[0], b[j], b[i]) if len(a) == 1 else
                         (a[i], a[j], b[0]) if len(b) == 1 else (a[i], a[j], b[j], b[i]))
    return mesh(name, parent, center, verts, faces, mat, smooth=not teeth)


def collar(name, parent, center, bore, outside, length, mat, teeth=False):
    h = length / 2
    chamfer = min(h * .45, (outside - bore) * .15, .0004)
    return turned(name, parent, center, [(-h,bore), (-h,outside-chamfer), (-h+chamfer,outside),
                  (h-chamfer,outside), (h,outside-chamfer), (h,bore)], mat, 96 if teeth else 64, teeth)


def screw(parent, center, axis='x', radius=.0015):
    round_part('Socket-head screw', parent, center, radius, radius * .8, steel, axis, 12)
    index = 'xyz'.index(axis)
    socket = list(center)
    socket[index] += radius * (.42 if axis != 'x' or center[0] >= 0 else -.42)
    round_part('Hex socket', parent, socket, radius * .51, radius * .12, rubber, axis, 6)


assembly = node('LensBench')
base = node('BenchBase', assembly)
block('Powder-coated plinth', base, (0,.012,0), (1.96,.018,.190), navy, .0028)
block('Inset top plate', base, (0,.022,0), (1.92,.0025,.180), ink, .0007)
for z in [-.093, .093]:
    block('Edge trim', base, (0,.017,z), (1.93,.0022,.002), steel, .0006)
for x in [-.85, .85]:
    for z in [-.065, .065]:
        round_part('Isolating foot', base, (x,.001,z), .022,.009,rubber,'y')
        screw(base, (x,.024,z), 'y', .0028)
rail = node('OpticalRail', assembly)
block('Rail extrusion web', rail, (0,.023625,0), (1.9,.00075,.048), ink, .00006)
block('Ground rail bed', rail, (0,.029,0), (1.9,.010,.052), steel, .0003)
block('Recessed strip', rail, (0,.034,0), (1.9,.0006,.012), ink, .0001)
for z in [-.019, .019]:
    block('Guide channel', rail, (0,.035,z), (1.9,.003,.005), ink, .0002)
    block('Ground guide lip', rail, (0,.037,z), (1.9,.0015,.002), steel, .00018)
for x in [-.953, .953]:
    block('End stop', rail, (x,.032,0), (.008,.016,.053), navy)


def carriage(name, parent, top):
    obj = node(name, parent)
    block('Milled saddle', obj, (0,.045275,0), (.052,.01445,.086), ink, .0014)
    for z in [-.024, .024]:
        block('Shoulder', obj, (0,.036125,z), (.052,.00385,.003), ink, .00015)
        block('Bronze slide', obj, (0,.0341,z), (.052,.0002,.003), brass, .00004)
    block('Brushed top cap', obj, (0,.054,0), (.042,.003,.069), navy, .0007)
    round_part('Ground post', obj, (0,(.055+top)/2,0), .006,top-.055,steel,'y')
    round_part('Split clamp', obj, (0,.064,0), .009,.017,ink,'y')
    round_part('Clamp collar', obj, (0,.072,0), .0095,.0017,steel,'y')
    round_part('Locking shaft', obj, (0,.046,.050), .003,.017,steel,'z')
    knob = collar('Knurled carriage lock', obj, (0,.046,.061), .0028,.008,.009,brass, True)
    knob.rotation_euler.z = -math.pi/2
    round_part('Locking knob cap', obj, (0,.046,.0656), .0047,.001,navy,'z')
    for x in [-.018,.018]:
        for z in [-.030,.030]:
            screw(obj, (x,.0555,z),'y')


target = node('TargetStage', assembly)
screen = node('ScreenStage', assembly)
carriage('TargetCarriage', target, .105)
carriage('ScreenCarriage', screen, .101)
carriage('LensCarriage', assembly, .111)
housing = node('TargetHousing', target)
block('Cast source housing', housing, (-.019,AXIS,0), (.034,.060,.050), navy, .0024)
block('Faceplate', housing, (-.0017,AXIS,0), (.003,.053,.046), steel, .0007)
block('Recessed diffuser surround', housing, (-.0014,AXIS,0), (.0024,.034,.039), rubber, .0006)
block('Optical mask carrier', housing, (-.0008,AXIS,0), (.0014,.023,.036), ink, .00032)
for x in [-.031,-.027,-.023,-.019,-.015,-.011]:
    for z in [-.025,.025]:
        block('Cooling fin', housing, (x,AXIS+.004,z), (.00165,.023,.0028), ink, .00045)
    block('Top heat spreader rib', housing, (x,.1606,0), (.0016,.002,.039), ink, .00045)
for y in [-.022,.022]:
    for z in [-.0185,.0185]:
        screw(housing, (.0001,AXIS+y,z))

frame = node('ScreenFrame', screen)
for y in [-.029,.029]:
    block('Frame crosspiece', frame, (.0035,AXIS+y,0), (.008,.009,.066), ink)
    block('Screen border index', frame, (-.0007,AXIS+y*.88,0), (.00032,.00055,.049), ivory, .00008)
for z in [-.029,.029]:
    block('Frame stile', frame, (.0035,AXIS,z), (.008,.050,.009), ink)
    block('Screen border index', frame, (-.0007,AXIS,z*.88), (.00032,.049,.00055), ivory, .00008)
block('Baked enamel back shell', frame, (.0041,AXIS,0), (.0042,.055,.055), navy, .0007)
for y in [-.029,.029]:
    for z in [-.0285,.0285]:
        screw(frame, (-.0006,AXIS+y,z), radius=.00125)

barrel = node('LensBarrel', assembly)
collar('Locking barrel shell', barrel, (0,AXIS,0), .013,.022,.006,ink)
for x in [-.0035,.0035]:
    collar('Retainer face', barrel, (x,AXIS,0), .013,.019,.001,navy)
collar('Bright witness ring', barrel, (.0040,AXIS,0), .0176,.0181,.00045,steel)
block('Post mounting lug', barrel, (0,.108,0), (.010,.007,.013), navy, .0014)
for i in range(3):
    angle = TAU * i / 3
    screw(barrel, (.0031,AXIS+.0205*math.cos(angle),.0205*math.sin(angle)), radius=.00125)

rotor = node('IrisRotor', assembly, (0,AXIS,0))
collar('Knurled iris dial', rotor, (-.00438,0,0), .013,.0195,.0012,steel, True)
collar('Bronze aperture lever', rotor, (-.0062,.0175,0), .0008,.0027,.003,brass, True)
round_part('Lever spindle', rotor, (-.006,.0175,0), .0008,.0036,steel)

optic = node('LensOptic', assembly)
profile = []
for sign in [-1,1]:
    for j in (range(17) if sign < 0 else range(16,-1,-1)):
        fraction = j / 16
        profile.append((sign * (.002 - .0014 * fraction**2), .0125 * fraction))
turned('Biconvex glass', optic, (0,AXIS,0), profile, glass, 64)

cable = node('PowerLead', target)
curve = bpy.data.curves.new('Moulded cable path', 'CURVE')
curve.dimensions = '3D'
curve.resolution_u = 7
curve.bevel_depth = .002
curve.bevel_resolution = 2
curve.use_fill_caps = True
path = curve.splines.new('BEZIER')
points = [(-.036,AXIS,0), (-.050,.125,-.006), (-.058,.050,-.030), (-.080,.025,-.064), (-.150,.025,-.068), (-.180,.026,-.060)]
path.bezier_points.add(len(points)-1)
for point, coordinates in zip(path.bezier_points, points):
    point.co = xyz(coordinates)
    point.handle_left_type = point.handle_right_type = 'AUTO'
lead = bpy.data.objects.new('Insulated power lead', curve)
bpy.context.collection.objects.link(lead)
lead.parent = cable
curve.materials.append(rubber)
round_part('Strain relief boot', cable, (-.039,AXIS,0), .004,.009,ink)
for x in [-.041,-.044,-.047]:
    round_part('Flexible boot rib', cable, (x,AXIS,0), .0034,.0011,rubber)

# Place assemblies in a useful inspection pose in the editable source. Runtime
# travel starts from the same datum because the loader binds both stage pivots.
target.location.x = -.300
screen.location.x = .360
for area in bpy.context.screen.areas if bpy.context.screen else []:
    if area.type == 'VIEW_3D':
        area.spaces.active.region_3d.view_distance = 1.28
        area.spaces.active.region_3d.view_location = xyz((.01,.07,0))
        area.spaces.active.region_3d.view_rotation = Vector(xyz((-.26,.52,1))).to_track_quat('Z', 'Y')

for directory in [ROOT / 'models', ROOT / 'src' / 'assets']:
    directory.mkdir(parents=True, exist_ok=True)
bpy.ops.wm.save_as_mainfile(filepath=str(ROOT / 'models' / 'lens-bench.blend'), compress=True)

# Bake and join static pieces by material within each named assembly. Runtime
# independently moves the two stages and the iris pivot.
for group in [obj for obj in bpy.context.scene.objects if obj.type == 'EMPTY']:
    by_material = {}
    for obj in list(group.children):
        if obj.type not in {'MESH', 'CURVE'}:
            continue
        bpy.ops.object.select_all(action='DESELECT')
        obj.select_set(True)
        bpy.context.view_layer.objects.active = obj
        bpy.ops.object.convert(target='MESH')
        by_material.setdefault(obj.data.materials[0].name, []).append(obj)
    for name, parts in by_material.items():
        bpy.ops.object.select_all(action='DESELECT')
        for obj in parts:
            obj.select_set(True)
        bpy.context.view_layer.objects.active = parts[0]
        if len(parts) > 1:
            bpy.ops.object.join()
        parts[0].name = f'{group.name} {name}'
bpy.ops.export_scene.gltf(filepath=str(ROOT / 'src' / 'assets' / 'lens-bench.glb'),
                          export_format='GLB', export_yup=True, export_texcoords=False,
                          export_tangents=False, export_cameras=False, export_lights=False,
                          export_animations=False)
