
import bpy
from pathlib import Path

MODEL = Path(
    r"C:\Users\Pmg\Desktop\app\assets\models\man-idle.glb"
)

print("\n========== IMPORT MODEL ==========")

bpy.ops.import_scene.gltf(filepath=str(MODEL))

for armature in [
    obj for obj in bpy.context.scene.objects
    if obj.type == "ARMATURE"
]:
    print("\nARMATURE:", armature.name)
    print("TOTAL BONES:", len(armature.data.bones))

    print("\n========== HAND BONES ==========")

    for bone in armature.data.bones:
        name = bone.name.lower()

        if any(word in name for word in (
            "hand", "thumb", "index",
            "middle", "ring", "pinky",
            "finger"
        )):
            parent = (
                bone.parent.name
                if bone.parent else "<ROOT>"
            )

            print(
                f"{bone.name:45} "
                f"PARENT: {parent}"
            )

print("\n========== COMPLETE ==========")
