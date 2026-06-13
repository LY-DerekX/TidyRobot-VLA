"""Configuration loading for YAML files, path resolution, and lightweight dataclasses.

Convention: relative paths in config files are resolved from the project root
(examples/TidyRobot-VLA/), so scripts work no matter where they are launched from.
"""

from __future__ import annotations

from dataclasses import dataclass, field
from pathlib import Path
from typing import Any

import yaml

# Project root = parent of tidyrobot_vla/ = examples/TidyRobot-VLA/
PROJECT_ROOT = Path(__file__).resolve().parent.parent


def resolve_path(p: str | Path) -> Path:
    """Resolve a config path to an absolute path, relative to the project root."""
    p = Path(p)
    return p if p.is_absolute() else (PROJECT_ROOT / p)


def load_yaml(path: str | Path) -> dict[str, Any]:
    """Load a YAML file as a dict, resolving the path from the project root."""
    with open(resolve_path(path), "r", encoding="utf-8") as f:
        return yaml.safe_load(f) or {}


@dataclass
class PolicyConfig:
    """Single policy config from configs/policy/*.yaml."""

    type: str  # act | smolvla | pi0 | pi05 ...
    pretrained_path: str  # Checkpoint directory, relative to the project root.
    task: str = "Clean up the table"  # Language instruction; must exactly match the training data.
    device: str = "cuda"

    @classmethod
    def from_yaml(cls, path: str | Path) -> "PolicyConfig":
        d = load_yaml(path)
        known = {k: d[k] for k in ("type", "pretrained_path", "task", "device") if k in d}
        return cls(**known)


@dataclass
class DeployConfig:
    """Top-level deployment/evaluation config from configs/deploy.yaml."""

    robot: str  # Points to configs/robot/*.yaml.
    policy: str  # Points to configs/policy/*.yaml.
    fps: int = 30
    num_episodes: int = 10
    episode_time_s: int = 60
    reset_time_s: int = 30
    display_data: bool = True

    @classmethod
    def from_yaml(cls, path: str | Path) -> "DeployConfig":
        d = load_yaml(path)
        known = {
            k: d[k]
            for k in ("robot", "policy", "fps", "num_episodes", "episode_time_s", "reset_time_s", "display_data")
            if k in d
        }
        return cls(**known)


@dataclass
class TrainConfig:
    """Training config from configs/train/*.yaml; fields map to lerobot-train args."""

    policy_type: str
    dataset_root: str
    dataset_repo_id: str
    output_dir: str
    pretrained_base: str | None = None  # e.g. lerobot/smolvla_base; None trains from scratch.
    batch_size: int = 64
    steps: int = 20000
    device: str = "cuda"
    extra_args: dict[str, Any] = field(default_factory=dict)  # Extra --key=value args forwarded to lerobot-train.

    @classmethod
    def from_yaml(cls, path: str | Path) -> "TrainConfig":
        d = load_yaml(path)
        fields = {
            "policy_type",
            "dataset_root",
            "dataset_repo_id",
            "output_dir",
            "pretrained_base",
            "batch_size",
            "steps",
            "device",
            "extra_args",
        }
        return cls(**{k: v for k, v in d.items() if k in fields})
