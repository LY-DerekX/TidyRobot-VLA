"""TidyRobot-VLA: full workflow for table-cleanup VLA on a SO-follower single arm.

Provides a LeRobot-based record -> preprocess -> train -> deploy pipeline.
Recording and deployment are driven by YAML configs under configs/; switch models
by editing config rather than duplicating scripts.
"""

__version__ = "0.1.0"
