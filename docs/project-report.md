# Robotic Arm Project Report

**December 2026 — Computer Vision and Robotics Application**

## Contents

1. Introduction
2. Hardware and Software
3. Color Detection from Camera Images
4. Robotic Arm Control and Sorting
5. Development Process and Challenges
6. Tests and Observations
7. Conclusions and Evaluation
8. References and Appendices

### Project summary

In this project, webcam images were processed to detect red, green and blue objects. Object coordinates were converted into servo angles, and the robotic arm was controlled through an Arduino Nano. Development addressed power supply, servo calibration, gripping height and retraction problems. An optional autonomous operating mode was also explored alongside operator-controlled operation.

### Scope

The system uses four active servos. The autonomous mode has not been validated on physical hardware.

> Publication note: This English translation documents the original December 2026 report, including experimental configurations. The source code published in this repository is the supplied semi-autonomous version. It does not contain the experimental A-key autonomous mode. See the configuration notes in Section 4 for differences between the original report and the published code.

## 1. Introduction

We developed a system that sorts objects by color using a Robotistan REX Discovery acrylic robotic arm kit. Images of objects in the workspace were captured with a webcam and processed on a computer. The detected color and position information was used to guide the arm.

### 1.1 Project objectives and scope

Our objective was to combine image processing and robotic arm motion in a single application. We built a prototype that recognizes red, green and blue objects, approaches them, grips them and carries them to their designated color zones. In addition to software development, we worked on the mechanical assembly and external power supply.

### 1.2 General operating principle

| Stage | Function |
| --- | --- |
| Webcam | Captures an overhead view of the workspace. |
| Python and OpenCV | Creates color masks and calculates the object centroid and target angles. |
| USB serial communication | Transmits commands to the Arduino at 115200 baud. |
| Arduino Nano | Constrains servo commands and manages gradual movement. |
| Robotic arm | Grips the object, transports it to its designated zone and releases it. |

In semi-autonomous mode, tracking is automatic and the operator initiates gripping. In the experimental autonomous mode, a task starts automatically when a stationary target is detected within a defined pickup area.

## 2. Hardware and Software

### 2.1 Acrylic arm, gripper and servo motors

| Hardware | Purpose |
| --- | --- |
| REX Discovery acrylic robotic arm | Parallel-link mechanism and gripper. |
| Arduino Nano and Sensor Shield | Servo signals and connections. |
| Two SG90 and two MG90S servos | Base, gripper, shoulder and elbow (configuration documented in the initial team report). |
| Samsung 5 V / 3 A adapter | External servo power supply. |
| Webcam and computer | Image acquisition and processing. |
| Rubber bands | Experiments with mechanical retraction assistance. |

*Figure 1 in the original report: Representative illustrations generated from photographs of the robotic arm.*

### 2.2 Webcam

The camera was positioned perpendicular to the workspace. The team report recorded a mounting height of 40 cm and a distance of 7 cm from the center of the robot.

### 2.3 Image processing software

Python, OpenCV, NumPy and PySerial were used. Servo control on the Arduino side was implemented using Servo.h. The original report referred to the experimental files `renk_takip_otonom.py` and `robot_kol_otonom.ino`. The supplied semi-autonomous files are published here as `python/color_tracking.py` and `arduino/robot_arm/robot_arm.ino`.

## 3. Color Detection from Camera Images

### 3.1 Camera placement and image acquisition

Live images are acquired from the camera. A 7 × 7 Gaussian blur is applied to the BGR image, which is then converted to HSV color space. H denotes hue, S saturation and V value (brightness).

### 3.2 Identifying object color

OpenCV's inRange function creates masks for red, green and blue. Red is represented by two intervals because it occurs at both ends of the HSV hue range.

| Color | H | S | V |
| --- | --- | --- | --- |
| Red | 0–10 / 165–180 | 120–255 | 70–255 |
| Green | 40–80 | 80–255 | 70–255 |
| Blue | 100–130 | 120–255 | 70–255 |

*Table 1. HSV thresholds in the supplied code. OpenCV hue values range from 0 to 179; 180 is the upper threshold used in the code. Local implementation of a proposed wider blue range was not verified.*

### 3.3 Calculating the object centroid

A 5 × 5 morphological opening removes small noise. Regions with contour areas below 800 square pixels are discarded. The object's centroid is calculated using image moments. The last valid position is retained when the object is partially occluded. In the experimental autonomous mode, visibility and positional stability are checked before automatically initiating a task.

*Figure 2 in the original report: Actual blue and green object tracking screenshots captured during development.*

## 4. Robotic Arm Control and Sorting

### 4.1 Servo calibration and target selection

| Axis | Pin | Original report command range | Initial angle |
| --- | --- | --- | --- |
| Base | D8 | 0–180° | 90° |
| Gripper | D9 | 0–90° | 0° |
| Shoulder | D10 | 0–90° | 20° |
| Elbow | D11 | 0–90° | 0° |

Image X and Y coordinates are mapped to 140°–40° for the base and 90°–0° for the elbow, respectively. The Nano reduces the risk of ground collision by applying a minimum shoulder angle dependent on the elbow angle. This software safeguard cannot guarantee prevention of mechanical jams.

| Elbow range | Minimum shoulder angle |
| --- | --- |
| 0–50° | 20° |
| 51–55° | 25° |
| 56–65° | 35° |
| 66–75° | 45° |
| 76–80° | 65° |
| 81–90° | 75° |

The safety table is supplemented by shoulder margins of 3° during tracking, 0° during gripping and 5° during lifting.

| Color | Base (original report) | Elbow | Shoulder |
| --- | --- | --- | --- |
| Red | 45° | 15° | 25° |
| Green | 30° | 15° | 25° |
| Blue | 15° | 15° | 25° |

Drop positions can be adjusted to the workspace.

**Published code configuration:** The supplied firmware permits gripper angles of 0–135°. The Python controller opens the gripper to 90° for tracking and 135° for release. Its red, green and blue drop-zone base angles are 165°, 180° and 15°, respectively; elbow and shoulder values are 15° and 25°. These differ from the historical report values above.

### 4.2 Gripping, transporting and releasing the object

When tracking starts, the gripper opens to 90°. During gripping, the shoulder lowers, the gripper closes to 0°, and the arm lifts the object. The shoulder and elbow retract together; the arm then moves to the designated color zone, releases the object and returns home. The Arduino acknowledges completion of movement commands. Because there is no physical position sensor, acknowledgment does not guarantee successful gripping.

### 4.3 Semi-autonomous and autonomous operating modes

In semi-autonomous mode, Space enables tracking and P starts a single pick-and-place task. In the experimental autonomous mode described in the original report, A enables automatic operation and the user selects a pickup region in the camera view. A task starts when a target remains visible and stationary for two seconds. If the pickup point appears empty afterward, another object is sought; otherwise, the automatic cycle stops. Drop zones are kept outside the selected region. X pauses the task without disconnecting servo power.

The published controller implements the semi-autonomous mode only.

## 5. Development Process and Challenges

### 5.1 Power, servo and calibration work

| Stage | Observation and change |
| --- | --- |
| Initial setup | The Nano disconnected during lifting with a 12 V / 1 A adapter. The exact cause was not measured. |
| Power supply | A 5 V / 2.4 A power bank was tried, followed by a 5 V / 3 A adapter. |
| Servo replacement | MG90S servos were tried in place of SG90 units. One new servo did not work; the failed base servo was replaced with an older SG90. |
| Calibration | Shoulder range was changed from 50–120° to 0–90°. Default shoulder and elbow angles were set to 20° and 0°. |
| Software | V3 did not produce the desired result; development returned to a V2-based version. At that stage the gripper was limited to 90°. |
| Autonomous mode | An A-key automatic task loop was added to an experimental Python version while retaining the Arduino motion code. |

### 5.2 Mechanical assistance experiments

Although the elbow could extend forward, it struggled to retract. Rubber-band assistance was tested, but greater tension also made forward movement harder. Adjustable rubber-band tension using an auxiliary servo on D6 was investigated. The auxiliary servo was disabled in the final version. Because the shoulder and elbow share acrylic linkages, reach depends on the positions of both joints.

*Figure 3 in the original report: Simplified representative illustrations of rubber-band assistance experiments.*

## 6. Tests and Observations

### 6.1 Tests with different colors

Color detection and successful placement were evaluated separately. The following three trials were recorded in the initial team report.

| Trial | Actual color | Detected color | Placed in correct zone? |
| --- | --- | --- | --- |
| 1 | Blue | Blue | Yes |
| 2 | Green | Green | Yes |
| 3 | Red | Red | Yes |

All three trials detected the correct color and placed the object in the correct zone. The sample size was limited, and the report does not specify whether mechanical assistance was used in each trial. These results do not demonstrate sustained 100% success or fully autonomous operation.

### 6.2 Evaluation of autonomous mode

Software-level checks were reported for stationary targets, moving targets, objects outside the pickup area, repeated task cycles and stopping when a failed grasp was suspected. Physical test results for autonomous operation are not available.

| Check | Status |
| --- | --- |
| Color sorting | Three successful trials in the initial team report; operating mode unspecified. |
| Autonomous task cycle | Software-level checks; physical validation pending. |
| Elbow retraction | Need for mechanical assistance observed. |
| Blue detection | A subsequent detection issue was reported; threshold adjustment was proposed. |

### 6.3 Observed constraints

Even when the gripper approached the object's horizontal position, a height difference could cause gripping failure. The effects of torque, power supply and mechanical geometry need to be measured separately.

## 7. Conclusions and Evaluation

### 7.1 Project outcomes

We developed a color-sorting robotic arm prototype by combining image processing and servo motor control. Color and position information from camera images was converted into physical movements through serial communication. Servo angle calibration and an external power supply played important roles in development.

One important lesson was that generating a correct target in software does not guarantee successful mechanical movement. The coupled shoulder and elbow geometry, servo torque and power conditions can limit physical performance. An experimental autonomous mode provided an alternative to operator-triggered gripping.

### 7.2 Suggested improvements

| Area | Proposed work |
| --- | --- |
| Mechanical movement | Measure shoulder–elbow combinations to determine safe reach and retraction paths. |
| Servos and power | Isolate problems using unloaded servo tests and voltage/current measurements. |
| Image processing | Validate HSV thresholds under different lighting conditions. |
| Autonomous mode | Test single-object and then multiple-object scenarios on physical hardware. |
| Reliability | Record gripping, release and manual assistance requirements in repeated trials for each color. |

**Conclusion:** The prototype demonstrates the integration of image processing and robotic control. Physical performance of the autonomous mode and mechanical retraction reliability require separate validation.

## 8. References and Appendices

### 8.1 References

- [Robotistan Academy — REX Discovery acrylic robotic arm](https://akademi.robotistan.com/rex-discovery-serisi-pleksi-robot-kol-arduino-uyumlu/)
- [Arduino — Nano technical documentation](https://docs.arduino.cc/hardware/nano/)
- [OpenCV — HSV thresholding](https://docs.opencv.org/4.x/da/d97/tutorial_threshold_inRange.html)
- [NumPy — Documentation](https://numpy.org/doc/)
- [PySerial — Documentation](https://pyserial.readthedocs.io/en/latest/)
- [Video referenced in the initial team report](https://www.youtube.com/watch?v=dS__cMEj2HE)

### 8.2 Appendices and project files

- [Arduino firmware](../arduino/robot_arm/robot_arm.ino): Servo control, angle limits and serial communication.
- [Python controller](../python/color_tracking.py): HSV color detection, target tracking and semi-autonomous operation.

The initial team report (İçindekiler.docx) is the source for camera placement, hardware distribution and the three trials. Technical values in the original report were based on the software files shared at the time, and the development history was based on project discussions. Local code changes were not verified. The illustrations in the original report were representative images generated from photographs.

### 8.3 AI assistance

AI tools assisted with software development, debugging, algorithm design, representative illustrations and report editing. Mechanical experiments on the physical hardware were conducted by the project team.

*Translation note: This Markdown edition preserves the original report's text, tables and references, with explicit version notes. The original embedded illustrations and screenshots are not included in this edition.*
