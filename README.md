# TidyRobot-VLA

TidyRobot-VLA is a robot VLA project for the **Starbucks tabletop cleanup** scenario. It targets SO-101 / XLerobot arms clearing cups, napkins, and similar tabletop items into a designated area.

The project architecture is built on top of [LeRobot](https://github.com/huggingface/lerobot). To use it, copy this project folder into the `examples/` directory of a LeRobot checkout and run it as a LeRobot example project.

The project keeps the full workflow in one small package:

```text
hardware calibration / teleoperation
    -> record a LeRobot v3.0 dataset
    -> analyze and normalize language task labels
    -> fine-tune VLA / ACT policies
    -> deploy with YAML-driven inference
```

The recommended default path is **SmolVLA fine-tuning + asynchronous Orin inference**. ACT is kept as a lightweight baseline, and pi0 is available as a future stronger-generalization policy option.

## Directory Layout

```text
examples/TidyRobot-VLA/
+-- configs/
|   +-- deploy.yaml                  # Deployment entry config: robot + policy + episode settings
|   +-- robot/so101_follower.yaml    # SO-101 leader/follower ports and dual-camera config
|   +-- policy/
|   |   +-- act.yaml                 # ACT checkpoint config
|   |   +-- pi0.yaml                 # pi0 checkpoint placeholder
|   |   +-- smolvla.yaml             # SmolVLA checkpoint config
|   +-- train/smolvla.yaml           # SmolVLA training config
+-- data/
|   +-- determ_tableclean_rgb_vla/   # LeRobot v3.0 RGB dataset
+-- models/
|   +-- pretrained_model_act/        # Existing ACT checkpoint
|   +-- pretrained_model_smolvla/    # Existing/reference SmolVLA checkpoint
+-- tidyrobot_vla/
|   +-- config.py                    # YAML loading and relative path resolution
|   +-- robot.py                     # Build follower/leader/cameras from YAML
|   +-- policies.py                  # Load LeRobot policies by type
|   +-- calibrate.py                 # Synchronized two-arm calibration
|   +-- teleoperate.py               # leader -> follower teleoperation
|   +-- record.py                    # Record a LeRobot dataset
|   +-- replay.py                    # Replay one episode's actions
|   +-- analyze.py                   # Read-only dataset analysis
|   +-- train.py                     # Training command wrapper
|   +-- evaluate.py                  # Unified deployment inference
+-- tools/                           # Camera and motor diagnostics
+-- tests/                           # Hardware smoke tests
+-- evaluate.py                      # Thin top-level entry point
+-- Makefile                         # Common command shortcuts
+-- pyproject.toml                   # Package definition
```

`data/`, `models/`, `outputs/`, and `checkpoints/` are ignored by git and are intended for local experiment assets.

## Installation

Run from this project directory:

```bash
cd examples/TidyRobot-VLA

# Install the root LeRobot package first.
pip install -e ../..

# Install this downstream package.
pip install -e .

# Optional: install test dependencies.
pip install -e ".[dev]"
```

After installation, both styles work:

```bash
python -m tidyrobot_vla.evaluate --config configs/deploy.yaml
tidyrobot-evaluate --config configs/deploy.yaml
```

On Windows, prefer `python -m ...`. On Orin/Linux, hardware paths come from `configs/robot/so101_follower.yaml`.

## Core Configuration

### Robot Config

`configs/robot/so101_follower.yaml` defines:

- `follower`: the right-arm execution side, default `type: so101_follower`
- `leader`: the left-arm teleoperation side, used by record and teleop
- `control_frequency: 30`
- two RGB cameras:
  - `head`
  - `right_wrist`

Use `/dev/serial/by-id/...` paths when possible so USB device names stay stable after reboots.

### Deployment Config

`configs/deploy.yaml` is the top-level inference config:

```yaml
robot: configs/robot/so101_follower.yaml
policy: configs/policy/smolvla.yaml

fps: 30
num_episodes: 10
episode_time_s: 60
reset_time_s: 30
display_data: true
```

Switch policies in either of these ways:

```bash
python evaluate.py --policy smolvla
python evaluate.py --policy act
python evaluate.py --policy configs/policy/smolvla.yaml
```

### Policy Config

`configs/policy/*.yaml` only describes the policy type, checkpoint, device, and language instruction used at deployment time:

```yaml
type: smolvla
pretrained_path: models/train_smolvla_tableclean/checkpoints/last/pretrained_model
task: "Clean up the table"
device: cuda
```

The `task` string must match the task text used during training. This project standardizes table cleanup as:

```text
Clean up the table
```

## Dataset

Current dataset directory:

```text
data/determ_tableclean_rgb_vla
```

According to `meta/info.json`, this is a LeRobot v3.0 RGB dataset:

| Item | Value |
| --- | --- |
| robot_type | `so_follower` |
| episodes | 1458 |
| frames | 1,333,194 |
| fps | 30 |
| tasks | 1 |
| action/state dimension | 6 |
| cameras | `observation.images.head`, `observation.images.right_wrist` |
| depth | none, RGB only |

Action and state both use six joints:

```text
shoulder_pan.pos
shoulder_lift.pos
elbow_flex.pos
wrist_flex.pos
wrist_roll.pos
gripper.pos
```

Analyze the dataset:

```bash
python -m tidyrobot_vla.analyze --root data/determ_tableclean_rgb_vla
make analyze
```

Note: `info.json` describes the full dataset. If only part of the parquet/video files are present locally, complete the sync before real training.

## Common Commands

The `Makefile` provides shortcuts. Defaults are `DATASET=data/determ_tableclean_rgb_vla` and `POLICY=smolvla`.

```bash
make help
make install
make analyze
make train
make dry-run
make evaluate
make teleop
make calibrate
make record
make test
```

The sections below show the raw Python commands.

## Hardware Workflow

### 1. Camera Diagnostics

```bash
python tools/diagnose_cameras.py
python tools/diagnose_cameras.py /dev/video0 /dev/video2
```

If the default OpenCV backend fails but V4L2 works, add backend support to the camera config before recording.

### 2. Motor Diagnostics

```bash
python tools/diagnose_motors.py
python tools/check_torque.py
python tools/scan_motors.py
```

Some diagnostic scripts still hard-code `/dev/ttyACM0` or `/dev/ttyACM1`. If your robot uses `/dev/serial/by-id/...`, treat `configs/robot/so101_follower.yaml` as the source of truth and update those scripts if needed.

### 3. Synchronized Two-Arm Calibration

```bash
python -m tidyrobot_vla.calibrate
make calibrate
```

Calibration disables torque so both arms can move freely. Keep leader and follower in corresponding poses:

1. Move both arms to the middle of their motion range. This becomes normalized zero.
2. Move all joints through their full ranges together.
3. Save calibration files for both arms.

### 4. Teleoperation

```bash
python -m tidyrobot_vla.teleoperate
make teleop
```

Move the leader arm by hand while the follower arm mirrors it. Use this to verify calibration, direction, range, and torque.

## Recording Data

Recording uses leader-follower teleoperation while saving follower observations and two camera streams.

```bash
python -m tidyrobot_vla.record \
  --repo-id tidyrobot/tableclean \
  --num-episodes 20 \
  --task "Clean up the table"
```

Useful options:

```bash
--robot configs/robot/so101_follower.yaml
--fps 30
--episode-time 60
--reset-time 30
--root data/my_dataset
--add-timestamp
--push-to-hub
--no-display
```

Local save example:

```bash
python -m tidyrobot_vla.record \
  --repo-id determ_tableclean_rgb_vla \
  --root data/determ_tableclean_rgb_vla \
  --num-episodes 50 \
  --task "Clean up the table"
```

For language-conditioned VLA training, avoid mixing batch IDs, object categories, or dates into the task text. Otherwise the same cleanup behavior becomes many different language tasks. This project uses one task string: `"Clean up the table"`.

## Replaying Data

Replay one episode's actions to validate that the data and calibration are usable:

```bash
python -m tidyrobot_vla.replay \
  --repo-id determ_tableclean_rgb_vla \
  --root data/determ_tableclean_rgb_vla \
  --episode 0
```

Replay directly moves the robot. Clear the workspace and make sure you can stop power quickly.

## Training

Current training config:

```text
configs/train/smolvla.yaml
```

It maps to `lerobot-train` arguments:

```yaml
policy_type: smolvla
pretrained_base: lerobot/smolvla_base
dataset_root: data/determ_tableclean_rgb_vla
dataset_repo_id: determ_tableclean_rgb_vla
output_dir: models/train_smolvla_tableclean
batch_size: 64
steps: 20000
device: cuda
extra_args:
  save_freq: 5000
  log_freq: 200
```

Print the training command only:

```bash
python -m tidyrobot_vla.train --config configs/train/smolvla.yaml --print-only
```

Smoke training:

```bash
python -m tidyrobot_vla.train \
  --config configs/train/smolvla.yaml \
  --steps 50 \
  --batch-size 4
```

Full training:

```bash
python -m tidyrobot_vla.train --config configs/train/smolvla.yaml
make train
```

Default output path:

```text
models/train_smolvla_tableclean/checkpoints/last/pretrained_model
```

`configs/policy/smolvla.yaml` points to that path by default.

## Deployment Inference

Start with a dry run to verify the config, checkpoint, and pre/post processors:

```bash
python evaluate.py --config configs/deploy.yaml --dry-run
make dry-run
```

Run with hardware:

```bash
python evaluate.py --config configs/deploy.yaml
make evaluate
```

The deployment script:

1. Reads `configs/deploy.yaml`.
2. Loads `configs/policy/*.yaml`.
3. Loads the policy through `lerobot.policies.factory.get_policy_class`.
4. Creates LeRobot pre/post processors.
5. Builds the follower and dual cameras.
6. Runs closed-loop control through `record_loop`.

Keyboard handling comes from LeRobot's keyboard listener. Press `s` to stop the full inference run. Reset the scene manually between episodes.

## Orin Edge Inference Notes

For a 64GB Orin, start with SmolVLA:

| Model | Current project status | Weight size | Role |
| --- | --- | ---: | --- |
| SmolVLA | `models/pretrained_model_smolvla` / training output path | about 1.08 GB | Main edge deployment path |
| ACT | `models/pretrained_model_act` | about 0.19 GB | Non-language lightweight baseline |
| pi0 | policy config placeholder only | not included | Future stronger-generalization experiment |

If synchronous inference pauses at action chunk boundaries, switch to LeRobot asynchronous inference and run the policy server and robot client as separate processes. `tidyrobot_vla/evaluate.py` keeps an example command; use the current LeRobot `--help` output as the final reference:

```bash
python -m lerobot.async_inference.policy_server --host=0.0.0.0 --port=8080

python -m lerobot.async_inference.robot_client \
  --server_address=127.0.0.1:8080 \
  --policy_type=smolvla \
  --pretrained_name_or_path=models/train_smolvla_tableclean/checkpoints/last/pretrained_model \
  --policy_device=cuda \
  --actions_per_chunk=50 \
  --task="Clean up the table" \
  --fps=30
```





