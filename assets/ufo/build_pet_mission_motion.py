"""Bake coordinated BABLU reactions from Blender keyframed channels."""
import json
from pathlib import Path
import bpy

OUT = Path(__file__).resolve().parents[2]/"motion.js"
clips = json.loads(OUT.read_text().split("=",1)[1].strip().rstrip(";"))
scene = bpy.context.scene
names = ("tilt","height","mouth","bounce","ears")
# Head turns toward Scout on departure, follows its progress, and perks up
# when it redocks.  Each clip loops seamlessly and blends in the pet renderer.
poses = {
    "scout_outbound": (1.2,[
        (-5,0,1,0,1),(-13,-5,1.1,-3,7),(-17,-8,1.2,-7,12),
        (-10,-3,1.04,0,2),(-5,0,1,0,1)]),
    "scout_working": (2.3,[
        (-9,-3,.94,0,4),(-13,-5,1.0,0,8),(-8,-2,.95,0,3),
        (-11,-4,.98,-1,6),(-9,-3,.94,0,4)]),
    "scout_returning": (1.25,[
        (-9,-3,1,0,4),(-13,-6,1.17,-4,8),(0,-9,1.3,-11,-3),
        (4,-3,1.12,-3,5),(-9,-3,1,0,4)]),
}
for name,(duration,keys) in poses.items():
    bpy.ops.object.empty_add(type="PLAIN_AXES")
    rig = bpy.context.object
    rig.name = name
    for j,values in enumerate(keys):
        frame=1+60*j/(len(keys)-1)
        for channel,value in zip(names,values):
            rig[channel]=float(value)
            rig.keyframe_insert(data_path='["'+channel+'"]',frame=frame)
    frames=[]
    for i in range(61):
        scene.frame_set(i+1)
        frames.append([round(rig[channel],3) for channel in names])
    clips[name]=[duration,frames]
OUT.write_text("const clips="+json.dumps(clips,separators=(",",":"))+";\n",encoding="utf8")
