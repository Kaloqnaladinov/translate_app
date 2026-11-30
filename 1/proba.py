import bpy
import json
import math
from pathlib import Path
from mathutils import Vector

# ==========================================
# PATHS
# ==========================================

ROOT = Path(r"C:\Users\Pmg\Desktop\app")

MODEL = ROOT / "assets" / "models" / "Athletic_man.glb"
LANDMARKS = ROOT / "dataset" / "processed" / "letters__Sofi_а.landmarks.jsonl"

OUTPUT_BLEND = ROOT / "1" / "test_letter_a_3.blend"
OUTPUT_GLB = ROOT / "1" / "test_letter_a_3.glb"

OUTPUT_BLEND.parent.mkdir(parents=True, exist_ok=True)

FPS = 30

# ==========================================
# FINGER BEND CONTROL
# ==========================================

# Direction for each finger:
#   1.0  = keep the current bend direction
#  -1.0  = reverse the bend direction
#
# MediaPipe finger numbers:
#   1 = thumb, 2 = index, 3 = middle,
#   4 = ring, 5 = pinky
#
# To reverse ONLY the index finger, change 2 to -1.0.
FINGER_BEND_DIRECTION = {
    1: 1.0,
    2: 1.0,
    3: 1.0,
    4: 1.0,
    5: 1.0,
}

# MediaPipe landmark groups:
# Thumb, Index, Middle, Ring, Pinky
FINGERS = {
    1: [1, 2, 3, 4],
    2: [5, 6, 7, 8],
    3: [9, 10, 11, 12],
    4: [13, 14, 15, 16],
    5: [17, 18, 19, 20],
}

# ==========================================
# LOAD MODEL
# ==========================================

print("\n========== IMPORT MODEL ==========")

if not MODEL.exists():
    raise FileNotFoundError(MODEL)

bpy.ops.import_scene.gltf(filepath=str(MODEL))

armatures = [
    obj for obj in bpy.context.scene.objects
    if obj.type == "ARMATURE"
]

if len(armatures) != 1:
    raise RuntimeError(
        f"Expected 1 armature, found {len(armatures)}"
    )

armature = armatures[0]
print("Armature:", armature.name)

# ==========================================
# LOAD LANDMARKS
# ==========================================

print("\n========== LOAD LANDMARKS ==========")

frames = []

with LANDMARKS.open("r", encoding="utf-8") as file:
    for line in file:
        item = json.loads(line)

        if item.get("record_type") == "frame":
            frames.append(item)

if not frames:
    raise RuntimeError("No frames found")

print("Frames:", len(frames))

# ==========================================
# CREATE ACTION
# ==========================================

if armature.animation_data:
    armature.animation_data_clear()

armature.animation_data_create()

action = bpy.data.actions.new("Letter_A_Test")
armature.animation_data.action = action

for pb in armature.pose.bones:
    pb.rotation_mode = "XYZ"

# ==========================================
# HELPERS
# ==========================================

def landmark_vector(point):
    """
    Convert MediaPipe camera coordinates
    into a consistent 3D coordinate convention.
    """
    return Vector((
        float(point["x"]),
        float(point["z"]),
        -float(point["y"])
    ))


def signed_bend(points, axis):
    """
    Calculate signed angle between two
    consecutive finger segments.
    """
    a = landmark_vector(points[1]) - landmark_vector(points[0])
    b = landmark_vector(points[2]) - landmark_vector(points[1])

    if a.length < 1e-7 or b.length < 1e-7:
        return 0.0

    a.normalize()
    b.normalize()

    cross = a.cross(b)
    angle = math.atan2(
        cross.length,
        max(-1.0, min(10.0, a.dot(b)))
    )

    sign = 1.0 if cross.dot(axis) >= 0 else -1.0

    return max(-1.4, min(1.4, angle * sign))


def get_finger_bone(number, segment):
    name = f"finger{number}-{segment}.L"
    return armature.pose.bones.get(name)


# ==========================================
# VALIDATE BONES
# ==========================================

print("\n========== VALIDATE FINGER BONES ==========")

finger_bones = {}

for number in FINGERS:
    for segment in (2, 3):
        bone = get_finger_bone(number, segment)

        if bone is None:
            raise RuntimeError(
                f"Missing bone: finger{number}-{segment}.L"
            )

        finger_bones[(number, segment)] = bone
        print("OK:", bone.name)

# ==========================================
# INITIAL POSE
# ==========================================

for bone in finger_bones.values():
    bone.rotation_euler = (0.0, 0.0, 0.0)
    bone.keyframe_insert(
        data_path="rotation_euler",
        frame=1
    )

# ==========================================
# RETARGET HAND
# ==========================================

print("\n========== CREATE ANIMATION ==========")

detected_frames = 0

for frame_data in frames:

    hand = frame_data.get("left_hand")

    if hand is None or len(hand) != 21:
        continue

    frame_number = int(frame_data["frame_index"]) + 1

    for number, indices in FINGERS.items():

        points = [hand[i] for i in indices]

        # Two joints can be estimated from
        # the three finger segments.
        for segment in (2, 3):

            bone = finger_bones[(number, segment)]

            # Use the bone's rest local X axis
            # as the approximate flexion axis.
            axis = (
                bone.bone.matrix_local.to_3x3()
                @ Vector((1.0, 0.0, 0.0))
            ).normalized()

            if segment == 2:
                angle = signed_bend(points, axis)
            else:
                reversed_points = [
                    points[1],
                    points[2],
                    points[3],
                ]

                angle = signed_bend(
                    reversed_points,
                    axis 
                )

            # Reverse or preserve direction per finger.
            # The original bend-angle calculation is unchanged.
            direction = FINGER_BEND_DIRECTION.get(number, 1.0)
            angle *= direction

            bone.rotation_euler.x = angle

            bone.keyframe_insert(
                data_path="rotation_euler",
                frame=frame_number
            )

    detected_frames += 1

    if detected_frames % 10 == 0:
        print(
            "Processed hand frames:",
            detected_frames
        )

if detected_frames == 0:
    raise RuntimeError("No detected hand frames")

# ==========================================
# ANIMATION SETTINGS
# ==========================================

scene = bpy.context.scene

scene.render.fps = FPS
scene.frame_start = 1
scene.frame_end = len(frames)

scene.frame_set(1)

# Linear interpolation for frame-by-frame motion.
for fcurve in action.fcurves:
    for key in fcurve.keyframe_points:
        key.interpolation = "LINEAR"

# ==========================================
# SAVE BLEND
# ==========================================

print("\n========== SAVE BLEND ==========")

bpy.ops.wm.save_as_mainfile(
    filepath=str(OUTPUT_BLEND)
)

print("BLEND SAVED:", OUTPUT_BLEND)

# ==========================================
# EXPORT GLB
# ==========================================

print("\n========== EXPORT GLB ==========")

bpy.ops.export_scene.gltf(
    filepath=str(OUTPUT_GLB),
    export_format="GLB",
    export_animations=True,
    export_skins=True
)

print("GLB EXPORTED:", OUTPUT_GLB)

print("\n========== COMPLETE ==========")
print("Detected hand frames:", detected_frames)
print("Animation:", action.name)
