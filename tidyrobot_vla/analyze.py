"""Read-only dataset analysis for LeRobot datasets.

Reports task composition, semantic categories, episode/frame counts, and
video/data sizes.

Usage:
    python -m tidyrobot_vla.analyze --root data/determ_tableclean_rgb_vla
"""

from __future__ import annotations

import argparse
import glob
import os

import pandas as pd

from .config import resolve_path


def _first_task(v) -> str:
    if hasattr(v, "__len__") and not isinstance(v, str):
        v = list(v)
        return str(v[0]) if v else ""
    return str(v)


def _classify(s: str) -> str:
    s = s.lower()
    if "cup" in s:
        return "cup"
    if "napkin" in s or "nupkin" in s:
        return "napkin"
    return "other/ambiguous"


def analyze(root: str) -> None:
    root = str(resolve_path(root))
    meta = os.path.join(root, "meta")
    tasks = pd.read_parquet(os.path.join(meta, "tasks.parquet"))
    print(f"Dataset: {root}")
    print(f"tasks.parquet: {len(tasks)} task strings\n")

    ep = pd.concat(
        [pd.read_parquet(f) for f in glob.glob(os.path.join(meta, "episodes", "**", "*.parquet"), recursive=True)],
        ignore_index=True,
    )
    ep["task_str"] = ep["tasks"].apply(_first_task)
    ep["cls"] = ep["task_str"].apply(_classify)
    has_len = "length" in ep.columns

    print("=== By Semantic Category ===")
    print(f"{'category':18s} {'episodes':>9s} {'frames':>10s}")
    for cls in ["cup", "napkin", "other/ambiguous"]:
        sub = ep[ep["cls"] == cls]
        frames = int(sub["length"].sum()) if has_len else 0
        print(f"{cls:18s} {len(sub):9d} {frames:10d}")
    print(f"{'total':18s} {len(ep):9d} {int(ep['length'].sum()) if has_len else 0:10d}")

    print("\n=== By Task Batch ===")
    g = (
        ep.groupby("task_str")
        .agg(
            eps=("episode_index", "count"),
            frames=("length", "sum") if has_len else ("episode_index", "count"),
            ep_min=("episode_index", "min"),
            ep_max=("episode_index", "max"),
        )
        .reset_index()
    )
    g["cls"] = g["task_str"].apply(_classify)
    for _, r in g.sort_values(["cls", "task_str"]).iterrows():
        print(
            f"  [{r['cls']:16s}] {r['eps']:4d}eps {int(r['frames']):8d}f  "
            f"ep{int(r['ep_min'])}-{int(r['ep_max'])}  {r['task_str']}"
        )

    total_v = sum(os.path.getsize(f) for f in glob.glob(os.path.join(root, "videos", "**", "*.mp4"), recursive=True))
    total_d = sum(os.path.getsize(f) for f in glob.glob(os.path.join(root, "data", "**", "*.parquet"), recursive=True))
    print(f"\nvideos: {total_v / 1e9:.2f} GB | data parquet: {total_d / 1e6:.1f} MB")


def parse_args(argv=None) -> argparse.Namespace:
    ap = argparse.ArgumentParser(description="Analyze LeRobot dataset composition")
    ap.add_argument("--root", required=True, help="Dataset root directory")
    return ap.parse_args(argv)


def main(argv=None) -> None:
    analyze(parse_args(argv).root)


if __name__ == "__main__":
    main()
