from __future__ import annotations

from collections import Counter

from vision_agent.core.types import Detection, VisionReport


def build_report(
    prompt: str,
    width: int,
    height: int,
    detections: list[Detection],
    *,
    provider: str,
) -> VisionReport:
    counts = Counter(item.label for item in detections)
    if counts:
        described = ", ".join(f"{count} {label}{'' if count == 1 else 's'}" for label, count in counts.most_common())
        summary = f"I detected {described}. "
        positions = []
        for detection in sorted(detections, key=lambda item: -item.confidence)[:6]:
            positions.append(
                f"{detection.label} ({detection.confidence:.0%}) at "
                f"{_position(detection, width, height)}"
            )
        summary += "Main detections: " + "; ".join(positions) + "."
    else:
        summary = "I did not detect a supported object in this frame."
    return VisionReport(
        prompt=prompt,
        width=width,
        height=height,
        detections=detections,
        summary=summary,
        safety_notes=[
            "The frame was processed locally.",
            "Detections are probabilistic and should not be used as sole safety evidence.",
        ],
        provider=provider,
    )


def filter_for_prompt(detections: list[Detection], prompt: str) -> list[Detection]:
    words = {word.strip(".,?!").casefold() for word in prompt.split()}
    matches = [item for item in detections if item.label.casefold() in words]
    return matches or detections


def _position(detection: Detection, width: int, height: int) -> str:
    center_x = detection.x + detection.width / 2
    center_y = detection.y + detection.height / 2
    horizontal = "left" if center_x < width / 3 else "right" if center_x > 2 * width / 3 else "center"
    vertical = "upper" if center_y < height / 3 else "lower" if center_y > 2 * height / 3 else "middle"
    return f"{vertical}-{horizontal}"
