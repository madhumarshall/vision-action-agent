from __future__ import annotations

from pathlib import Path

import numpy as np

from vision_agent.core.audit import AuditLog
from vision_agent.core.reporting import build_report, filter_for_prompt
from vision_agent.core.types import VisionReport


class VisionAgent:
    def __init__(self, detector, audit: AuditLog | None = None) -> None:
        self.detector = detector
        self.audit = audit

    def analyze(self, frame: np.ndarray, prompt: str) -> VisionReport:
        if frame is None or getattr(frame, "ndim", 0) != 3:
            raise ValueError("A color image frame is required")
        height, width = frame.shape[:2]
        detections = self.detector.detect(frame)
        selected = filter_for_prompt(detections, prompt)
        report = build_report(prompt, width, height, selected, provider=self.detector.name)
        if self.audit:
            self.audit.write(
                "vision_analysis",
                {
                    "prompt": prompt,
                    "detection_count": len(report.detections),
                    "labels": [item.label for item in report.detections],
                    "image": "[NOT STORED]",
                },
            )
        return report
