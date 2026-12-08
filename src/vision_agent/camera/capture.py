from __future__ import annotations

import base64
from pathlib import Path

import cv2
import numpy as np


def read_image(path: str | Path) -> np.ndarray:
    frame = cv2.imread(str(path))
    if frame is None:
        raise ValueError(f"Unable to read image: {path}")
    return frame


def decode_base64_jpeg(value: str) -> np.ndarray:
    header, separator, payload = value.partition(",")
    if separator and header.startswith("data:image/"):
        value = payload
    try:
        raw = base64.b64decode(value, validate=True)
        frame = cv2.imdecode(np.frombuffer(raw, np.uint8), cv2.IMREAD_COLOR)
    except (ValueError, base64.binascii.Error) as exc:
        raise ValueError("Invalid base64 image data") from exc
    if frame is None:
        raise ValueError("Unable to decode image")
    return frame


def capture_camera(index: int = 0, *, warmup_frames: int = 5) -> np.ndarray:
    camera = cv2.VideoCapture(index)
    if not camera.isOpened():
        camera.release()
        raise RuntimeError(f"Camera index {index} is unavailable or permission was denied")
    try:
        frame = None
        for _ in range(max(1, warmup_frames)):
            ok, current = camera.read()
            if ok:
                frame = current
        if frame is None:
            raise RuntimeError("Camera opened but did not return a frame")
        return frame
    finally:
        camera.release()
