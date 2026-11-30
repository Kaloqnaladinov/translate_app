import bpy
from pathlib import Path

# Път до 3D модела
MODEL = Path(r"C:\Users\Pmg\Desktop\app\assets\models\Athletic_man.glb")

print("\\n========== MODEL CHECK ==========")

if not MODEL.exists():
    raise FileNotFoundError(f"Model not found: {MODEL}")

# Изчистваме сцената, за да няма дублирани ригове от предишно пускане.
bpy.ops.object.select_all(action="SELECT")
bpy.ops.object.delete(use_global=False)

# Импортиране на GLB модела
bpy.ops.import_scene.gltf(filepath=str(MODEL))

print("\\n========== ARMATURE / PARENTING DIAGNOSTIC ==========")

armatures = [obj for obj in bpy.context.scene.objects if obj.type == "ARMATURE"]

if not armatures:
    raise RuntimeError("No ARMATURE found in the imported model.")

KEYWORDS = (
    "shoulder", "arm", "elbow", "forearm", "wrist", "hand",
    "finger", "thumb", "index", "middle", "ring", "pinky"
)

for armature in armatures:
    print(f"\\n=== ARMATURE: {armature.name} ===")
    print(f"Total bones: {len(armature.data.bones)}")

    # Включваме костите на ръката и всички техни родители,
    # за да се види действителната йерархия.
    selected = set()
    for bone in armature.data.bones:
        if any(word in bone.name.lower() for word in KEYWORDS):
            current_bone = bone
            while current_bone is not None:
                selected.add(current_bone.name)
                current_bone = current_bone.parent

    for bone in armature.data.bones:
        if bone.name not in selected:
            continue

        parent_name = bone.parent.name if bone.parent else "<ROOT>"
        head = tuple(round(v, 4) for v in bone.head_local)
        tail = tuple(round(v, 4) for v in bone.tail_local)

        matrix = bone.matrix_local.to_3x3()
        x_axis = tuple(round(v, 4) for v in (matrix @ __import__("mathutils").Vector((1, 0, 0))))
        y_axis = tuple(round(v, 4) for v in (matrix @ __import__("mathutils").Vector((0, 1, 0))))
        z_axis = tuple(round(v, 4) for v in (matrix @ __import__("mathutils").Vector((0, 0, 1))))

        print(
            f"BONE: {bone.name} | PARENT: {parent_name} | "
            f"HEAD: {head} | TAIL: {tail}"
        )
        print(f"  REST AXES: X={x_axis} Y={y_axis} Z={z_axis}")

print("\\n========== OBJECT PARENTING ==========")
for obj in bpy.context.scene.objects:
    if obj.type in {"ARMATURE", "MESH"}:
        parent_name = obj.parent.name if obj.parent else "<NONE>"
        armature_modifiers = [
            modifier.object.name
            for modifier in obj.modifiers
            if modifier.type == "ARMATURE" and modifier.object
        ]
        print(
            f"OBJECT: {obj.name} | TYPE: {obj.type} | "
            f"PARENT: {parent_name} | ARMATURE MODIFIERS: {armature_modifiers}"
        )

print("\\n========== FINISHED ==========")
