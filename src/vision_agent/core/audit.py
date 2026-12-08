from __future__ import annotations

import json
from datetime import UTC, datetime
from pathlib import Path
from typing import Any


class AuditLog:
    def __init__(self, path: Path) -> None:
        self.path = path
        self.path.parent.mkdir(parents=True, exist_ok=True)

    def write(self, event_type: str, data: dict[str, Any]) -> None:
        record = {
            "at": datetime.now(UTC).isoformat(),
            "type": event_type,
            "data": self._redact(data),
        }
        with self.path.open("a", encoding="utf-8") as handle:
            handle.write(json.dumps(record, ensure_ascii=False) + "\n")

    @staticmethod
    def _redact(value: Any) -> Any:
        if isinstance(value, dict):
            result = {}
            for key, item in value.items():
                if any(word in key.casefold() for word in ("token", "secret", "password", "authorization")):
                    result[key] = "[REDACTED]"
                elif key.casefold() in {"image", "image_base64", "frame"}:
                    result[key] = "[NOT STORED]"
                else:
                    result[key] = AuditLog._redact(item)
            return result
        if isinstance(value, list):
            return [AuditLog._redact(item) for item in value]
        return value
