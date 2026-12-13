import math
from collections.abc import Mapping
from typing import TypeAlias

Point2D: TypeAlias = tuple[float, float]
LandmarkMap: TypeAlias = Mapping[str, Point2D]


class InvalidAngleError(ValueError):
    pass


def calculate_angle(point_a: Point2D, point_b: Point2D, point_c: Point2D) -> float:
    vector_ba = (point_a[0] - point_b[0], point_a[1] - point_b[1])
    vector_bc = (point_c[0] - point_b[0], point_c[1] - point_b[1])

    magnitude_ba = math.hypot(*vector_ba)
    magnitude_bc = math.hypot(*vector_bc)
    if magnitude_ba == 0 or magnitude_bc == 0:
        raise InvalidAngleError("Cannot calculate an angle with duplicate points at the vertex.")

    dot_product = vector_ba[0] * vector_bc[0] + vector_ba[1] * vector_bc[1]
    cosine = dot_product / (magnitude_ba * magnitude_bc)
    if not math.isfinite(cosine):
        raise InvalidAngleError("The angle requires finite coordinates.")
    clamped_cosine = max(-1.0, min(1.0, cosine))

    return math.degrees(math.acos(clamped_cosine))


def kneeAngleBottom(landmarks: LandmarkMap) -> float:
    return calculate_angle(landmarks["hip"], landmarks["knee"], landmarks["ankle"])


def hipAngleTop(landmarks: LandmarkMap) -> float:
    return calculate_angle(landmarks["shoulder"], landmarks["hip"], landmarks["knee"])


def torsoAngle(landmarks: LandmarkMap) -> float:
    hip = landmarks["hip"]
    shoulder = landmarks["shoulder"]
    delta_x = shoulder[0] - hip[0]
    delta_y = shoulder[1] - hip[1]
    if not math.isfinite(delta_x) or not math.isfinite(delta_y):
        raise InvalidAngleError("The torso angle requires finite coordinates.")
    if delta_x == 0 and delta_y == 0:
        raise InvalidAngleError("Cannot calculate torso angle with duplicate hip and shoulder points.")

    raw_angle = abs(math.degrees(math.atan2(delta_y, delta_x)))
    return min(raw_angle, 180 - raw_angle)


def shoulderAngle(landmarks: LandmarkMap) -> float:
    return calculate_angle(landmarks["hip"], landmarks["shoulder"], landmarks["elbow"])


def elbowAngle(landmarks: LandmarkMap) -> float:
    return calculate_angle(landmarks["shoulder"], landmarks["elbow"], landmarks["wrist"])


def calculate_fit_angles(
    bottom_landmarks: LandmarkMap,
    top_landmarks: LandmarkMap,
    stable_landmarks: LandmarkMap,
) -> dict[str, float]:
    return {
        "kneeAngleBottom": kneeAngleBottom(bottom_landmarks),
        "hipAngleTop": hipAngleTop(top_landmarks),
        "torsoAngle": torsoAngle(stable_landmarks),
        "shoulderAngle": shoulderAngle(stable_landmarks),
        "elbowAngle": elbowAngle(stable_landmarks),
    }
