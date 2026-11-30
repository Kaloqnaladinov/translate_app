"""Anatomical finger-flexion retargeting for the Mixamo man-idle rig.

The flexion axis is derived from the rig's own index-to-pinky knuckle direction.
Joint angles are measured from MediaPipe landmarks and applied in each bone's
local coordinate system. This deliberately replaces the old fingerN-segment.L
and hard-coded local-X rotation approach.
"""
import math
from mathutils import Quaternion, Vector


FINGER_LANDMARKS = {
    "Thumb":  [1, 2, 3, 4],
    "Index":  [5, 6, 7, 8],
    "Middle": [9, 10, 11, 12],
    "Ring":   [13, 14, 15, 16],
    "Pinky":  [17, 18, 19, 20],
}

# For the current left-hand recording, Index and Middle flex in the
# opposite direction to Ring and Pinky with the rig-derived axis.
FINGER_DIRECTION = {
    "Thumb": 1.0,
    "Index": -1.0,
    "Middle": -1.0,
    "Ring": 1.0,
    "Pinky": 1.0,
}

# Exponential smoothing: lower values are smoother but add more lag.
SMOOTHING_ALPHA = 0.35
ACTIVE_FINGERS = ("Index", "Middle", "Ring", "Pinky")


def landmark_vector(point):
    # Keep the coordinate conversion used by the existing recording pipeline.
    return Vector((
        float(point["x"]),
        float(point["z"]),
        -float(point["y"]),
    ))


def get_rig_bones(armature, side="Left"):
    """Resolve and validate all Mixamo finger bones for one hand."""
    result = {}
    missing = []

    for finger in FINGER_LANDMARKS:
        for segment in range(1, 5):
            name = f"mixamorig:{side}Hand{finger}{segment}"
            pose_bone = armature.pose.bones.get(name)
            if pose_bone is None:
                missing.append(name)
            else:
                result[(finger, segment)] = pose_bone

    if missing:
        raise RuntimeError(
            "Missing Mixamo finger bones:\n  " + "\n  ".join(missing)
        )

    return result


def rig_flexion_axis(armature, finger_bones):
    """Return the index-to-pinky axis in armature space and per-bone local axes."""
    index_rest = finger_bones[("Index", 1)].bone
    pinky_rest = finger_bones[("Pinky", 1)].bone

    across = pinky_rest.head_local - index_rest.head_local
    if across.length < 1e-7:
        raise RuntimeError("Cannot derive palm width axis from rig bone positions")

    across.normalize()
    local_axes = {}

    for finger in FINGER_LANDMARKS:
        for segment in (2, 3):
            rest_bone = finger_bones[(finger, segment)].bone
            local_axis = rest_bone.matrix_local.to_3x3().inverted() @ across
            if local_axis.length < 1e-7:
                raise RuntimeError(
                    f"Cannot derive local flexion axis for {rest_bone.name}"
                )
            local_axes[(finger, segment)] = local_axis.normalized()

    return across, local_axes


def signed_joint_angle(points, palm_axis):
    """Signed angle at the middle landmark, around the palm-width axis."""
    incoming = points[1] - points[0]
    outgoing = points[2] - points[1]

    if incoming.length < 1e-7 or outgoing.length < 1e-7:
        return 0.0

    incoming.normalize()
    outgoing.normalize()

    dot_value = max(-1.0, min(1.0, incoming.dot(outgoing)))
    signed_sine = incoming.cross(outgoing).dot(palm_axis)
    return math.atan2(signed_sine, dot_value)


def apply_finger_bending(armature, hand_landmarks, frame_number,
                         finger_bones, local_axes, angle_state=None):
    """Keyframe flexion joints with per-finger direction and temporal smoothing."""
    if hand_landmarks is None or len(hand_landmarks) != 21:
        return False

    points_by_finger = {
        finger: [landmark_vector(hand_landmarks[i]) for i in indices]
        for finger, indices in FINGER_LANDMARKS.items()
    }

    # MediaPipe: index MCP=5, pinky MCP=17. Direction matches the rig axis.
    palm_axis = (
        landmark_vector(hand_landmarks[17]) -
        landmark_vector(hand_landmarks[5])
    )
    if palm_axis.length < 1e-7:
        return False
    palm_axis.normalize()

    if angle_state is None:
        angle_state = {}

    for finger in ACTIVE_FINGERS:
        points = points_by_finger[finger]

        # Joint 1 maps to Mixamo segment 2; joint 2 maps to segment 3.
        for segment, joint_index in ((2, 1), (3, 2)):
            raw_angle = signed_joint_angle(
                points[joint_index - 1:joint_index + 2],
                palm_axis,
            )
            raw_angle *= FINGER_DIRECTION[finger]

            state_key = (finger, segment)
            previous = angle_state.get(state_key)
            angle = (
                raw_angle if previous is None
                else previous + SMOOTHING_ALPHA * (raw_angle - previous)
            )
            angle_state[state_key] = angle

            pose_bone = finger_bones[(finger, segment)]
            pose_bone.rotation_mode = "QUATERNION"
            pose_bone.rotation_quaternion = Quaternion(
                local_axes[(finger, segment)], angle
            )
            pose_bone.keyframe_insert(
                data_path="rotation_quaternion",
                frame=frame_number,
            )

    return True


def reset_finger_pose(finger_bones, frame_number=1):
    """Insert a neutral rotation key for every driven joint."""
    for finger in ACTIVE_FINGERS:
        for segment in (2, 3):
            bone = finger_bones[(finger, segment)]
            bone.rotation_mode = "QUATERNION"
            bone.rotation_quaternion = Quaternion((1.0, 0.0, 0.0, 0.0))
            bone.keyframe_insert(
                data_path="rotation_quaternion",
                frame=frame_number,
            )
