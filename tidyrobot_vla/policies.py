"""Policy loading based on the policy type in config.

Uses lerobot.policies.factory.get_policy_class, which lazy-loads by name and
supports act/smolvla/pi0/pi05/diffusion/vqbet/tdmpc and others. New policy
types do not need local project code changes.
"""

from __future__ import annotations

from lerobot.policies.factory import get_policy_class

from .config import PolicyConfig, resolve_path


def load_policy(policy_cfg: PolicyConfig):
    """Load a trained policy from config via from_pretrained."""
    policy_cls = get_policy_class(policy_cfg.type)
    path = resolve_path(policy_cfg.pretrained_path)
    if not path.exists():
        raise FileNotFoundError(
            f"Model checkpoint not found: {path}\n"
            f"  policy.type={policy_cfg.type}\n"
            f"  Train first, or update pretrained_path in configs/policy/{policy_cfg.type}.yaml."
        )
    return policy_cls.from_pretrained(str(path))
