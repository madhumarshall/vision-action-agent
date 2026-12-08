from __future__ import annotations

from dataclasses import asdict, dataclass, field
from enum import Enum
from typing import Any


class ActionStatus(str, Enum):
    SUCCEEDED = "succeeded"
    DENIED = "denied"
    INACTIVE = "inactive"
    DRY_RUN = "dry-run"
    FAILED = "failed"


@dataclass(frozen=True)
class Detection:
    label: str
    confidence: float
    x: int
    y: int
    width: int
    height: int

    def to_dict(self) -> dict[str, Any]:
        return asdict(self)


@dataclass
class VisionReport:
    prompt: str
    width: int
    height: int
    detections: list[Detection]
    summary: str
    safety_notes: list[str] = field(default_factory=list)
    provider: str = "local"

    def to_dict(self) -> dict[str, Any]:
        return {
            "prompt": self.prompt,
            "width": self.width,
            "height": self.height,
            "detections": [item.to_dict() for item in self.detections],
            "summary": self.summary,
            "safetyNotes": self.safety_notes,
            "provider": self.provider,
        }


@dataclass
class ActionResult:
    action: str
    status: ActionStatus
    message: str
    response: Any = None

    def to_dict(self) -> dict[str, Any]:
        return {
            "action": self.action,
            "status": self.status.value,
            "message": self.message,
            "response": self.response,
        }


class PolicyError(RuntimeError):
    pass
