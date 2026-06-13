"""Unified config-driven deployment and inference.

One script supports any policy type (act/smolvla/pi0...) by switching config,
instead of maintaining one evaluate script per model.
    python -m tidyrobot_vla.evaluate --config configs/deploy.yaml
    python -m tidyrobot_vla.evaluate --policy act          # override policy
    python -m tidyrobot_vla.evaluate --dry-run             # validate config/model without hardware

For Orin edge deployment, use asynchronous inference (policy_server + robot_client)
to reduce stalls at chunk boundaries. See the comment at the end of this file.
"""

from __future__ import annotations

import argparse
import sys
from pathlib import Path

from lerobot.policies.factory import make_pre_post_processors
from lerobot.processor import make_default_processors
from lerobot.scripts.lerobot_record import record_loop
from lerobot.utils.control_utils import init_keyboard_listener
from lerobot.utils.utils import log_say
from lerobot.utils.visualization_utils import init_rerun

from .config import DeployConfig, PolicyConfig, resolve_path
from .policies import load_policy
from .robot import build_follower, set_follower_torque


def _resolve_policy_ref(name_or_path: str) -> str:
    """Resolve --policy to a policy YAML path: smolvla -> configs/policy/smolvla.yaml."""
    p = Path(name_or_path)
    if p.suffix in (".yaml", ".yml") or resolve_path(name_or_path).exists():
        return name_or_path
    return f"configs/policy/{name_or_path}.yaml"


def parse_args(argv=None) -> argparse.Namespace:
    ap = argparse.ArgumentParser(description="TidyRobot-VLA unified deployment inference")
    ap.add_argument("--config", default="configs/deploy.yaml", help="Deployment config YAML")
    ap.add_argument("--policy", default=None, help="Override policy: short name (act/smolvla/pi0) or YAML path")
    ap.add_argument("--dry-run", action="store_true", help="Validate config and load the model without hardware")
    return ap.parse_args(argv)


def main(argv=None) -> None:
    args = parse_args(argv)
    deploy = DeployConfig.from_yaml(args.config)
    policy_ref = _resolve_policy_ref(args.policy) if args.policy else deploy.policy
    policy_cfg = PolicyConfig.from_yaml(policy_ref)

    print("=" * 70)
    print("  TidyRobot-VLA Unified Deployment Inference")
    print("=" * 70)
    print(f"  Deploy config : {args.config}")
    print(f"  Policy        : {policy_cfg.type}  ({policy_ref})")
    print(f"  Model         : {resolve_path(policy_cfg.pretrained_path)}")
    print(f"  Task          : {policy_cfg.task!r}")
    print(f"  Robot         : {deploy.robot}")
    print(f"  fps={deploy.fps}  episodes={deploy.num_episodes}  episode_time={deploy.episode_time_s}s")

    # ===== Load policy =====
    print("\nLoading policy...")
    policy = load_policy(policy_cfg)
    print(f"[OK] {policy_cfg.type} loaded | device={policy.config.device}")
    print(f"  Input features: {list(policy.config.input_features.keys())}")
    print(
        f"  chunk_size={getattr(policy.config, 'chunk_size', 'n/a')} "
        f"n_action_steps={getattr(policy.config, 'n_action_steps', 'n/a')}"
    )

    # ===== Processors =====
    teleop_action_processor, robot_action_processor, robot_observation_processor = make_default_processors()
    preprocessor, postprocessor = make_pre_post_processors(
        policy_cfg=policy.config,
        pretrained_path=str(resolve_path(policy_cfg.pretrained_path)),
        dataset_stats=None,
        preprocessor_overrides={"device_processor": {"device": str(policy.config.device)}},
    )
    print("[OK] Policy processors created")

    # ===== Build robot =====
    follower = build_follower(deploy.robot)

    if args.dry_run:
        print("\n[dry-run] Config, model, and processors loaded successfully. Hardware was not connected.")
        print("Remove --dry-run to run on the robot.")
        return

    # ===== Connect =====
    try:
        follower.connect(calibrate=True)
        print("[OK] Follower arm connected")
    except Exception as e:
        print(f"[ERROR] Follower connection failed: {e}")
        sys.exit(1)
    set_follower_torque(follower)

    listener, events = init_keyboard_listener()
    if deploy.display_data:
        init_rerun(session_name=f"tidyrobot_{policy_cfg.type}_evaluate")

    print("\nThe policy will execute task:", repr(policy_cfg.task))
    print("   Clean whatever is on the table | press 's' to stop all inference | Ctrl+C exits the current episode")
    input("Press ENTER to start inference...")

    episode_idx = 0
    while episode_idx < deploy.num_episodes and not events["stop_recording"]:
        log_say(f"Inference episode {episode_idx + 1}/{deploy.num_episodes}")
        record_loop(
            robot=follower,
            events=events,
            fps=deploy.fps,
            policy=policy,
            preprocessor=preprocessor,
            postprocessor=postprocessor,
            control_time_s=deploy.episode_time_s,
            single_task=policy_cfg.task,
            display_data=deploy.display_data,
            teleop_action_processor=teleop_action_processor,
            robot_action_processor=robot_action_processor,
            robot_observation_processor=robot_observation_processor,
        )
        if not events["stop_recording"] and (episode_idx < deploy.num_episodes - 1):
            log_say("Reset the environment manually")
            input("Press ENTER after reset to continue to the next episode...")
        if events["rerecord_episode"]:
            events["rerecord_episode"] = False
            events["exit_early"] = False
            continue
        print(f"[OK] Episode {episode_idx + 1} completed")
        episode_idx += 1

    follower.disconnect()
    if listener is not None:
        listener.stop()
    print(f"\nInference complete: {episode_idx}/{deploy.num_episodes} episodes finished")


# =====================================================================
# Orin asynchronous edge inference (recommended to reduce chunk-boundary stalls): run two processes.
#   python -m lerobot.async_inference.policy_server --host=0.0.0.0 --port=8080
#   python -m lerobot.async_inference.robot_client \
#       --server_address=127.0.0.1:8080 --policy_type=smolvla \
#       --pretrained_name_or_path=models/train_smolvla_tableclean/checkpoints/last/pretrained_model \
#       --policy_device=cuda --actions_per_chunk=50 --task="Clean up the table" --fps=30 \
#       --robot.type=so101_follower --robot.id=xlerobot_right_follower \
#       --robot.port=/dev/serial/by-id/usb-1a86_USB_Single_Serial_5AE6057693-if00 \
#       --robot.cameras='{head: {type: opencv, index_or_path: /dev/video0, width: 640, height: 480, fps: 30}, right_wrist: {type: opencv, index_or_path: /dev/video2, width: 640, height: 480, fps: 30}}'
# Use `python -m lerobot.async_inference.robot_client --help` as the final parameter reference.
# =====================================================================


if __name__ == "__main__":
    try:
        main()
    except KeyboardInterrupt:
        print("\n\nInference interrupted by user")
        sys.exit(0)
