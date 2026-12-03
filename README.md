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

## Source code and demonstration

The final hardware prototype has been completed. The Python and Arduino source files, detailed setup instructions and demonstration media have not yet been published in this repository.
