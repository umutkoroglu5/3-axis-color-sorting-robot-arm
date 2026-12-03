# Vision-Guided 3-Axis Robotic Arm

**Project status:** Completed hardware prototype (2026).

A desktop robotic arm prototype combining real-time color detection, camera-based object tracking and microcontroller-based servo control. Developed as a university robotics project using Python, OpenCV and Arduino Nano.

## Features

- Real-time red, green and blue color detection using HSV thresholding in OpenCV.
- Camera-based target tracking and serial communication between the computer and Arduino.
- PWM-based control of three arm axes and a separate gripper.
- Operator-controlled gripping for color-based pick-and-place demonstrations.

## System architecture

```mermaid
flowchart LR
    A[Webcam] --> B[Python / OpenCV]
    B --> C[HSV color detection and target tracking]
    C --> D[USB serial communication]
    D --> E[Arduino Nano]
    E --> F[Servo motors and gripper]
```

## Hardware

| Component | Role |
| --- | --- |
| Arduino Nano and sensor shield | Servo control |
| SG90 servo (1) | Base rotation |
| MG90S servos (3) | Shoulder, elbow and gripper |
| Webcam and computer | Image processing and control |
| Robotistan REX Discovery acrylic arm | Mechanical structure |
| External 5 V / 3 A power supply | Servo power |

## Software stack

Python, OpenCV, NumPy, PySerial, Arduino C++, serial communication and PWM servo control.

## Operating principle

The computer processes webcam frames in HSV color space, identifies the selected color target and sends control commands to the Arduino over a serial connection. The Arduino drives the servos within the calibrated mechanical limits. Gripper operation is triggered by the operator.

## Scope and limitations

This is a completed educational prototype, not an industrial robot or a fully autonomous sorting system. Grasping requires operator input, and reliable tracking depends on lighting, camera placement and mechanical calibration.

## Repository structure

- [Arduino firmware](arduino/robot_arm/robot_arm.ino)
- [Python vision controller](python/color_tracking.py)
- [Python dependencies](requirements.txt)
- [English project report](docs/project-report.md)

## Setup

1. Open the Arduino sketch in Arduino IDE and upload it to the Nano.
2. Connect the webcam and Nano to the computer. Use a suitable external servo supply with a common ground.
3. Install the Python dependencies: `python -m pip install -r requirements.txt`.
4. Set `PORT` and `CAMERA` in the Python controller to match your system.
5. Run `python python/color_tracking.py`.

Check mechanical clearances and calibrate drop zones before operating with objects. The software pause is not a power cutoff. Keep hands clear of moving parts.

## Controls

| Key | Action |
| --- | --- |
| Space | Toggle tracking |
| P | Start one pick-and-place sequence |
| 0 | Automatic color selection |
| 1 / 2 / 3 | Select red / green / blue |
| B | Test the selected drop zone without an object |
| R | Test shoulder and elbow retraction |
| X | Pause motion; servos remain powered |
| Q | Exit |

Automatic color selection does not mean fully autonomous sorting. The operator initiates each pick-and-place cycle. The published code uses the supplied final semi-autonomous configuration; the report also documents earlier experimental configurations.

The English source files translate identifiers, comments and interface messages. The diagnostic serial messages are translated consistently in both programs; use the paired versions. Physical hardware has not been retested after translation.

## Technical documentation and offline tests

![Conceptual wiring overview](docs/assets/wiring-overview.svg)

See the [hardware setup and serial protocol](docs/hardware-and-protocol.md) for pin assignments, calibration and command details.

Run the offline synthetic-image and controller tests with:

```bash
python -m unittest discover -s tests -v
```

These tests cover HSV detection, noise filtering, largest-target selection, occlusion handling and pick-and-place command generation. They do not verify physical motion, electrical safety or grasp success. Test execution has not yet been verified in this repository.
