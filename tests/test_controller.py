"""Offline tests for the published vision and task controller."""
import importlib.util
from pathlib import Path
import unittest
import cv2
import numpy as np

path = Path(__file__).resolve().parents[1] / "python" / "color_tracking.py"
spec = importlib.util.spec_from_file_location("color_tracking", path)
controller = importlib.util.module_from_spec(spec)
spec.loader.exec_module(controller)

class VisionTests(unittest.TestCase):
    def test_three_colors(self):
        for color, hue in [("red", 0), ("red", 175), ("green", 60), ("blue", 115)]:
            with self.subTest(color=color, hue=hue):
                frame = np.zeros((100, 100, 3), dtype=np.uint8)
                frame[20:80, 20:80] = (hue, 255, 255)
                center, area, _ = controller.find_color(frame, color)
                self.assertIsNotNone(center)
                self.assertGreater(area, controller.MIN_AREA)
                self.assertEqual(center, (49, 49))

    def test_small_region_ignored(self):
        frame = np.zeros((100, 100, 3), dtype=np.uint8)
        frame[10:20, 10:20] = (60, 255, 255)
        center, area, _ = controller.find_color(frame, "green")
        self.assertIsNone(center)
        self.assertEqual(area, 0)

    def test_largest_color_selected(self):
        frame = np.zeros((150, 150, 3), dtype=np.uint8)
        frame[10:50, 10:50] = (0, 255, 255)
        frame[60:140, 60:140] = (60, 255, 255)
        color, _, _, _ = controller.largest_color(frame)
        self.assertEqual(color, "green")

    def test_occlusion_retains_position(self):
        tracker = controller.Tracker()
        self.assertTrue(tracker.update("red", 90, 40, 2000, 1))
        self.assertFalse(tracker.update("red", 100, 50, 500, 2))
        self.assertEqual((tracker.base, tracker.elbow), (90, 40))
        self.assertFalse(tracker.available(2 + controller.LOST_TIMEOUT + 1)[0])

    def test_task_contains_release_and_home(self):
        for color, zone in controller.DROP_ZONES.items():
            task = controller.create_task(90, 40, 0, color)
            commands = [cmd for _, cmd in task.steps]
            self.assertTrue(any(cmd.get("t") == zone["t"] and cmd.get("d") == zone["d"] for cmd in commands))
            self.assertTrue(any(cmd.get("g") == controller.GRIPPER_OPEN for cmd in commands))
            self.assertEqual(commands[-1]["o"], controller.HOME["o"])

if __name__ == "__main__":
    unittest.main()
