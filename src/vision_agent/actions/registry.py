from __future__ import annotations

import ipaddress
import json
import urllib.request
from pathlib import Path
from typing import Any
from urllib.parse import urlparse

from vision_agent.core.audit import AuditLog
from vision_agent.core.types import ActionResult, ActionStatus, PolicyError

DESTRUCTIVE_TYPES = {"unlock", "move", "purchase", "delete", "transport", "medical", "robot"}


class ActionRegistry:
    def __init__(self, config_path: Path, audit: AuditLog | None = None) -> None:
        self.config_path = config_path
        self.audit = audit
        self.actions = self._load()

    def _load(self) -> dict[str, dict[str, Any]]:
        if not self.config_path.exists():
            return {}
        data = json.loads(self.config_path.read_text(encoding="utf-8"))
        actions = data.get("actions", {})
        if not isinstance(actions, dict):
            raise PolicyError("Action configuration must contain an actions object")
        return actions

    def list(self) -> list[dict[str, Any]]:
        return [
            {
                "id": name,
                "active": bool(config.get("active", False)),
                "type": config.get("type"),
                "destructive": str(config.get("type")) in DESTRUCTIVE_TYPES,
            }
            for name, config in self.actions.items()
        ]

    def execute(
        self,
        action_id: str,
        *,
        approved: bool = False,
        dry_run: bool = True,
        payload: dict[str, Any] | None = None,
    ) -> ActionResult:
        try:
            config = self.actions[action_id]
        except KeyError:
            result = ActionResult(action_id, ActionStatus.INACTIVE, "Action is not configured.")
            self._audit(result)
            return result
        if not config.get("active", False):
            result = ActionResult(action_id, ActionStatus.INACTIVE, "Action is registered but inactive.")
            self._audit(result)
            return result
        action_type = str(config.get("type", "http"))
        if action_type in DESTRUCTIVE_TYPES:
            result = ActionResult(
                action_id,
                ActionStatus.DENIED,
                "Destructive/physical action types must not be invoked by this local MVP.",
            )
            self._audit(result)
            return result
        if not approved:
            result = ActionResult(
                action_id,
                ActionStatus.DENIED,
                "Explicit per-action approval is required.",
            )
            self._audit(result)
            return result
        if dry_run:
            result = ActionResult(
                action_id,
                ActionStatus.DRY_RUN,
                "Validated action; no external request was sent.",
                {"endpoint": config.get("url")},
            )
            self._audit(result)
            return result
        if action_type != "http":
            result = ActionResult(action_id, ActionStatus.FAILED, f"Unsupported action type: {action_type}")
            self._audit(result)
            return result
        try:
            self._validate_url(str(config.get("url", "")))
            request = urllib.request.Request(
                str(config["url"]),
                data=json.dumps(payload or config.get("payload", {})).encode("utf-8"),
                headers={"Content-Type": "application/json"},
                method=str(config.get("method", "POST")).upper(),
            )
            with urllib.request.urlopen(request, timeout=min(int(config.get("timeout", 10)), 30)) as response:
                body = response.read(50_000).decode("utf-8", errors="replace")
            result = ActionResult(action_id, ActionStatus.SUCCEEDED, "Action completed.", {"status": response.status, "body": body})
        except Exception as exc:
            result = ActionResult(action_id, ActionStatus.FAILED, f"{type(exc).__name__}: {exc}")
        self._audit(result)
        return result

    @staticmethod
    def _validate_url(url: str) -> None:
        parsed = urlparse(url)
        if parsed.scheme not in {"http", "https"} or not parsed.hostname:
            raise PolicyError("Action URL must use HTTP or HTTPS")
        host = parsed.hostname.casefold()
        if host not in {"localhost", "127.0.0.1", "::1"}:
            try:
                address = ipaddress.ip_address(host)
            except ValueError:
                raise PolicyError("External hostnames are disabled; allow only localhost by exact address.")
            if not address.is_private and not address.is_loopback:
                raise PolicyError("Public-network action URLs are disabled.")
        if parsed.username or parsed.password or parsed.query:
            raise PolicyError("Action URL must not include credentials or query strings")

    def _audit(self, result: ActionResult) -> None:
        if self.audit:
            self.audit.write("action", result.to_dict())
