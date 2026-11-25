"""MediaPipe Pose integration and shoulder landmark extraction.

Older MediaPipe releases (<= 0.10.14) ship the classic `mp.solutions.pose`
API. Newer releases removed it and only provide the Tasks API, which needs a
small model file; it is downloaded once into assets/models/ on first use.
Both backends are supported and return the same PoseResult.
"""
import math
import urllib.request
from dataclasses import dataclass
from pathlib import Path
from typing import Optional, Tuple

import cv2
import numpy as np

# MediaPipe landmark indices
LEFT_SHOULDER, RIGHT_SHOULDER, LEFT_HIP, RIGHT_HIP = 11, 12, 23, 24

MIN_VISIBILITY = 0.5          # both shoulders must be at least this visible
MIN_SHOULDER_FRACTION = 0.05  # shoulders narrower than 5% of image width = too far away

MODEL_PATH = Path(__file__).resolve().parent.parent / "assets" / "models" / "pose_landmarker_lite.task"
MODEL_URL = ("https://storage.googleapis.com/mediapipe-models/pose_landmarker/"
             "pose_landmarker_lite/float16/latest/pose_landmarker_lite.task")

Point = Tuple[float, float]


class PoseDetectionError(Exception):
    """No usable pose found. The message is safe to show to the user."""


class PoseBackendError(PoseDetectionError):
    """MediaPipe itself could not be started (missing model, no internet...)."""


@dataclass
class PoseResult:
    left_shoulder: Point      # person's left shoulder (appears on the image's right)
    right_shoulder: Point
    left_hip: Optional[Point] = None
    right_hip: Optional[Point] = None
    confidence: float = 1.0   # lowest shoulder visibility

    @property
    def shoulder_width(self) -> float:
        return math.dist(self.left_shoulder, self.right_shoulder)

    @property
    def shoulder_center(self) -> Point:
        return ((self.left_shoulder[0] + self.right_shoulder[0]) / 2.0,
                (self.left_shoulder[1] + self.right_shoulder[1]) / 2.0)

    @property
    def shoulder_angle_deg(self) -> float:
        """Tilt of the shoulder line in degrees (positive = right side of image lower)."""
        (x1, y1), (x2, y2) = sorted([self.left_shoulder, self.right_shoulder])
        angle = math.degrees(math.atan2(y2 - y1, x2 - x1))
        return max(-45.0, min(45.0, angle))


def extract_pose(landmarks, width: int, height: int) -> PoseResult:
    """Convert MediaPipe's normalised landmarks to a validated PoseResult."""
    ls, rs = landmarks[LEFT_SHOULDER], landmarks[RIGHT_SHOULDER]
    visibility = min(getattr(ls, "visibility", 1.0), getattr(rs, "visibility", 1.0))
    if visibility < MIN_VISIBILITY:
        raise PoseDetectionError(
            "Both shoulders must be clearly visible. Face the camera with your "
            "shoulders in frame and try again.")
    for lm in (ls, rs):
        if not (-0.02 <= lm.x <= 1.02 and -0.02 <= lm.y <= 1.02):
            raise PoseDetectionError(
                "A shoulder is outside the photo. Step back so both shoulders fit.")

    def px(lm) -> Point:
        return (lm.x * width, lm.y * height)

    result = PoseResult(
        left_shoulder=px(ls), right_shoulder=px(rs),
        left_hip=px(landmarks[LEFT_HIP]), right_hip=px(landmarks[RIGHT_HIP]),
        confidence=float(visibility))
    if result.shoulder_width < MIN_SHOULDER_FRACTION * width:
        raise PoseDetectionError(
            "The person looks too small or too far away. Move closer to the camera.")
    return result


class PoseDetector:
    """Wraps whichever MediaPipe pose backend is available."""

    def __init__(self, min_confidence: float = 0.5):
        try:
            import mediapipe as mp
        except ImportError as exc:
            raise PoseBackendError("MediaPipe is not installed. Run: pip install -r requirements.txt") from exc

        self._mp = mp
        self._legacy = None
        self._landmarker = None
        try:
            if hasattr(mp, "solutions") and hasattr(mp.solutions, "pose"):
                self._legacy = mp.solutions.pose.Pose(
                    static_image_mode=True, model_complexity=1,
                    min_detection_confidence=min_confidence)
            else:
                self._landmarker = self._create_landmarker(mp, min_confidence)
        except PoseDetectionError:
            raise
        except Exception as exc:
            raise PoseBackendError(f"Could not start MediaPipe Pose: {exc}") from exc

    @staticmethod
    def _create_landmarker(mp, min_confidence):
        from mediapipe.tasks.python import BaseOptions, vision

        if not MODEL_PATH.exists():
            MODEL_PATH.parent.mkdir(parents=True, exist_ok=True)
            try:
                urllib.request.urlretrieve(MODEL_URL, MODEL_PATH)
            except Exception as exc:
                MODEL_PATH.unlink(missing_ok=True)
                raise PoseBackendError(
                    "This MediaPipe version needs a pose model file and the download failed "
                    f"(no internet?). Download it from {MODEL_URL} and save it as {MODEL_PATH}. "
                    "Or install an older MediaPipe: pip install mediapipe==0.10.14") from exc
        options = vision.PoseLandmarkerOptions(
            base_options=BaseOptions(model_asset_path=str(MODEL_PATH)),
            running_mode=vision.RunningMode.IMAGE,
            num_poses=1,
            min_pose_detection_confidence=min_confidence)
        return vision.PoseLandmarker.create_from_options(options)

    def detect(self, image_rgb: np.ndarray) -> PoseResult:
        """Return shoulder landmarks for an RGB uint8 image or raise PoseDetectionError."""
        if image_rgb is None or image_rgb.ndim != 3 or image_rgb.shape[2] != 3:
            raise PoseDetectionError("Unsupported image format.")
        image_rgb = np.ascontiguousarray(image_rgb, dtype=np.uint8)
        h, w = image_rgb.shape[:2]

        if self._legacy is not None:
            res = self._legacy.process(image_rgb)
            landmarks = res.pose_landmarks.landmark if res.pose_landmarks else None
        else:
            mp_image = self._mp.Image(image_format=self._mp.ImageFormat.SRGB, data=image_rgb)
            res = self._landmarker.detect(mp_image)
            landmarks = res.pose_landmarks[0] if res.pose_landmarks else None

        if not landmarks:
            raise PoseDetectionError(
                "No person detected. Use a front-facing photo with your upper body "
                "and both shoulders visible, then try again.")
        return extract_pose(landmarks, w, h)

    def close(self):
        for backend in (self._legacy, self._landmarker):
            if backend is not None:
                backend.close()


def draw_pose_debug(image_rgb: np.ndarray, pose: PoseResult) -> np.ndarray:
    """Return a copy of the image with the shoulder landmarks drawn on it."""
    out = image_rgb.copy()
    radius = max(4, out.shape[1] // 120)
    pts = [(pose.left_shoulder, (0, 200, 0)), (pose.right_shoulder, (255, 140, 0))]
    cv2.line(out, tuple(map(int, pose.left_shoulder)), tuple(map(int, pose.right_shoulder)),
             (255, 255, 0), max(2, radius // 2))
    for (x, y), color in pts:
        cv2.circle(out, (int(x), int(y)), radius, color, -1)
    return out
