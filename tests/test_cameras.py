#!/usr/bin/env python
"""Simple camera test utility.

This script lists and tests camera devices without requiring the full LeRobot
runtime path.
"""

import subprocess


def list_available_cameras():
    """List available camera devices on the system."""
    print("=" * 70)
    print("  Available Camera Devices")
    print("=" * 70)

    print("\n[Method 1] Video device list:\n")
    try:
        result = subprocess.run(
            ["sh", "-c", "ls -l /dev/video* 2>/dev/null"],
            capture_output=True,
            text=True,
        )
        if result.stdout:
            print(result.stdout)
        else:
            print("No /dev/video* devices found")
    except Exception as e:
        print(f"Could not list video devices: {e}")

    print("\n[Method 2] v4l2 device details:\n")
    try:
        result = subprocess.run(
            ["v4l2-ctl", "--list-devices"],
            capture_output=True,
            text=True,
        )
        print(result.stdout)
    except FileNotFoundError:
        print("v4l2-ctl is not installed")
        print("Install with: sudo apt install v4l-utils")
    except Exception as e:
        print(f"Could not query v4l2 devices: {e}")

    print("\n[Method 3] OpenCV camera probing:\n")
    try:
        import cv2

        found_cameras = []
        for i in range(10):
            cap = cv2.VideoCapture(i)
            if cap.isOpened():
                ret, frame = cap.read()
                if ret:
                    h, w = frame.shape[:2]
                    found_cameras.append((i, w, h))
                    print(f"[OK] Camera index {i} - resolution: {w}x{h}")
                else:
                    print(f"[WARN] Camera index {i} opened but could not read a frame")
                cap.release()

        if not found_cameras:
            print("No usable cameras found")

    except ImportError:
        print("OpenCV is not installed, so camera probing cannot run")
        print("Install with: pip install opencv-python")
    except Exception as e:
        print(f"OpenCV probing failed: {e}")

    print("\n[Method 4] USB device list:\n")
    try:
        result = subprocess.run(
            ["lsusb"],
            capture_output=True,
            text=True,
        )
        for line in result.stdout.split("\n"):
            if any(keyword in line.lower() for keyword in ["camera", "webcam", "video", "uvc"]):
                print(f"  {line}")
    except Exception as e:
        print(f"Could not list USB devices: {e}")

    print("\n" + "=" * 70)
    print("  Usage Notes")
    print("=" * 70)
    print("\nCamera configuration examples:")
    print('  1. Use a device path (recommended): index_or_path="/dev/video0"')
    print("  2. Use a numeric index: index_or_path=0")
    print("\nNotes:")
    print("  - Some cameras expose multiple /dev/video* nodes")
    print("  - Prefer by-id paths to avoid index changes after reboot")
    print("  - Run 'ls -l /dev/v4l/by-id/' to inspect stable device paths")
    print()


def test_specific_camera(device_path_or_index):
    """Test one camera device path or numeric index."""
    try:
        import cv2
    except ImportError:
        print("Error: OpenCV is not installed")
        print("Install with: pip install opencv-python")
        return

    print("=" * 70)
    print(f"  Testing camera: {device_path_or_index}")
    print("=" * 70)

    try:
        try:
            camera_idx = int(device_path_or_index)
        except ValueError:
            camera_idx = device_path_or_index

        cap = cv2.VideoCapture(camera_idx)

        if not cap.isOpened():
            print(f"[ERROR] Could not open camera: {device_path_or_index}")
            return

        print("[OK] Camera opened")

        ret, frame = cap.read()
        if ret:
            h, w = frame.shape[:2]
            print("[OK] Frame read successfully")
            print(f"  Resolution: {w}x{h}")
            print(f"  dtype: {frame.dtype}")
            print(f"  shape: {frame.shape}")

            safe_name = str(device_path_or_index).replace("/", "_").replace("\\", "_")
            test_img_path = f"test_camera_{safe_name}.jpg"
            cv2.imwrite(test_img_path, frame)
            print(f"[OK] Test image saved: {test_img_path}")

            print("\nPress any key to close the preview window...")
            try:
                cv2.imshow(f"Camera Test - {device_path_or_index}", frame)
                cv2.waitKey(5000)
                cv2.destroyAllWindows()
            except Exception:
                print("(Could not display preview window; this may be a headless environment)")
        else:
            print("[ERROR] Could not read a frame")

        cap.release()

    except Exception as e:
        print(f"[ERROR] Test failed: {e}")
        import traceback

        traceback.print_exc()


if __name__ == "__main__":
    import argparse

    parser = argparse.ArgumentParser(
        description="Camera discovery and test utility",
        formatter_class=argparse.RawDescriptionHelpFormatter,
        epilog="""
Examples:
  python test_cameras.py --list              # list all cameras
  python test_cameras.py --test 0            # test camera index 0
  python test_cameras.py --test /dev/video0  # test a specific device
        """,
    )
    parser.add_argument(
        "--list",
        action="store_true",
        help="List all available camera devices",
    )
    parser.add_argument(
        "--test",
        type=str,
        metavar="DEVICE",
        help="Test a specific camera device path or index",
    )

    args = parser.parse_args()

    if args.list:
        list_available_cameras()
    elif args.test:
        test_specific_camera(args.test)
    else:
        parser.print_help()
