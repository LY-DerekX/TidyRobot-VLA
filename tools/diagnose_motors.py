#!/usr/bin/env python
"""Motor diagnostics for checking connection and basic health of each motor."""

import sys
from pathlib import Path

import yaml

from lerobot.motors import Motor, MotorNormMode
from lerobot.motors.feetech import FeetechMotorsBus

# Read the follower port from the project robot config.
_robot_yaml = Path(__file__).resolve().parent.parent / "configs" / "robot" / "so101_follower.yaml"
with open(_robot_yaml, encoding="utf-8") as _f:
    FOLLOWER_CONFIG = yaml.safe_load(_f)["follower"]

print("=" * 70)
print("  XLerobot Motor Diagnostics")
print("=" * 70)

right_arm_port = FOLLOWER_CONFIG["port"]
print(f"\n[1] Testing right-arm motor bus ({right_arm_port})...")
print("-" * 70)

try:
    bus = FeetechMotorsBus(
        port=right_arm_port,
        motors={
            "shoulder_pan": Motor(1, "sts3215", MotorNormMode.RANGE_M100_100),
            "shoulder_lift": Motor(2, "sts3215", MotorNormMode.RANGE_M100_100),
            "elbow_flex": Motor(3, "sts3215", MotorNormMode.RANGE_M100_100),
            "wrist_flex": Motor(4, "sts3215", MotorNormMode.RANGE_M100_100),
            "wrist_roll": Motor(5, "sts3215", MotorNormMode.RANGE_M100_100),
            "gripper": Motor(6, "sts3215", MotorNormMode.RANGE_0_100),
        },
    )

    print("Connecting bus...")
    bus.connect()
    print("[OK] Bus connected\n")

    print("Testing motors one by one:")
    print("-" * 70)

    for motor_name in bus.motors:
        motor_id = bus.motors[motor_name].id
        try:
            pos = bus.read("Present_Position", motor_name)
            temp = bus.read("Present_Temperature", motor_name)
            voltage = bus.read("Present_Voltage", motor_name)

            print(
                f"[OK] ID {motor_id} ({motor_name:15s}): "
                f"Pos={pos:5d}, Temp={temp:2d}C, Voltage={voltage / 10:.1f}V"
            )
        except Exception as e:
            print(f"[ERROR] ID {motor_id} ({motor_name:15s}): communication failed")
            print(f"   Error: {str(e)[:60]}")

    print("\n" + "-" * 70)
    bus.disconnect()
    print("[OK] Diagnostics complete")

except Exception as e:
    print(f"\n[ERROR] Bus connection failed: {e}")
    print("\nPossible causes:")
    print("  1. Serial port is disconnected or permission is missing")
    print("  2. Motor power is off")
    print("  3. Bus communication wiring is faulty")
    sys.exit(1)

print("\n" + "=" * 70)
print("\nNext steps:")
print("  - If all motors are healthy, rerun: python -m tidyrobot_vla.teleoperate")
print("  - If one motor fails, check that motor's cable and power")
print("=" * 70)
