"""Automated tests (no pytest needed):  python -m unittest discover -s tests -v"""
import io
import math
import sys
import unittest
from pathlib import Path
from types import SimpleNamespace

import numpy as np
from PIL import Image

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))

from modules import camera, garment, overlay, pose_detection  # noqa: E402
from modules.pose_detection import PoseDetectionError, PoseResult  # noqa: E402


def png_bytes(size=(200, 300), color=(120, 60, 30), mode="RGB"):
    buf = io.BytesIO()
    Image.new(mode, size, color).save(buf, format="PNG")
    return buf.getvalue()


def lm(x, y, v=1.0):
    return SimpleNamespace(x=x, y=y, visibility=v)


def fake_landmarks(ls=(0.6, 0.4), rs=(0.4, 0.4), vis=1.0):
    pts = [lm(0.5, 0.5, 0.0) for _ in range(33)]
    pts[pose_detection.LEFT_SHOULDER] = lm(*ls, vis)
    pts[pose_detection.RIGHT_SHOULDER] = lm(*rs, vis)
    pts[pose_detection.LEFT_HIP] = lm(0.58, 0.8)
    pts[pose_detection.RIGHT_HIP] = lm(0.42, 0.8)
    return pts


class UploadValidation(unittest.TestCase):          # TC-01, TC-02
    def test_valid_png(self):
        arr = camera.decode_image_bytes(png_bytes())
        self.assertEqual(arr.shape, (300, 200, 3))

    def test_valid_jpg(self):
        buf = io.BytesIO()
        Image.new("RGB", (64, 64), (10, 200, 30)).save(buf, format="JPEG")
        self.assertEqual(camera.decode_image_bytes(buf.getvalue()).shape, (64, 64, 3))

    def test_transparent_png_gets_white_background(self):
        arr = camera.decode_image_bytes(png_bytes(color=(0, 0, 0, 0), mode="RGBA"))
        self.assertTrue((arr == 255).all())

    def test_garbage_rejected(self):
        with self.assertRaises(camera.ImageInputError):
            camera.decode_image_bytes(b"this is not an image")

    def test_empty_rejected(self):
        with self.assertRaises(camera.ImageInputError):
            camera.decode_image_bytes(b"")

    def test_unsupported_format_rejected(self):
        buf = io.BytesIO()
        Image.new("RGB", (32, 32)).save(buf, format="GIF")
        with self.assertRaises(camera.ImageInputError):
            camera.decode_image_bytes(buf.getvalue())

    def test_large_image_downscaled(self):
        arr = camera.decode_image_bytes(png_bytes(size=(3000, 1500)))
        self.assertEqual(max(arr.shape[:2]), camera.MAX_SIDE)


class GarmentTests(unittest.TestCase):              # TC-06, FR-04/05
    def test_four_transparent_garments(self):
        gs = garment.list_garments()
        self.assertGreaterEqual(len(gs), 4)
        for label, path in gs.items():
            img = garment.load_garment(path)
            alpha = np.array(img)[..., 3]
            self.assertEqual(img.mode, "RGBA", label)
            self.assertEqual(alpha.min(), 0, f"{label} has no transparent pixels")
            self.assertEqual(alpha.max(), 255, f"{label} has no opaque pixels")

    def test_expected_colours_present(self):
        names = {p.stem for p in garment.list_garments().values()}
        for colour in ("black", "white", "red", "blue"):
            self.assertIn(f"tshirt_{colour}", names)

    def test_resize_preserves_aspect_ratio(self):
        img = Image.new("RGBA", (400, 300), (255, 0, 0, 255))
        for w in (50, 123, 800):
            out = garment.resize_garment(img, w)
            self.assertEqual(out.width, w)
            self.assertAlmostEqual(out.width / out.height, 400 / 300, delta=0.02)

    def test_bad_path_raises(self):
        with self.assertRaises(garment.GarmentError):
            garment.load_garment("does/not/exist.png")

    def test_width_scales_with_shoulders(self):
        w1 = garment.target_width_for_shoulders(100)
        w2 = garment.target_width_for_shoulders(200)
        self.assertAlmostEqual(w2 / w1, 2.0, delta=0.02)


class OverlayTests(unittest.TestCase):              # TC-07, FR-06/07
    def setUp(self):
        self.bg = np.full((100, 100, 3), 50, np.uint8)

    def test_opaque_pixels_replace_background(self):
        fg = np.zeros((10, 10, 4), np.uint8)
        fg[..., 0], fg[..., 3] = 200, 255
        out = overlay.alpha_blend(self.bg, fg, (20, 30))
        self.assertTrue((out[30:40, 20:30, 0] == 200).all())
        self.assertTrue((out[0:30] == 50).all())

    def test_transparent_pixels_keep_background(self):
        fg = np.zeros((10, 10, 4), np.uint8)
        fg[..., :3] = 255
        self.assertTrue((overlay.alpha_blend(self.bg, fg, (5, 5)) == self.bg).all())

    def test_half_alpha_blends(self):
        fg = np.zeros((4, 4, 4), np.uint8)
        fg[..., :3], fg[..., 3] = 250, 128
        out = overlay.alpha_blend(self.bg, fg, (0, 0))
        self.assertAlmostEqual(int(out[1, 1, 0]), 150, delta=2)

    def test_garment_partly_outside_is_cropped_not_crashing(self):
        fg = np.full((50, 50, 4), 255, np.uint8)
        for pos in [(-25, -25), (75, 75), (-49, 10), (99, 99)]:
            out = overlay.alpha_blend(self.bg, fg, pos)
            self.assertEqual(out.shape, self.bg.shape)

    def test_garment_fully_outside_unchanged(self):
        fg = np.full((10, 10, 4), 255, np.uint8)
        out = overlay.alpha_blend(self.bg, fg, (500, 500))
        self.assertTrue((out == self.bg).all())

    def test_input_not_modified(self):
        before = self.bg.copy()
        overlay.alpha_blend(self.bg, np.full((10, 10, 4), 255, np.uint8), (0, 0))
        self.assertTrue((self.bg == before).all())

    def test_generate_tryon_fits_shoulders(self):
        image = np.full((600, 400, 3), 128, np.uint8)
        pose = PoseResult(left_shoulder=(280.0, 200.0), right_shoulder=(120.0, 200.0))
        shirt = garment.load_garment(garment.list_garments()["Red"])
        out = overlay.generate_tryon(image, shirt, pose)
        changed = np.any(out != image, axis=2)
        self.assertEqual(out.shape, image.shape)
        self.assertTrue(changed.any())
        # shirt must be centred on the shoulder midpoint and start near the shoulder line
        ys, xs = np.nonzero(changed)
        self.assertAlmostEqual((xs.min() + xs.max()) / 2, 200, delta=15)
        self.assertLess(ys.min(), 200)
        self.assertGreater(ys.min(), 200 - 0.3 * 160)

    def test_generate_tryon_near_edge_does_not_crash(self):
        image = np.full((300, 300, 3), 90, np.uint8)
        pose = PoseResult(left_shoulder=(290.0, 20.0), right_shoulder=(150.0, 40.0))
        shirt = garment.load_garment(garment.list_garments()["Blue"])
        out = overlay.generate_tryon(image, shirt, pose, scale=1.5, auto_rotate=True)
        self.assertEqual(out.shape, image.shape)


class PoseLogicTests(unittest.TestCase):            # TC-05, TC-08
    def test_extracts_pixel_coordinates(self):
        pose = pose_detection.extract_pose(fake_landmarks(), 1000, 800)
        self.assertEqual(pose.left_shoulder, (600.0, 320.0))
        self.assertEqual(pose.right_shoulder, (400.0, 320.0))
        self.assertAlmostEqual(pose.shoulder_width, 200.0)
        self.assertEqual(pose.shoulder_center, (500.0, 320.0))
        self.assertAlmostEqual(pose.shoulder_angle_deg, 0.0)

    def test_tilted_shoulders_angle(self):
        pose = PoseResult(left_shoulder=(300.0, 150.0), right_shoulder=(100.0, 100.0))
        expected = math.degrees(math.atan2(50, 200))
        self.assertAlmostEqual(pose.shoulder_angle_deg, expected, places=3)

    def test_low_visibility_rejected(self):
        with self.assertRaises(PoseDetectionError):
            pose_detection.extract_pose(fake_landmarks(vis=0.2), 640, 480)

    def test_shoulder_outside_image_rejected(self):
        with self.assertRaises(PoseDetectionError):
            pose_detection.extract_pose(fake_landmarks(ls=(1.3, 0.4)), 640, 480)

    def test_tiny_person_rejected(self):
        with self.assertRaises(PoseDetectionError):
            pose_detection.extract_pose(fake_landmarks(ls=(0.51, 0.4), rs=(0.49, 0.4)), 640, 480)

    def test_blank_image_gives_graceful_error(self):
        try:
            detector = pose_detection.PoseDetector()
        except pose_detection.PoseBackendError as exc:
            self.skipTest(f"MediaPipe backend unavailable here: {exc}")
        try:
            with self.assertRaises(PoseDetectionError):
                detector.detect(np.full((480, 640, 3), 255, np.uint8))
        finally:
            detector.close()

    def test_bad_input_rejected_by_detector(self):
        try:
            detector = pose_detection.PoseDetector()
        except pose_detection.PoseBackendError as exc:
            self.skipTest(f"MediaPipe backend unavailable here: {exc}")
        with self.assertRaises(PoseDetectionError):
            detector.detect(np.zeros((10, 10), np.uint8))
        detector.close()


if __name__ == "__main__":
    unittest.main()
