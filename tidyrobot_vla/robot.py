"""Robot and camera factories for building LeRobot robot/teleop objects from config.

Hardware parameters are centralized in configs/robot/*.yaml. This module only
translates them into LeRobot config objects so scripts do not hard-code ports
or cameras.
"""

from __future__ import annotations

from pathlib import Path
from typing import Any

from lerobot.cameras.opencv.configuration_opencv import OpenCVCameraConfig
from lerobot.robots.so101_follower import SO101Follower, SO101FollowerConfig
from lerobot.teleoperators.so101_leader import SO101Leader, SO101LeaderConfig

from .config import load_yaml


def _as_dict(robot_cfg: str | Path | dict) -> dict[str, Any]:
    """Accept a YAML path or an already-loaded dict and return a dict."""
    if isinstance(robot_cfg, dict):
        return robot_cfg
    return load_yaml(robot_cfg)


def build_cameras(cam_dict: dict[str, dict] | None) -> dict[str, Any]:
    """Build a dict of LeRobot CameraConfig objects from the cameras config block."""
    cameras: dict[str, Any] = {}
    for name, c in (cam_dict or {}).items():
        ctype = c.get("type", "opencv")
        if ctype == "opencv":
            cameras[name] = OpenCVCameraConfig(
                index_or_path=c["index_or_path"],
                width=c["width"],
                height=c["height"],
                fps=c["fps"],
            )
        elif ctype == "realsense":
            from lerobot.cameras.realsense import RealSenseCameraConfig

            cameras[name] = RealSenseCameraConfig(
                serial_number_or_name=c.get("serial_number_or_name", c.get("index_or_path")),
                width=c["width"],
                height=c["height"],
                fps=c["fps"],
            )
        else:
            raise ValueError(f"Unknown camera type: {ctype} (supported: opencv / realsense)")
    return cameras


def build_follower(robot_cfg: str | Path | dict, with_cameras: bool = True) -> SO101Follower:
    """Build the follower arm. Set with_cameras=False for teleop/calibration/replay."""
    cfg = _as_dict(robot_cfg)["follower"]
    follower_config = SO101FollowerConfig(
        id=cfg["id"],
        port=cfg["port"],
        use_degrees=cfg.get("use_degrees", True),
        max_relative_target=cfg.get("max_relative_target"),
        cameras=build_cameras(cfg.get("cameras")) if with_cameras else {},
    )
    return SO101Follower(follower_config)


def build_leader(robot_cfg: str | Path | dict) -> SO101Leader:
    """Build the leader arm for teleoperation/recording, without cameras."""
    cfg = _as_dict(robot_cfg)["leader"]
    leader_config = SO101LeaderConfig(
        id=cfg["id"],
        port=cfg["port"],
        use_degrees=cfg.get("use_degrees", True),
    )
    return SO101Leader(leader_config)


def set_follower_torque(follower: SO101Follower, gripper_limit: int = 500, joint_limit: int = 1023) -> None:
    """Set follower motor torque limits; keep gripper lower and joints high enough to hold the arm."""
    for motor_name in follower.bus.motors:
        follower.bus.write("Torque_Limit", motor_name, gripper_limit if motor_name == "gripper" else joint_limit)
