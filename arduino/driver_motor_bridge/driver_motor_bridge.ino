/*
 * DriverAgent - Arduino Motor Bridge
 * Receives 5-byte packets from Raspberry Pi over Serial (USB).
 * Generates PWM pulses for:
 *   Pin 9  -> Steering servo
 *   Pin 10 -> ESC (throttle / motor speed controller)
 *
 * Packet format:
 *   [0x55] [steer_byte 0-255] [speed_byte 0-255] [XOR checksum] [0xAA]
 *
 * Watchdog: if no valid packet arrives within TIMEOUT_MS,
 * the car stops automatically.
 */

#include <Servo.h>

#define STEER_PIN     9
#define THROTTLE_PIN  10
#define STEER_MIN     1000
#define STEER_MAX     2000
#define STEER_CTR     1500
#define THROTTLE_STOP 1500
#define THROTTLE_MIN  1520
#define THROTTLE_MAX  1700
#define TIMEOUT_MS    500

Servo steerServo;
Servo throttleESC;

unsigned long lastPacket = 0;
byte buf[5];
int bufIdx = 0;

void setup() {
  Serial.begin(115200);
  steerServo.attach(STEER_PIN);
  throttleESC.attach(THROTTLE_PIN);
  steerServo.writeMicroseconds(STEER_CTR);
  throttleESC.writeMicroseconds(THROTTLE_STOP);
  delay(2000);
}

void applyControls(byte steer_byte, byte speed_byte) {
  int steer_us = map(steer_byte, 0, 255, STEER_MIN, STEER_MAX);
  int speed_us;

  if (speed_byte < 5) {
    speed_us = THROTTLE_STOP;
  } else {
    speed_us = map(speed_byte, 0, 255, THROTTLE_MIN, THROTTLE_MAX);
  }

  steerServo.writeMicroseconds(steer_us);
  throttleESC.writeMicroseconds(speed_us);
}

void emergencyStop() {
  steerServo.writeMicroseconds(STEER_CTR);
  throttleESC.writeMicroseconds(THROTTLE_STOP);
}

void loop() {
  if (millis() - lastPacket > TIMEOUT_MS) {
    emergencyStop();
  }

  while (Serial.available()) {
    byte b = Serial.read();

    if (b == 0x55 && bufIdx == 0) {
      buf[bufIdx++] = b;
    } else if (bufIdx > 0) {
      buf[bufIdx++] = b;

      if (bufIdx == 5) {
        bufIdx = 0;

        if (buf[4] != 0xAA) {
          continue;
        }

        byte chk = buf[1] ^ buf[2];
        if (chk != buf[3]) {
          continue;
        }

        applyControls(buf[1], buf[2]);
        lastPacket = millis();
        Serial.write(0x06);
      }
    }
  }
}
