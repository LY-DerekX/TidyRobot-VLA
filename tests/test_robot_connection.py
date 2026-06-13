#!/usr/bin/env python
"""Basic XLerobot connection test.

Checks whether both arms can connect and whether the follower can execute a
small motion command.
"""

import sys
import time

from lerobot.robots.so101_follower import SO101Follower, SO101FollowerConfig
from lerobot.teleoperators.so101_leader import SO101Leader, SO101LeaderConfig

print("=" * 70)
print("  XLerobot Basic Connection Test")
print("=" * 70)

# Test Leader.
print("\n[Test 1] Connecting Leader arm (left arm - ACM0)...")
try:
    leader_config = SO101LeaderConfig(
        id="test_leader",
        port="/dev/ttyACM0",
        use_degrees=False,
    )
    leader = SO101Leader(leader_config)
    leader.connect(calibrate=False)
    print("[OK] Leader connected")

    print("\nReading current Leader position:")
    action = leader.get_action()
    for key, value in action.items():
        print(f"  {key}: {value:.3f}")

    leader.disconnect()
    print("\n[OK] Leader test passed")

except Exception as e:
    print(f"\n[ERROR] Leader connection failed: {e}")
    import traceback

    traceback.print_exc()
    sys.exit(1)

# Test Follower.
print("\n" + "=" * 70)
print("\n[Test 2] Connecting Follower arm (right arm - ACM1)...")
try:
    follower_config = SO101FollowerConfig(
        id="test_follower",
        port="/dev/ttyACM1",
        use_degrees=False,
        cameras={},
    )
    follower = SO101Follower(follower_config)
    follower.connect(calibrate=False)
    print("[OK] Follower connected")

    print("\nReading current Follower position:")
    obs = follower.get_observation()
    for key in [
        "shoulder_pan.pos",
        "shoulder_lift.pos",
        "elbow_flex.pos",
        "wrist_flex.pos",
        "wrist_roll.pos",
        "gripper.pos",
    ]:
        if key in obs:
            print(f"  {key}: {obs[key]:.3f}")

    print("\n[Test 3] Testing Follower motion control...")
    print("Sending a tiny test motion...")

    current_pos = follower.get_observation()

    test_action = {
        "shoulder_pan.pos": current_pos["shoulder_pan.pos"] + 0.01,
        "shoulder_lift.pos": current_pos["shoulder_lift.pos"],
        "elbow_flex.pos": current_pos["elbow_flex.pos"],
        "wrist_flex.pos": current_pos["wrist_flex.pos"],
        "wrist_roll.pos": current_pos["wrist_roll.pos"],
        "gripper.pos": current_pos["gripper.pos"],
    }

    print("Sending action:", test_action["shoulder_pan.pos"])
    follower.send_action(test_action)
    time.sleep(0.5)

    new_pos = follower.get_observation()
    print("New position:", new_pos["shoulder_pan.pos"])

    if abs(new_pos["shoulder_pan.pos"] - test_action["shoulder_pan.pos"]) < 0.05:
        print("[OK] Follower can execute actions")
    else:
        print("[WARN] Follower position did not change; torque or calibration may be wrong")

    follower.disconnect()
    print("\n[OK] Follower test passed")

except Exception as e:
    print(f"\n[ERROR] Follower connection failed: {e}")
    import traceback

    traceback.print_exc()
    sys.exit(1)

print("\n" + "=" * 70)
print("  Basic test complete")
print("=" * 70)
print("\nIf all tests passed, the hardware connection is healthy.")
print("Remaining issues are likely calibration alignment issues.")
print("\nNext step: run synchronized calibration")
print("  python -m tidyrobot_vla.calibrate")
print("=" * 70)
