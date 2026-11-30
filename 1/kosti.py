
import bpy
from pathlib import Path

# Път до 3D модела
MODEL = Path(r"C:\Users\Pmg\Desktop\app\assets\models\Athletic_man.glb")

print("\n========== MODEL CHECK ==========")

if not MODEL.exists():
    raise FileNotFoundError(f"Model not found: {MODEL}")

# Импортиране на GLB модела
bpy.ops.import_scene.gltf(filepath=str(MODEL))

print("\n========== ARMATURE BONES ==========")

found = False

for obj in bpy.context.scene.objects:
    if obj.type == "ARMATURE":
        found = True

        print(f"\n=== ARMATURE: {obj.name} ===")
        print(f"Total bones: {len(obj.data.bones)}")

        for bone in obj.data.bones:
            name = bone.name.lower()

            if any(word in name for word in [
                "shoulder", "arm", "elbow",
                "forearm", "wrist", "hand",
                "finger", "thumb", "index",
                "middle", "ring", "pinky"
            ]):
                print(bone.name)

if not found:
    print("ERROR: No ARMATURE found in the imported model.")

print("\n========== FINISHED ==========")
