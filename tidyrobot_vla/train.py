"""Training wrapper that builds and runs a lerobot-train command from YAML.

The actual training is delegated to LeRobot's lerobot-train. This module only
assembles arguments so dataset, base checkpoint, and step count stay in config.

Usage:
    python -m tidyrobot_vla.train --config configs/train/smolvla.yaml
    python -m tidyrobot_vla.train --config configs/train/smolvla.yaml --steps 50   # smoke test
    python -m tidyrobot_vla.train --config configs/train/smolvla.yaml --print-only # print only
"""

from __future__ import annotations

import argparse
import subprocess
import sys

from .config import TrainConfig, resolve_path


def build_command(cfg: TrainConfig) -> list[str]:
    cmd = [
        "lerobot-train",
        f"--policy.type={cfg.policy_type}",
        f"--dataset.repo_id={cfg.dataset_repo_id}",
        f"--dataset.root={resolve_path(cfg.dataset_root)}",
        f"--batch_size={cfg.batch_size}",
        f"--steps={cfg.steps}",
        f"--policy.device={cfg.device}",
        f"--output_dir={resolve_path(cfg.output_dir)}",
        f"--job_name=tidyrobot_{cfg.policy_type}",
    ]
    if cfg.pretrained_base:
        cmd.append(f"--policy.pretrained_path={cfg.pretrained_base}")
    for k, v in (cfg.extra_args or {}).items():
        cmd.append(f"--{k}={v}")
    return cmd


def parse_args(argv=None) -> argparse.Namespace:
    ap = argparse.ArgumentParser(description="Launch lerobot-train from a config file")
    ap.add_argument("--config", required=True, help="Training config YAML")
    ap.add_argument("--steps", type=int, default=None, help="Override training steps, useful for smoke tests")
    ap.add_argument("--batch-size", type=int, default=None, help="Override batch_size")
    ap.add_argument("--print-only", action="store_true", help="Print the command without executing it")
    return ap.parse_args(argv)


def main(argv=None) -> None:
    args = parse_args(argv)
    cfg = TrainConfig.from_yaml(args.config)
    if args.steps is not None:
        cfg.steps = args.steps
    if args.batch_size is not None:
        cfg.batch_size = args.batch_size

    cmd = build_command(cfg)
    print("Will execute:\n  " + " \\\n    ".join(cmd) + "\n")
    if args.print_only:
        return
    sys.exit(subprocess.call(cmd))


if __name__ == "__main__":
    main()
