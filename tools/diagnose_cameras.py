#!/usr/bin/env python
"""Camera diagnostics.

Tests whether the selected /dev/video* devices can open and read frames, and
compares the default OpenCV backend with V4L2 when available.

This consolidates the older test_camera_backend, test_camera_direct, and
test_v4l2_backend debug scripts.

Usage:
    python tools/diagnose_cameras.py                       # test default head/right_wrist devices
    python tools/diagnose_cameras.py /dev/video0 /dev/video2
"""

import sys

import cv2


def _fourcc_str(cap) -> str:
    v = int(cap.get(cv2.CAP_PROP_FOURCC))
    return "".join(chr((v >> (8 * i)) & 0xFF) for i in range(4))


def test_device(dev, backend_name, backend_flag) -> bool:
    cap = cv2.VideoCapture(dev, backend_flag) if backend_flag is not None else cv2.VideoCapture(dev)
    if not cap.isOpened():
        print(f"  [{backend_name:7s}] {dev}: [ERROR] cannot open")
        cap.release()
        return False
    ok, frame = cap.read()
    if not ok or frame is None:
        print(f"  [{backend_name:7s}] {dev}: [WARN] opened but failed to read a frame")
        cap.release()
        return False
    w = int(cap.get(cv2.CAP_PROP_FRAME_WIDTH))
    h = int(cap.get(cv2.CAP_PROP_FRAME_HEIGHT))
    fps = cap.get(cv2.CAP_PROP_FPS)
    print(f"  [{backend_name:7s}] {dev}: [OK] {w}x{h} @ {fps:.0f}fps fourcc={_fourcc_str(cap)} shape={frame.shape}")
    cap.release()
    return True


def main():
    devices = sys.argv[1:] or ["/dev/video0", "/dev/video2"]
    print("=" * 70)
    print("  Camera Diagnostics")
    print("=" * 70)
    backends = [("default", None), ("V4L2", getattr(cv2, "CAP_V4L2", None))]
    for dev in devices:
        print(f"\nDevice {dev}:")
        for name, flag in backends:
            if name == "V4L2" and flag is None:
                continue
            try:
                test_device(dev, name, flag)
            except Exception as e:
                print(f"  [{name:7s}] {dev}: [ERROR] {e}")
    print("\nTip: if the default backend fails but V4L2 works, add backend=v4l2 to the camera config.")


if __name__ == "__main__":
    main()
