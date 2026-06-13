"""Synchronized two-arm calibration.

Align leader and follower normalized coordinates so the same normalized value
corresponds to the same physical pose.

Steps: connect -> disable torque -> move to midpoint -> sweep each joint range
-> save calibration. Keep both arms in matching poses throughout calibration.

Usage:
    python -m tidyrobot_vla.calibrate
"""

from __future__ import annotations

import argparse
import sys

from lerobot.motors.feetech import OperatingMode
from lerobot.motors.motors_bus import MotorCalibration
from lerobot.robots.so101_follower import SO101Follower, SO101FollowerConfig
from lerobot.teleoperators.so101_leader import SO101Leader, SO101LeaderConfig

from .config import load_yaml


def parse_args(argv=None) -> argparse.Namespace:
    ap = argparse.ArgumentParser(description="Synchronized two-arm calibration")
    ap.add_argument("--robot", default="configs/robot/so101_follower.yaml")
    return ap.parse_args(argv)


def main(argv=None) -> None:
    args = parse_args(argv)
    cfg = load_yaml(args.robot)
    lead, foll = cfg["leader"], cfg["follower"]
    calib_dir = cfg.get("calibration_dir")

    print("=" * 70 + "\n  Synchronized Two-Arm Calibration\n" + "=" * 70)
    print("Keep both arms in matching poses during the whole calibration.")
    input("Press ENTER to start calibration...")

    leader = SO101Leader(
        SO101LeaderConfig(
            id=lead["id"],
            port=lead["port"],
            use_degrees=lead.get("use_degrees", True),
            calibration_dir=calib_dir,
        )
    )
    follower = SO101Follower(
        SO101FollowerConfig(
            id=foll["id"],
            port=foll["port"],
            use_degrees=foll.get("use_degrees", True),
            cameras={},
            calibration_dir=calib_dir,
        )
    )
    leader.bus.connect()
    follower.bus.connect()
    print("[OK] Both arms connected")

    leader.bus.disable_torque()
    follower.bus.disable_torque()
    for motor in leader.bus.motors:
        leader.bus.write("Operating_Mode", motor, OperatingMode.POSITION.value)
    for motor in follower.bus.motors:
        follower.bus.write("Operating_Mode", motor, OperatingMode.POSITION.value)
    print("[OK] Torque disabled; arms can move freely")

    print("\nMove both arms to the middle of their motion range. This becomes normalized zero.")
    input("Press ENTER when both arms are positioned...")
    leader_homing = leader.bus.set_half_turn_homings()
    follower_homing = follower.bus.set_half_turn_homings()
    print("[OK] Midpoint recorded")

    print("\nMove both arms through the full range of all joints: pan/lift/elbow/wrist_flex/wrist_roll/gripper.")
    input("Press ENTER to start range recording; press ENTER again when done...")
    leader_mins, leader_maxes = leader.bus.record_ranges_of_motion()
    follower_mins, follower_maxes = follower.bus.record_ranges_of_motion()
    print("[OK] Motion ranges recorded")

    for arm, homing, mins, maxes in (
        (leader, leader_homing, leader_mins, leader_maxes),
        (follower, follower_homing, follower_mins, follower_maxes),
    ):
        arm.calibration = {
            motor: MotorCalibration(
                id=m.id,
                drive_mode=0,
                homing_offset=homing[motor],
                range_min=mins[motor],
                range_max=maxes[motor],
            )
            for motor, m in arm.bus.motors.items()
        }
        arm.bus.write_calibration(arm.calibration)
        arm._save_calibration()
    print(f"[OK] Calibration saved\n  Leader: {leader.calibration_fpath}\n  Follower: {follower.calibration_fpath}")

    leader.bus.disconnect()
    follower.bus.disconnect()
    print("\nCalibration complete. Next step: python -m tidyrobot_vla.teleoperate")


if __name__ == "__main__":
    try:
        main()
    except KeyboardInterrupt:
        print("\n\nCalibration cancelled")
        sys.exit(0)
    except Exception as e:
        print(f"\n[ERROR] {e}")
        import traceback

        traceback.print_exc()
        sys.exit(1)
