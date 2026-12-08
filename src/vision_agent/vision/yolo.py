from __future__ import annotations

from pathlib import Path

import numpy as np

from vision_agent.core.types import Detection


class YoloDetector:
    name = "local-yolo"

    def __init__(
        self,
        model: str = "yolo11n.pt",
        *,
        confidence: float = 0.35,
        device: str = "auto",
    ) -> None:
        self.model_name = model
        self.confidence = confidence
        self.device = device
        self._model = None

    @property
    def model(self):
        if self._model is None:
            try:
                from ultralytics import YOLO
            except ImportError as exc:
                raise RuntimeError(
                    "Ultralytics is not installed. Run the documented pip install command."
                ) from exc
            if Path(self.model_name).exists() or "/" in self.model_name or "\\" in self.model_name:
                self._model = YOLO(self.model_name)
            else:
                model_path = Path(__file__).resolve().parents[3] / "models" / self.model_name
                self._model = YOLO(str(model_path) if model_path.exists() else self.model_name)
        return self._model

    def detect(self, frame: np.ndarray) -> list[Detection]:
        results = self.model.predict(
            source=frame,
            conf=self.confidence,
            device=None if self.device == "auto" else self.device,
            verbose=False,
        )
        detections = []
        for result in results:
            names = result.names
            for box in result.boxes:
                class_id = int(box.cls.item())
                x1, y1, x2, y2 = [int(value) for value in box.xyxy[0].tolist()]
                detections.append(
                    Detection(
                        str(names[class_id]),
                        float(box.conf.item()),
                        max(0, x1),
                        max(0, y1),
                        max(0, x2 - x1),
                        max(0, y2 - y1),
                    )
                )
        return detections

    def preload(self) -> dict[str, str]:
        self.model
        return {"provider": self.name, "model": self.model_name, "confidence": str(self.confidence)}
