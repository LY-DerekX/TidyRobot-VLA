#!/usr/bin/env python
"""Inspect and optionally adjust motor torque limits."""

import sys

from lerobot.motors import Motor, MotorNormMode
from lerobot.motors.feetech import FeetechMotorsBus

print("=" * 70)
print("  Motor Torque Diagnostics")
print("=" * 70)

print("\nConnecting right arm (Follower - /dev/ttyACM1)...")

try:
    bus = FeetechMotorsBus(
        port="/dev/ttyACM1",
        motors={
            "shoulder_pan": Motor(1, "sts3215", MotorNormMode.DEGREES),
            "shoulder_lift": Motor(2, "sts3215", MotorNormMode.DEGREES),
            "elbow_flex": Motor(3, "sts3215", MotorNormMode.DEGREES),
            "wrist_flex": Motor(4, "sts3215", MotorNormMode.DEGREES),
            "wrist_roll": Motor(5, "sts3215", MotorNormMode.DEGREES),
            "gripper": Motor(6, "sts3215", MotorNormMode.RANGE_0_100),
        },
    )

    bus.connect()
    print("[OK] Connected\n")

    print("Current torque settings:")
    print("-" * 70)
    print(f"{'Motor':<20} {'Max_Torque_Limit':<20} {'Torque_Limit':<20}")
    print("-" * 70)

    for motor_name in bus.motors:
        max_torque = bus.read("Max_Torque_Limit", motor_name)
        torque_limit = bus.read("Torque_Limit", motor_name)
        print(f"{motor_name:<20} {max_torque:<20} {torque_limit:<20}")

    print("\n" + "-" * 70)
    print("\nNotes:")
    print("  - Max_Torque_Limit: factory maximum torque limit (0-1023)")
    print("  - Torque_Limit: current runtime torque limit (0-1023)")
    print("  - If Torque_Limit is too low, the arm may not hold its weight")
    print("\nRecommended values:")
    print("  - shoulder_lift: 1023 (maximum)")
    print("  - elbow_flex: 800-1023")
    print("  - other joints: 600-800")

    print("\n" + "=" * 70)
    user_input = input("\nSet all motor torque limits to maximum (1023)? (y/N): ")

    if user_input.strip().lower() == "y":
        print("\nSetting torque limits to maximum...")

        for motor_name in bus.motors:
            bus.write("Torque_Limit", motor_name, 1023)
            print(f"  [OK] {motor_name}: torque set to 1023")

        print("\n[OK] All motor torque limits set to maximum")
        print("\nNotes:")
        print("  - This setting is temporary in SRAM and resets after reboot")
        print("  - tidyrobot_vla.teleoperate applies torque settings at runtime")
    else:
        print("\nTorque settings were not changed")

    bus.disconnect()
    print("\n[OK] Check complete")

except Exception as e:
    print(f"\n[ERROR] {e}")
    import traceback

    traceback.print_exc()
    sys.exit(1)

print("\n" + "=" * 70)
