#!/usr/bin/env python
"""Top-level deployment entry point.

Equivalent to `python -m tidyrobot_vla.evaluate`, with a shorter command:
    python evaluate.py --config configs/deploy.yaml
    python evaluate.py --policy act
    python evaluate.py --dry-run

The real logic lives in tidyrobot_vla/evaluate.py, and configuration lives in configs/.
Switch policies through YAML rather than editing this file.
"""

from tidyrobot_vla.evaluate import main

if __name__ == "__main__":
    main()
