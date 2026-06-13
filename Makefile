# TidyRobot-VLA command shortcuts.
# Usage: make <target> (requires GNU Make; on Windows, use the equivalent python commands directly).

DATASET ?= data/determ_tableclean_rgb_vla
POLICY  ?= smolvla

.PHONY: help install analyze train evaluate dry-run teleop calibrate record test

help:
	@echo "targets: install analyze train evaluate dry-run teleop calibrate record test"

install:           ## Development install (install lerobot from the repository root first)
	pip install -e .

analyze:           ## Analyze dataset composition
	python -m tidyrobot_vla.analyze --root $(DATASET)

train:             ## Train with the selected policy config
	python -m tidyrobot_vla.train --config configs/train/$(POLICY).yaml

evaluate:          ## Run deployment inference
	python -m tidyrobot_vla.evaluate --config configs/deploy.yaml --policy $(POLICY)

dry-run:           ## Validate config/model loading without hardware
	python -m tidyrobot_vla.evaluate --config configs/deploy.yaml --policy $(POLICY) --dry-run

teleop:            ## Run leader-to-follower teleoperation
	python -m tidyrobot_vla.teleoperate

calibrate:         ## Run two-arm calibration
	python -m tidyrobot_vla.calibrate

record:            ## Record data
	python -m tidyrobot_vla.record

test:              ## Run hardware tests
	pytest tests/
