"""Replay one recorded episode on the robot to validate data and calibration.

Usage:
    python -m tidyrobot_vla.replay --repo-id determ_tableclean_rgb_vla \
        --root data/determ_tableclean_rgb_vla --episode 0
"""

from __future__ import annotations

import argparse
import sys
import time

from lerobot.datasets.lerobot_dataset import LeRobotDataset
from lerobot.utils.constants import ACTION
from lerobot.utils.robot_utils import precise_sleep
from lerobot.utils.utils import log_say

from .config import resolve_path
from .robot import build_follower, set_follower_torque


def parse_args(argv=None) -> argparse.Namespace:
    ap = argparse.ArgumentParser(description="Replay one dataset episode")
    ap.add_argument("--robot", default="configs/robot/so101_follower.yaml")
    ap.add_argument("--repo-id", required=True)
    ap.add_argument("--root", default=None, help="Local dataset path")
    ap.add_argument("--episode", type=int, default=0)
    return ap.parse_args(argv)


def main(argv=None) -> None:
    args = parse_args(argv)
    root = str(resolve_path(args.root)) if args.root else None

    print(f"Loading dataset {args.repo_id} (episode {args.episode})...")
    dataset = LeRobotDataset(args.repo_id, root=root, episodes=[args.episode])
    episode_frames = dataset.hf_dataset.filter(lambda x: x["episode_index"] == args.episode)
    num_frames = len(episode_frames)
    if num_frames == 0:
        print(f"[ERROR] Episode {args.episode} has no frames")
        sys.exit(1)
    actions = episode_frames.select_columns(ACTION)
    action_names = dataset.features[ACTION]["names"]
    print(f"[OK] {num_frames} frames | fps={dataset.fps} | action dim={len(action_names)}")

    follower = build_follower(args.robot, with_cameras=False)
    try:
        follower.connect(calibrate=True)
    except Exception as e:
        print(f"[ERROR] Follower connection failed: {e}")
        sys.exit(1)
    set_follower_torque(follower)

    print(f"\nWARNING: the robot is about to move! Episode {args.episode} | {num_frames / dataset.fps:.1f}s")
    input("Press ENTER to start replay...")
    log_say(f"Replaying episode {args.episode}")

    try:
        dt = 1.0 / dataset.fps
        for idx in range(num_frames):
            t0 = time.perf_counter()
            action_dict = {name: float(actions[idx][ACTION][i]) for i, name in enumerate(action_names)}
            follower.send_action(action_dict)
            if idx % 30 == 0 or idx == num_frames - 1:
                print(f"  {idx + 1}/{num_frames} ({(idx + 1) / num_frames * 100:.0f}%)")
            elapsed = time.perf_counter() - t0
            if elapsed < dt:
                precise_sleep(dt - elapsed)
    except KeyboardInterrupt:
        print("\nReplay interrupted")
    finally:
        follower.disconnect()
        print("[OK] Replay complete; disconnected")


if __name__ == "__main__":
    try:
        main()
    except KeyboardInterrupt:
        sys.exit(0)
