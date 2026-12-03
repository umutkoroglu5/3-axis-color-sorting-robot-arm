"""Semi-autonomous color sorting robotic arm (D6 unused).
Automatically tracks red, green or blue objects; P initiates a pick-and-place cycle.
Space toggles tracking, 0 selects automatic color, 1/2/3 select red/green/blue,
B tests the selected drop zone, R tests retraction, X pauses (power remains on),
Q exits. Install: pip install opencv-python numpy pyserial
"""
import time
from itertools import count
import cv2
import numpy as np
import serial

PORT = "COM3"
BAUD = 115200
CAMERA = 1  # 0 = laptop camera; 1 = external webcam
BASE_RANGE = (140, 40)
MAX_ELBOW = 90
ELBOW_RANGE = (MAX_ELBOW, 0)
ANGLE_THRESHOLD = 2
SEND_INTERVAL = 0.05
MIN_AREA = 800
AREA_RATIO = 0.6  # Retain the last position during partial occlusion.
LOST_TIMEOUT = 15
DEBUG = True
HOME = {"t": 90, "g": 0, "o": 20, "d": 0}
GRIPPER_TRACK = 90
GRIPPER_OPEN = 135
GRIPPER_CLOSED = 0
SHOULDER_LOW = 0
PICK_MARGIN = 0
TRACK_MARGIN = 3
LIFT_MARGIN = 5
STEP_TAGS = count(1)
# Calibrate drop zones for the workspace; test with B before picking objects.
DROP_ZONES = {
    "red": {"t": 165, "d": 15, "o": 25},
    "green": {"t": 180, "d": 15, "o": 25},
    "blue": {"t": 15, "d": 15, "o": 25},
}
ARM_SPEED = 45
GRIPPER_SPEED = 20
ACK_TIMEOUT = 20
SIM_STEP = 1.0
COLORS = {
    "red": [((0, 120, 70), (10, 255, 255)), ((165, 120, 70), (180, 255, 255))],
    "green": [((40, 80, 70), (80, 255, 255))],
    "blue": [((100, 120, 70), (130, 255, 255))],
}
COLOR_KEYS = {ord("1"): "red", ord("2"): "green", ord("3"): "blue"}
COLOR_BGR = {"red": (0, 0, 255), "green": (0, 200, 0), "blue": (255, 100, 0)}

def connect_nano():
    try:
        nano = serial.Serial(PORT, BAUD, timeout=0.1)
        time.sleep(2)
        print(f"Connected to Nano: {PORT}")
        return nano
    except serial.SerialException as error:
        print(f"Could not connect to Nano ({error}). Vision-only mode.")
        return None

def send_command(nano, axis, angle):
    """Send a tracking command without waiting."""
    if DEBUG:
        print(f"sent: {axis}{angle}")
    if nano is not None:
        nano.write(f"{axis}{angle}\n".encode())

class Tracker:
    """Retain the target color, last valid angles and visible area."""
    def __init__(self):
        self.reset()

    def reset(self):
        self.color = None
        self.base = None
        self.elbow = None
        self.reference_area = 0.0
        self.last_seen = None

    def update(self, color, base, elbow, area, now):
        self.last_seen = now
        # Slowly decay the reference area so a transient peak does not persist.
        self.reference_area = max(float(area), self.reference_area * 0.9995)
        if area < AREA_RATIO * self.reference_area:
            return False
        self.color = color
        self.base, self.elbow = base, elbow
        return True

    def available(self, now):
        if self.base is None:
            return False, "No object seen yet. Show an object to the camera first."
        if now - self.last_seen > LOST_TIMEOUT:
            return False, (f"Object unseen for more than {LOST_TIMEOUT} seconds. "
                           "Show the object to the camera again.")
        return True, ""

class Task:
    """Advance the motion sequence each frame without freezing the display."""
    def __init__(self, steps):
        self.steps = steps
        self.i = 0
        self.sent = False
        self.start = 0.0
        self.tag = None
        self.error = False

    @property
    def description(self):
        return self.steps[min(self.i, len(self.steps) - 1)][0]

    def advance(self, nano):
        if self.i >= len(self.steps):
            return True
        description, commands = self.steps[self.i]
        now = time.time()
        if not self.sent:
            print(f"  -> {description}: {commands}")
            if nano is not None:
                nano.reset_input_buffer()
                self.tag = next(STEP_TAGS)
                message = "".join(f"{k}{v}\n" for k, v in commands.items())
                nano.write((message + f"a{self.tag}\n").encode())
            self.sent = True
            self.start = now
            return False
        done = False
        if nano is None:
            done = now - self.start > SIM_STEP
        else:
            while nano.in_waiting:
                line = nano.readline().decode(errors="ignore").strip()
                if line.startswith("command_angles"):
                    print("  Nano (not physical measurements):", line)
                if line == f"ok {self.tag}":
                    done = True
            if not done and now - self.start > ACK_TIMEOUT:
                print("Error: Nano did not acknowledge movement. Task stopped.")
                nano.write(b"s\n")
                self.error = True
                return True
        if done:
            self.i += 1
            self.sent = False
        return self.i >= len(self.steps)

def create_task(base, elbow, shoulder_margin, color):
    """Pick the object and place it in the color-specific drop zone."""
    b = DROP_ZONES[color]
    return Task([
        ("Approach object (gripper open)", {"v": ARM_SPEED, "m": TRACK_MARGIN, "o": HOME["o"], "t": base, "d": elbow, "g": GRIPPER_TRACK}),
        ("Lower shoulder", {"v": ARM_SPEED, "m": shoulder_margin, "o": SHOULDER_LOW}),
        ("Close gripper", {"v": GRIPPER_SPEED, "g": GRIPPER_CLOSED}),
        ("Raise shoulder", {"v": ARM_SPEED, "m": LIFT_MARGIN, "o": HOME["o"]}),
        ("Retract elbow and shoulder together", {"m": 0, "o": HOME["o"], "d": HOME["d"]}),
        ("Return to home base angle", {"t": HOME["t"]}),
        ("Raise to carrying height", {"m": LIFT_MARGIN}),
        (f"Move to {color} zone", {"t": b["t"], "d": b["d"]}),
        ("Lower to drop height", {"m": 0, "o": b["o"]}),
        ("Open gripper (release)", {"v": GRIPPER_SPEED, "g": GRIPPER_OPEN}),
        ("Raise shoulder", {"v": ARM_SPEED, "m": LIFT_MARGIN, "o": HOME["o"]}),
        ("Approach home position", {"t": HOME["t"], "d": HOME["d"], "g": HOME["g"]}),
        ("Return home", {"m": 0, "o": HOME["o"]}),
    ])

def retraction_test():
    """Retract shoulder and elbow without changing base or gripper."""
    return Task([
        ("Retraction test", {"v": ARM_SPEED, "m": 0, "o": HOME["o"], "d": HOME["d"]}),
    ])

def zone_test(color):
    """Test the drop zone without an object."""
    b = DROP_ZONES[color]
    return Task([
        ("Raise shoulder", {"v": ARM_SPEED, "m": LIFT_MARGIN, "o": HOME["o"]}),
        (f"Move to {color} zone", {"t": b["t"], "d": b["d"]}),
        ("Drop height", {"m": 0, "o": b["o"]}),
        ("Raise shoulder", {"m": LIFT_MARGIN, "o": HOME["o"]}),
        ("Approach home position", {"t": HOME["t"], "d": HOME["d"]}),
        ("Return home", {"m": 0, "o": HOME["o"], "g": HOME["g"]}),
    ])

def find_color(hsv, color):
    """Return the largest region of a color: centroid, area, mask."""
    mask = None
    for lower, upper in COLORS[color]:
        part = cv2.inRange(hsv, np.array(lower), np.array(upper))
        mask = part if mask is None else cv2.bitwise_or(mask, part)
    mask = cv2.morphologyEx(mask, cv2.MORPH_OPEN, np.ones((5, 5), np.uint8))
    contours, _ = cv2.findContours(mask, cv2.RETR_EXTERNAL, cv2.CHAIN_APPROX_SIMPLE)
    if not contours:
        return None, 0, mask
    largest = max(contours, key=cv2.contourArea)
    area = cv2.contourArea(largest)
    if area < MIN_AREA:
        return None, 0, mask
    m = cv2.moments(largest)
    return (int(m["m10"] / m["m00"]), int(m["m01"] / m["m00"])), area, mask

def largest_color(hsv):
    """Select the largest red, green or blue object; return color, centroid, area, combined mask."""
    best_color, best_point, best_area = None, None, 0
    combined = None
    for color in COLORS:
        point, area, mask = find_color(hsv, color)
        combined = mask if combined is None else cv2.bitwise_or(combined, mask)
        if point is not None and area > best_area:
            best_color, best_point, best_area = color, point, area
    return best_color, best_point, best_area, combined

def progress_bar(frame, ratio):
    h, w = frame.shape[:2]
    cv2.rectangle(frame, (10, h - 30), (w - 10, h - 12), (60, 60, 60), -1)
    cv2.rectangle(frame, (10, h - 30), (10 + int((w - 20) * ratio), h - 12), (0, 200, 0), -1)

def main():
    print("\nROBOT ARM - COLOR SORTING\nClick the camera window.\nSPACE: tracking | P: pick and place | X: pause | Q: exit\n0: auto | 1: red | 2: green | 3: blue\nB: drop-zone test | R: retraction test\nPress SPACE to restart tracking after each task.\n")
    nano = connect_nano()
    cap = cv2.VideoCapture(CAMERA)
    if not cap.isOpened():
        print("Camera could not be opened. Try changing CAMERA.")
        if nano is not None:
            nano.close()
        cap.release()
        return
    manual_color = None
    tracking = False
    task = None
    tracker = Tracker()
    last_send = 0.0
    sent_base = None
    sent_elbow = None
    while True:
        ok, frame = cap.read()
        if not ok:
            break
        now = time.time()
        hsv = cv2.cvtColor(cv2.GaussianBlur(frame, (7, 7), 0), cv2.COLOR_BGR2HSV)
        wanted = manual_color or tracker.color
        if wanted is None:
            color, point, area, mask = largest_color(hsv)
        else:
            color = wanted
            point, area, mask = find_color(hsv, wanted)
        if task is None and nano is not None and nano.in_waiting:
            nano.reset_input_buffer()
        if point is not None:
            cx, cy = point
            height, width = frame.shape[:2]
            base = int(np.interp(cx, [0, width], BASE_RANGE))
            elbow = int(np.interp(cy, [0, height], ELBOW_RANGE))
            valid = False
            if task is None:
                valid = tracker.update(color, base, elbow, area, now)
            point_color = COLOR_BGR[color] if valid else (0, 165, 255)
            cv2.circle(frame, (cx, cy), 8, point_color, -1)
            cv2.putText(frame, f"{color} ({cx},{cy}) t{base} d{elbow}",
                        (cx + 10, cy), cv2.FONT_HERSHEY_SIMPLEX, 0.6, point_color, 2)
            if valid and tracking and now - last_send > SEND_INTERVAL:
                if sent_base is None and sent_elbow is None:
                    send_command(nano, "m", TRACK_MARGIN)
                    send_command(nano, "o", HOME["o"])
                if sent_base is None or abs(base - sent_base) >= ANGLE_THRESHOLD:
                    send_command(nano, "t", base)
                    sent_base = base
                if sent_elbow is None or abs(elbow - sent_elbow) >= ANGLE_THRESHOLD:
                    send_command(nano, "d", elbow)
                    sent_elbow = elbow
                last_send = now
        elif tracker.base is not None and task is None:
            cv2.putText(frame, f"Object hidden - holding last position: {tracker.color} t{tracker.base} d{tracker.elbow}",
                        (10, 85), cv2.FONT_HERSHEY_SIMPLEX, 0.6, (0, 255, 255), 2)
        if task is not None:
            done = task.advance(nano)
            if done:
                print("Task stopped." if task.error else "Sequence complete.")
                task = None
                tracking = False
                tracker.reset()
                sent_base = sent_elbow = None
            else:
                cv2.putText(frame, f"STEP {task.i + 1}/{len(task.steps)}: {task.description}",
                            (10, 85), cv2.FONT_HERSHEY_SIMPLEX, 0.8, (0, 0, 255), 2)
                cv2.putText(frame, "x = pause (power remains on)", (10, 110),
                            cv2.FONT_HERSHEY_SIMPLEX, 0.5, (0, 0, 255), 1)
                progress_bar(frame, task.i / len(task.steps))
        status = "ON" if tracking else "OFF"
        mode = manual_color if manual_color else "auto"
        lock = f" (target: {tracker.color})" if tracker.color else ""
        cv2.putText(frame, f"color: {mode}{lock} | tracking: {status}",
                    (10, 25), cv2.FONT_HERSHEY_SIMPLEX, 0.6, (255, 255, 255), 2)
        cv2.putText(frame, "p pick | r retract | b zone | x pause | space track | 0 auto 1 red 2 green 3 blue | q quit",
                    (10, 50), cv2.FONT_HERSHEY_SIMPLEX, 0.45, (255, 255, 255), 1)
        cv2.imshow("Frame", frame)
        cv2.imshow("Mask", mask)
        key = cv2.waitKey(1) & 0xFF
        if key == ord("q"):
            break
        elif key == ord("x"):
            if nano is not None:
                nano.write(b"s\n")
            print("Motion paused (servos remain powered).")
            task = None
            tracking = False
            tracker.reset()
            sent_base = sent_elbow = None
        elif task is not None:
            pass
        elif key == ord("0"):
            manual_color = None
            tracker.reset()
            sent_base = sent_elbow = None
        elif key in COLOR_KEYS:
            manual_color = COLOR_KEYS[key]
            tracker.reset()
            sent_base = sent_elbow = None
        elif key == ord(" "):
            tracking = not tracking
            if tracking:
                send_command(nano, "g", GRIPPER_TRACK)
            tracker.reset()
            sent_base = sent_elbow = None
        elif key == ord("r"):
            tracking = False
            tracker.reset()
            sent_base = sent_elbow = None
            task = retraction_test()
        elif key == ord("b"):
            if manual_color is None:
                print("Select a color with 1/2/3 before pressing B.")
            else:
                print(f"Testing {manual_color} drop zone: {DROP_ZONES[manual_color]}")
                task = zone_test(manual_color)
        elif key == ord("p"):
            if not tracking:
                print("Enable tracking with SPACE first.")
            else:
                available, message = tracker.available(now)
                if not available:
                    print(message)
                else:
                    print(f"Pick and place started ({tracker.color}: t{tracker.base} d{tracker.elbow} -> "
                          f"{tracker.color} zone).")
                    task = create_task(tracker.base, tracker.elbow, PICK_MARGIN, tracker.color)
    cap.release()
    cv2.destroyAllWindows()
    if nano is not None:
        nano.write(b"s\n")
        nano.close()

if __name__ == "__main__":
    main()
