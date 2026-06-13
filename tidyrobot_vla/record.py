"""Record a LeRobot v3.0 dataset with leader-follower teleoperation.

The human moves the leader arm, the follower mirrors it, and two camera streams
are recorded.

Usage:
    python -m tidyrobot_vla.record --repo-id myname/tidy_dataset --num-episodes 20 \
        --task "Clean up the table"
"""

from __future__ import annotations

import argparse
import sys
from datetime import datetime

from lerobot.datasets.lerobot_dataset import LeRobotDataset
from lerobot.datasets.pipeline_features import aggregate_pipeline_dataset_features, create_initial_features
from lerobot.datasets.utils import combine_feature_dicts
from lerobot.datasets.video_utils import VideoEncodingManager
from lerobot.processor import make_default_processors
from lerobot.scripts.lerobot_record import record_loop
from lerobot.utils.control_utils import init_keyboard_listener
from lerobot.utils.utils import log_say
from lerobot.utils.visualization_utils import init_rerun

from .config import resolve_path
from .robot import build_follower, build_leader, set_follower_torque


def parse_args(argv=None) -> argparse.Namespace:
    ap = argparse.ArgumentParser(description="Record a teleoperation dataset")
    ap.add_argument("--robot", default="configs/robot/so101_follower.yaml")
    ap.add_argument("--repo-id", default="tidyrobot/tableclean")
    ap.add_argument("--add-timestamp", action="store_true", help="Append a timestamp to repo_id to avoid overwrites")
    ap.add_argument("--num-episodes", type=int, default=10)
    ap.add_argument("--fps", type=int, default=30)
    ap.add_argument("--episode-time", type=int, default=60)
    ap.add_argument("--reset-time", type=int, default=30)
    ap.add_argument("--task", default="Clean up the table")
    ap.add_argument("--root", default=None, help="Local save path (None=~/.cache/huggingface/lerobot)")
    ap.add_argument("--push-to-hub", action="store_true")
    ap.add_argument("--no-display", action="store_true")
    return ap.parse_args(argv)


def main(argv=None) -> None:
    args = parse_args(argv)
    repo_id = args.repo_id
    if args.add_timestamp:
        repo_id = f"{repo_id}_{datetime.now().strftime('%Y%m%d_%H%M%S')}"
    root = str(resolve_path(args.root)) if args.root else None
    display = not args.no_display

    leader = build_leader(args.robot)
    follower = build_follower(args.robot, with_cameras=True)

    teleop_action_processor, robot_action_processor, robot_observation_processor = make_default_processors()

    print(f"Creating dataset {repo_id} (fps={args.fps}, task={args.task!r})")
    dataset = LeRobotDataset.create(
        repo_id=repo_id,
        fps=args.fps,
        root=root,
        features=combine_feature_dicts(
            aggregate_pipeline_dataset_features(
                pipeline=teleop_action_processor,
                initial_features=create_initial_features(action=leader.action_features),
                use_videos=True,
            ),
            aggregate_pipeline_dataset_features(
                pipeline=robot_observation_processor,
                initial_features=create_initial_features(observation=follower.observation_features),
                use_videos=True,
            ),
        ),
        robot_type=follower.name,
        use_videos=True,
        image_writer_threads=4 * len(follower.config.cameras),
    )

    try:
        leader.connect(calibrate=True)
        follower.connect(calibrate=True)
    except Exception as e:
        print(f"[ERROR] Connection failed: {e}")
        sys.exit(1)
    set_follower_torque(follower)

    listener, events = init_keyboard_listener()
    if display:
        init_rerun(session_name="tidyrobot_record")

    print("\nMove the leader by hand; the follower will mirror it. Press ENTER to start, or 's' to stop recording.")
    input("Press ENTER to start recording...")

    with VideoEncodingManager(dataset):
        episode_idx = 0
        while episode_idx < args.num_episodes and not events["stop_recording"]:
            log_say(f"Recording episode {episode_idx + 1}/{args.num_episodes}")
            record_loop(
                robot=follower,
                events=events,
                fps=args.fps,
                teleop=leader,
                dataset=dataset,
                control_time_s=args.episode_time,
                single_task=args.task,
                display_data=display,
                teleop_action_processor=teleop_action_processor,
                robot_action_processor=robot_action_processor,
                robot_observation_processor=robot_observation_processor,
            )
            if not events["stop_recording"] and (episode_idx < args.num_episodes - 1 or events["rerecord_episode"]):
                log_say("Reset the environment")
                record_loop(
                    robot=follower,
                    events=events,
                    fps=args.fps,
                    teleop=leader,
                    control_time_s=args.reset_time,
                    single_task=args.task,
                    display_data=display,
                    teleop_action_processor=teleop_action_processor,
                    robot_action_processor=robot_action_processor,
                    robot_observation_processor=robot_observation_processor,
                )
            if events["rerecord_episode"]:
                log_say("Rerecord episode")
                events["rerecord_episode"] = False
                events["exit_early"] = False
                dataset.clear_episode_buffer()
                continue
            dataset.save_episode()
            print(f"[OK] Episode {episode_idx + 1} saved")
            episode_idx += 1

    follower.disconnect()
    leader.disconnect()
    if listener is not None:
        listener.stop()

    if args.push_to_hub:
        print("Pushing to HuggingFace Hub...")
        dataset.push_to_hub()
    print(f"\nRecording complete: {episode_idx}/{args.num_episodes} episodes -> {repo_id}")


if __name__ == "__main__":
    try:
        main()
    except KeyboardInterrupt:
        print("\n\nRecording interrupted by user")
        sys.exit(0)
