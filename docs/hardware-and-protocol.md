# Hardware setup and serial protocol

## Wiring

The published firmware assigns the following signal pins. The servo power rail must be supplied separately using a suitable regulated supply; connect the controller ground and supply ground together. Verify the actual sensor shield's power routing before connecting power. Do not feed 12 V into the 5 V servo rail.

| Axis | Signal pin | Command | Range (degrees) | Home |
| --- | --- | --- | --- | --- |
| Base | D8 | t | 0–180 | 90 |
| Gripper | D9 | g | 0–135 | 0 |
| Shoulder | D10 | o | 0–90 | 20 |
| Elbow | D11 | d | 0–90 | 0 |

The final setup used an Arduino Nano, sensor shield, four servos and an external 5 V / 3 A adapter. The project report documents earlier servo configurations and power supply experiments. D6 is unused in the published version.

## Serial interface

115200 baud; newline-terminated ASCII commands. Each axis command requests an angle, not a measurement.

| Example | Meaning |
| --- | --- |
| t90 | Request base angle 90 |
| g90 | Request gripper angle 90 |
| o20 | Request shoulder angle 20 |
| d0 | Request elbow angle 0 |
| v45 | Set motion interval to 45 ms per degree (5–100) |
| m3 | Add 3 degrees to the shoulder clearance limit (0–15) |
| a123 | Associate movement completion with task step 123 |
| s | Pause and hold current commanded angles |

A tagged step returns diagnostic commanded angles followed by `ok 123`. Untagged movement may return `ok`. The controller waits for the matching tag and pauses on timeout. Acknowledgments do not confirm actual physical position or successful gripping.

## Calibration

- Start with the workspace empty and verify the home position.
- Verify camera index and serial port in the Python configuration.
- Check each axis and the shoulder/elbow clearance table before extending the arm.
- Test each color's drop zone with keys 1/2/3 followed by B, without an object.
- Adjust HSV thresholds under the actual lighting conditions.
- Keep hands clear of the mechanism. X pauses commands but does not cut servo power; disconnect power if necessary.

The calibration table is specific to this prototype, not a universal collision avoidance method. The image-coordinate mapping is empirical rather than a calibrated 3D pose estimate.
