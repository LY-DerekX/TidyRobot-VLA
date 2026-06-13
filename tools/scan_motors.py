#!/usr/bin/env python
"""Scan the motor bus and report missing motors."""

import serial

from lerobot.motors.feetech import FeetechProtocol

print("=" * 70)
print("  Motor Bus Scanner")
print("=" * 70)

port = "/dev/ttyACM1"  # Right-arm bus.

print(f"\nScanning bus: {port}")
print("This can take 1-2 minutes. Please wait...\n")

try:
    ser = serial.Serial(port, baudrate=1000000, timeout=0.01)
    protocol = FeetechProtocol()

    found_motors = {}

    print("Scanning motor IDs 1-20...")
    for motor_id in range(1, 21):
        try:
            result = protocol.read(ser, motor_id, "Model_Number")
            if result is not None and result != -1:
                model_number = result
                pos = protocol.read(ser, motor_id, "Present_Position")
                if pos is not None and pos != -1:
                    found_motors[motor_id] = model_number
                    print(f"  [OK] Found motor ID {motor_id:2d}: Model={model_number}, Position={pos}")
        except Exception:
            pass

    ser.close()

    print("\n" + "=" * 70)
    print("Scan complete")
    print("=" * 70)

    print(f"\nFound motors: {list(found_motors.keys())}")
    print(f"Count: {len(found_motors)}")

    expected_ids = [1, 2, 3, 4, 5, 6]
    missing_ids = [motor_id for motor_id in expected_ids if motor_id not in found_motors]

    if missing_ids:
        print(f"\n[ERROR] Missing motor IDs: {missing_ids}")
        print("\nPossible causes:")
        print("  1. Motor cable is loose or damaged")
        print("  2. Motor is damaged")
        print("  3. Motor ID was changed accidentally")
        print("  4. Power supply is insufficient")
        print("\nSuggestions:")
        print("  1. Check the physical connection of the missing motor")
        print("  2. Power-cycle and scan again")
        print("  3. Test that motor separately")
    else:
        print("\n[OK] All expected motors are online")

except Exception as e:
    print(f"\n[ERROR] {e}")
    import traceback

    traceback.print_exc()

print("\n" + "=" * 70)
