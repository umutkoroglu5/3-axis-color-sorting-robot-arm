// Robotic arm - color sorting and servo control (4 servos; D6 unused).
// Commands: t90 d40 g60 o20 = base, elbow, gripper, shoulder angles.
// v35 = milliseconds per degree (5-100); m3 = shoulder safety margin (0-15).
// a123 = task step ID; acknowledgment: "ok 123" or untagged "ok".
// Ground protection: raise the shoulder before increasing the elbow angle;
// do not lower the shoulder below the calibrated limit for the current elbow.
#include <Servo.h>
const int N = 4;
const int IT = 0, IG = 1, IO = 2, ID = 3; // base, gripper, shoulder, elbow
const char CODE[N] = {'t','g','o','d'};
const int PIN[N] = {8,9,10,11};
const int MN[N] = {0,0,0,0};
const int MX[N] = {180,135,90,90};
const int DEF[N] = {90,0,20,0};
// Base offset compensates for mechanical alignment changes.
const int BASE_OFFSET = 0;
// Empirically calibrated pairs; use the next measured shoulder limit.
const int TABLE_N = 6;
const int ELBOW_TABLE[TABLE_N] = {50,55,65,75,80,90};
const int SHOULDER_TABLE[TABLE_N] = {20,25,35,45,65,75};
unsigned long stepDuration = 45;
int shoulderMargin = 0;
long stepTag = -1;
Servo servo[N];
int current[N], requested[N];
bool moving = false, paused = false;
unsigned long lastStep = 0;

int shoulderMin(int d) {
  for (int k = 0; k < TABLE_N; k++) {
    if (d <= ELBOW_TABLE[k])
      return constrain(SHOULDER_TABLE[k] + shoulderMargin, MN[IO], MX[IO]);
  }
  return constrain(SHOULDER_TABLE[TABLE_N-1] + shoulderMargin, MN[IO], MX[IO]);
}
int servoAngle(int i, int angle) {
  if (i == IT) return constrain(angle + BASE_OFFSET, 0, 180);
  return angle;
}
int effectiveTarget(int i) {
  if (i == IO) return max(requested[IO], shoulderMin(requested[ID]));
  return requested[i];
}
void setup() {
  Serial.begin(115200);
  Serial.setTimeout(20);
  for (int i = 0; i < N; i++) {
    current[i] = DEF[i];
    requested[i] = DEF[i];
    servo[i].write(servoAngle(i, DEF[i]));
    servo[i].attach(PIN[i]);
    delay(300); // Stagger startup to reduce sudden current demand.
  }
}
void processCommand(String s) {
  s.trim();
  s.toLowerCase();
  // Hold current commanded angles; this does not disconnect servo power.
  if (s == "s") {
    for (int i = 0; i < N; i++) requested[i] = current[i];
    moving = false;
    stepTag = -1;
    paused = true;
    Serial.println("stopped");
    return;
  }
  if (s.length() < 2) return;
  if (s[0] == 'v') {
    stepDuration = constrain(s.substring(1).toInt(), 5, 100);
    return;
  }
  if (s[0] == 'a') {
    stepTag = s.substring(1).toInt();
    moving = true;
    return;
  }
  if (s[0] == 'm') {
    shoulderMargin = constrain(s.substring(1).toInt(), 0, 15);
    paused = false;
    moving = true;
    return;
  }
  for (int i = 0; i < N; i++) {
    if (s[0] == CODE[i]) {
      requested[i] = constrain(s.substring(1).toInt(), MN[i], MX[i]);
      paused = false;
      moving = true;
      return;
    }
  }
}
void loop() {
  while (Serial.available()) processCommand(Serial.readStringUntil('\n'));
  if (paused) return;
  // Move all axes in one-degree increments.
  if (millis() - lastStep >= stepDuration) {
    lastStep = millis();
    bool allAtTarget = true;
    for (int i = 0; i < N; i++) {
      int target = effectiveTarget(i);
      if (current[i] == target) continue;
      allAtTarget = false;
      int direction = (target > current[i]) ? 1 : -1;
      int next = current[i] + direction;
      // Prevent lowering the shoulder below the current elbow limit.
      if (i == IO && direction < 0 && next < shoulderMin(current[ID])) continue;
      // Raise the shoulder before increasing the elbow angle.
      if (i == ID && direction > 0 && current[IO] < shoulderMin(next)) continue;
      current[i] = next;
      servo[i].write(servoAngle(i, current[i]));
    }
    // Report commanded positions, not measured physical positions.
    if (moving && allAtTarget) {
      moving = false;
      if (stepTag >= 0) {
        Serial.print("command_angles t"); Serial.print(current[IT]);
        Serial.print(" g"); Serial.print(current[IG]);
        Serial.print(" o"); Serial.print(current[IO]);
        Serial.print(" d"); Serial.println(current[ID]);
        Serial.print("ok ");
        Serial.println(stepTag);
        stepTag = -1;
      } else {
        Serial.println("ok");
      }
    }
  }
}
