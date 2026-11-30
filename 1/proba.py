import bpy
import json
import sys
from pathlib import Path

# ==========================================
# PATHS
# ==========================================

ROOT = Path(r"C:\Users\Pmg\Desktop\app")
SCRIPT_DIR = Path(__file__).resolve().parent

MODEL = ROOT / "assets" / "models" / "man-idle.glb"
LANDMARKS = ROOT / "dataset" / "processed" / "letters__Sofi_а.landmarks.jsonl"

OUTPUT_BLEND = SCRIPT_DIR / "test_letter_a_1.blend"
OUTPUT_GLB = SCRIPT_DIR / "test_letter_a_1.glb"

FPS = 30

# Import the new finger-bending implementation from the same directory.
sys.path.insert(0, str(SCRIPT_DIR))
from finger_bending import (
    get_rig_bones,
    rig_flexion_axis,
    apply_finger_bending,
    reset_finger_pose,
)

# ==========================================
# LOAD MODEL
# ==========================================

print("\n========== IMPORT MODEL ==========")

if not MODEL.exists():
    raise FileNotFoundError(f"Model not found: {MODEL}")

if not LANDMARKS.exists():
    raise FileNotFoundError(f"Landmarks not found: {LANDMARKS}")

bpy.ops.import_scene.gltf(filepath=str(MODEL))

armatures = [
    obj for obj in bpy.context.scene.objects
    if obj.type == "ARMATURE"
]

if len(armatures) != 1:
    raise RuntimeError(f"Expected exactly 1 armature, found {len(armatures)}")

armature = armatures[0]
print("Armature:", armature.name)
print("Total bones:", len(armature.data.bones))

# ==========================================
# LOAD LANDMARKS
# ==========================================

print("\n========== LOAD LANDMARKS ==========")

frames = []
with LANDMARKS.open("r", encoding="utf-8") as file:
    for line_number, line in enumerate(file, start=1):
        if not line.strip():
            continue
        item = json.loads(line)
        if item.get("record_type") == "frame":
            frames.append(item)

if not frames:
    raise RuntimeError("No frame records found in landmarks file")

print("Frames:", len(frames))

# ==========================================
# VALIDATE MIXAMO FINGER BONES
# ==========================================

print("\n========== VALIDATE MIXAMO FINGER BONES ==========")

finger_bones = get_rig_bones(armature, side="Left")
for key, pose_bone in finger_bones.items():
    if key[1] in (2, 3):
        print("DRIVEN:", pose_bone.name)
    else:
        print("FOUND: ", pose_bone.name)

palm_axis, local_axes = rig_flexion_axis(armature, finger_bones)
print("Rig palm-width axis:", tuple(round(v, 5) for v in palm_axis))

# ==========================================
# CREATE ACTION
# ==========================================

if armature.animation_data:
    armature.animation_data_clear()

armature.animation_data_create()
action = bpy.data.actions.new("Letter_A_Test_Mixamo_Flexion")
armature.animation_data.action = action

# Neutral starting pose for the joints controlled by the new algorithm.
reset_finger_pose(finger_bones, frame_number=1)

# ==========================================
# RETARGET LEFT HAND
# ==========================================

print("\n========== CREATE FINGER ANIMATION ==========")

processed_frames = 0
last_frame_number = 1
angle_state = {}

for frame_index, frame_data in enumerate(frames):
    hand = frame_data.get("left_hand")
    if hand is None or len(hand) != 21:
        continue

    frame_number = int(frame_data.get("frame_index", frame_index)) + 1
    last_frame_number = max(last_frame_number, frame_number)

    if apply_finger_bending(
        armature,
        hand,
        frame_number,
        finger_bones,
        local_axes,
        angle_state,
    ):
        processed_frames += 1

        if processed_frames % 10 == 0:
            print("Processed hand frames:", processed_frames)

if processed_frames == 0:
    raise RuntimeError(
        "No valid left_hand frames found. Check the landmarks JSONL structure."
    )

# ==========================================
# ANIMATION SETTINGS
# ==========================================

scene = bpy.context.scene
scene.render.fps = FPS
scene.frame_start = 1
scene.frame_end = max(last_frame_number, 1)
scene.frame_set(1)

for fcurve in action.fcurves:
    for key in fcurve.keyframe_points:
        key.interpolation = "LINEAR"

# ==========================================
# SAVE BLEND
# ==========================================

print("\n========== SAVE BLEND ==========")
bpy.ops.wm.save_as_mainfile(filepath=str(OUTPUT_BLEND))
print("BLEND SAVED:", OUTPUT_BLEND)

# ==========================================
# EXPORT GLB
# ==========================================

print("\n========== EXPORT GLB ==========")
bpy.ops.export_scene.gltf(
    filepath=str(OUTPUT_GLB),
    export_format="GLB",
    export_animations=True,
    export_skins=True,
)
print("GLB EXPORTED:", OUTPUT_GLB)

print("\n========== COMPLETE ==========")
print("Processed hand frames:", processed_frames)
print("Animation:", action.name)
