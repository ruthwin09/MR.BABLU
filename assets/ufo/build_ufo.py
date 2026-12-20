"""Generate BABLU's original animated shuttle in Blender.

Run: blender -b --factory-startup --python assets/ufo/build_ufo.py
The desktop uses the transparent baked frames, so Blender is not required at runtime.
"""
import math
from pathlib import Path

import bpy
from mathutils import Vector

HERE = Path(__file__).resolve().parent
bpy.ops.wm.read_factory_settings(use_empty=True)
scene = bpy.context.scene
scene.render.engine = "CYCLES"
scene.cycles.device = "CPU"
scene.cycles.samples = 16
scene.cycles.use_denoising = True
scene.render.resolution_x = 152
scene.render.resolution_y = 116
scene.render.resolution_percentage = 100
scene.render.film_transparent = True
scene.render.image_settings.file_format = "PNG"
scene.render.image_settings.color_mode = "RGBA"
scene.render.fps = 24
scene.frame_start, scene.frame_end = 1, 25
scene.render.threads_mode = "FIXED"
scene.render.threads = 4
scene.world = bpy.data.worlds.new("Neutral studio")
scene.world.use_nodes = True
scene.world.node_tree.nodes["Background"].inputs["Color"].default_value = (.22,.27,.35,1)
scene.world.node_tree.nodes["Background"].inputs["Strength"].default_value = .65


def material(name, color, metallic=0, roughness=.32, emission=None):
    m = bpy.data.materials.new(name)
    m.diffuse_color = (*color, 1)
    m.use_nodes = True
    bsdf = m.node_tree.nodes.get("Principled BSDF")
    bsdf.inputs["Base Color"].default_value = (*color, 1)
    bsdf.inputs["Metallic"].default_value = metallic
    bsdf.inputs["Roughness"].default_value = roughness
    if emission:
        bsdf.inputs["Emission Color"].default_value = (*color, 1)
        bsdf.inputs["Emission Strength"].default_value = emission
    return m


shell = material("Ivory ceramic", (.76,.81,.84), .58, .22)
skirt = material("Graphite alloy", (.045,.065,.085), .78, .24)
canopy = material("Smoked blue canopy", (.065,.25,.36), .48, .12)
trim = material("Polished steel", (.42,.54,.6), .88, .18)
light = material("Ice-blue emitters", (.12,.82,1), .22, .23, 2.6)
warm = material("Soft white navigation", (.72,.91,1), 0, .28, 1.45)

bpy.ops.object.empty_add(type="PLAIN_AXES")
ship = bpy.context.object
ship.name = "BABLU Scout - animated shuttle"


def finish(obj, name, mat):
    obj.name = name
    obj.parent = ship
    obj.data.materials.append(mat)
    for face in obj.data.polygons:
        face.use_smooth = True
    return obj


def ellipsoid(name, location, scale, mat):
    bpy.ops.mesh.primitive_uv_sphere_add(segments=48, ring_count=24, location=location)
    obj = bpy.context.object
    obj.scale = scale
    return finish(obj, name, mat)


def ring(name, radius, thickness, z, mat, xy=(0,0)):
    bpy.ops.mesh.primitive_torus_add(major_segments=64, minor_segments=12,
                                   major_radius=radius, minor_radius=thickness,
                                   location=(*xy,z))
    return finish(bpy.context.object, name, mat)


ellipsoid("Swept ceramic upper saucer", (0,0,.04), (1.41,1.41,.28), shell)
ellipsoid("Dark aerodynamic lower hull", (0,0,-.15), (1.30,1.30,.22), skirt)
ring("Machined edge", 1.31,.065,-.015,trim)
ring("Continuous cyan lift ring", 1.24,.026,-.16,light)
ellipsoid("Canopy collar", (0,0,.22), (.75,.75,.15), trim)
ellipsoid("Pilot canopy", (0,0,.31), (.65,.65,.43), canopy)
ring("Canopy illuminated seam", .64,.025,.30,light)
ellipsoid("Central propulsion core", (0,0,-.32), (.58,.58,.16), skirt)
ring("Antigravity emitter",.48,.075,-.39,light)
ellipsoid("Ion lens", (0,0,-.42),(.33,.33,.065),warm)
for i in range(8):
    angle = i*math.tau/8
    x,y = 1.02*math.cos(angle),1.02*math.sin(angle)
    ellipsoid(f"Navigation lamp {i+1}", (x,y,.13), (.10,.10,.035), light if i%2==0 else warm)
for i in range(3):
    angle = i*math.tau/3
    x,y = .82*math.cos(angle),.82*math.sin(angle)
    ellipsoid(f"Lift pod {i+1}", (x,y,-.27), (.23,.23,.10), skirt)
    ring(f"Lift pod glow {i+1}", .14,.025,-.34,light,(x,y))


def point_at(obj, target):
    obj.rotation_euler = (Vector(target)-obj.location).to_track_quat("-Z","Y").to_euler()


bpy.ops.object.camera_add(location=(4,-6,3.3))
camera = bpy.context.object
point_at(camera, (0,0,.02))
camera.data.type = "ORTHO"
camera.data.ortho_scale = 3.58
scene.camera = camera


def area(name, position, power, color, size):
    bpy.ops.object.light_add(type="AREA", location=position)
    obj = bpy.context.object
    obj.name = name
    obj.data.energy = power
    obj.data.color = color
    obj.data.shape = "DISK"
    obj.data.size = size
    point_at(obj, (0,0,0))


area("Soft key", (1,-4,6), 540, (.9,.95,1), 4)
area("Rim", (-3,3,4), 650, (.56,.82,1), 3)
area("Fill", (4,2,1.5), 320, (1,.89,.78), 3)

# A seamless looping hover: banking, gentle bob, and one revolution of the
# directional lights. The travel curve is applied by the desktop host.
for frame in range(1, 26, 3):
    phase = (frame-1)/24*math.tau
    ship.rotation_euler = (math.radians(6)*math.sin(phase),
                           math.radians(5)*math.cos(phase),
                           phase)
    ship.location.z = .035*math.sin(phase)
    ship.keyframe_insert("rotation_euler", frame=frame)
    ship.keyframe_insert("location", frame=frame)
scene.frame_set(1)
scene.render.filepath = "//frame_"
bpy.ops.wm.save_as_mainfile(filepath=str(HERE/"scout.blend"))
for i, frame in enumerate(range(1,25,3)):
    scene.frame_set(frame)
    scene.render.filepath = str(HERE/f"frame_{i:02d}.png")
    bpy.ops.render.render(write_still=True)
