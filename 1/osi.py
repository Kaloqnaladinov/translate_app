
import bpy
from mathutils import Vector
from pathlib import Path

MODEL = Path(r"C:\Users\Pmg\Desktop\app\assets\models\Athletic_man.glb")

bpy.ops.import_scene.gltf(filepath=str(MODEL))

armature = next(
    (obj for obj in bpy.context.scene.objects if obj.type == "ARMATURE"),
    None
)

if armature is None:
    raise RuntimeError("Armature not found")

print("\n========== BONE AXES ==========")

bone_names = [
    "wrist.L",
    "finger1-1.L", "finger1-2.L", "finger1-3.L",
    "finger2-1.L", "finger2-2.L", "finger2-3.L",
    "finger3-1.L", "finger3-2.L", "finger3-3.L",
    "finger4-1.L", "finger4-2.L", "finger4-3.L",
    "finger5-1.L", "finger5-2.L", "finger5-3.L"
]

for name in bone_names:
    bone = armature.data.bones.get(name)

    if bone is None:
        print("MISSING:", name)
        continue

    print(f"\n{name}")
    print("  Local X:", tuple(round(v, 4) for v in bone.x_axis))
    print("  Local Y:", tuple(round(v, 4) for v in bone.y_axis))
    print("  Local Z:", tuple(round(v, 4) for v in bone.z_axis))
    print("  Length:", round(bone.length, 4))

print("\n========== FINISHED ==========")
