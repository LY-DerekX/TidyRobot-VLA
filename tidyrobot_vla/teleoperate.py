"""Teleoperation: move the leader arm by hand and mirror it on the follower.

Use this to debug hardware and verify calibration alignment.

Usage:
    python -m tidyrobot_vla.teleoperate
"""

from __future__ import annotations

import argparse
import sys
import time

from .config import load_yaml
from .robot import build_follower, build_leader, set_follower_torque


def parse_args(argv=None) -> argparse.Namespace:
    ap = argparse.ArgumentParser(description="Two-arm teleoperation (leader -> follower)")
    ap.add_argument("--robot", default="configs/robot/so101_follower.yaml")
    ap.add_argument("--print-interval", type=int, default=100, help="Print status every N steps")
    return ap.parse_args(argv)


def main(argv=None) -> None:
    args = parse_args(argv)
    robot_cfg = load_yaml(args.robot)
    freq = robot_cfg.get("control_frequency", 30)

    leader = build_leader(robot_cfg)
    follower = build_follower(robot_cfg, with_cameras=False)

    try:
        leader.connect(calibrate=True)
        follower.connect(calibrate=True)
    except Exception as e:
        print(f"[ERROR] Connection failed: {e}\n   To calibrate: python -m tidyrobot_vla.calibrate")
        sys.exit(1)
    set_follower_torque(follower)

    print(f"\n[OK] Teleoperation ready @ {freq}Hz. Move the leader by hand; the follower will mirror it.")
    print("Press Ctrl+C to exit.")
    input("Press ENTER to start teleoperation...")

    dt = 1.0 / freq
    step = 0
    start = time.perf_counter()
    try:
        while True:
            loop_start = time.perf_counter()
            action = leader.get_action()
            follower.send_action(action)
            follower.get_observation()
            if step % args.print_interval == 0:
                elapsed = time.perf_counter() - start
                hz = step / elapsed if elapsed > 0 else 0
                print(
                    f"Step {step:6d} | {hz:.1f}Hz | shoulder_pan={action['shoulder_pan.pos']:+.3f} "
                    f"gripper={action['gripper.pos']:+.3f}"
                )
            step += 1
            elapsed = time.perf_counter() - loop_start
            if elapsed < dt:
                time.sleep(dt - elapsed)
    except KeyboardInterrupt:
        print("\nStopping teleoperation...")
    finally:
        try:
            leader.disconnect()
            follower.disconnect()
        except Exception as e:
            print(f"WARNING: disconnect failed: {e}")
        total = time.perf_counter() - start
        print(f"[OK] Done | total steps={step} | average {step / total if total > 0 else 0:.1f}Hz")


if __name__ == "__main__":
    try:
        main()
    except Exception as e:
        print(f"[ERROR] {e}")
        import traceback

        traceback.print_exc()
        sys.exit(1)
