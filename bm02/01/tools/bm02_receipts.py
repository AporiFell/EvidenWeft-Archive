"""Durable SDK event journal for BM02-01.

Self-contained re-implementation of the IC-01 `durable_receipts` contract so the
BM02-01 tooling archives without depending on historical workshop paths.

Every notification is appended with `fsync` before the runner acts on it, so a
crash leaves a recoverable prefix and a torn final line is distinguishable from
a complete record.
"""
from __future__ import annotations

import json
import os
from pathlib import Path


def _public_data(value):
    """Strip stream chunks and inline image bytes; keep the observable structure."""
    if isinstance(value, list):
        return [_public_data(item) for item in value]
    if not isinstance(value, dict):
        return value
    kind = value.get("type")
    if isinstance(kind, str) and kind.startswith("reasoning"):
        return {"type": kind}
    return {
        key: _public_data(item)
        for key, item in value.items()
        if key != "stream" and not (key == "data" and kind == "image")
    }


# Only these request-header fields may reach the public receipt.
_SAFE_REQUEST_KEYS = ("provider", "model", "reasoningEffort", "maxTokens")


class ReceiptJournal:
    """Append-only, fsync'd journal of session notifications for one run."""

    def __init__(self, path: Path):
        self.path = Path(path)
        self._file = self.path.open("xb")

    def record(self, notification, *, elapsed_seconds):
        method = notification.get("method")
        if method not in ("session.event", "session.status"):
            return
        if method == "session.status":
            record = _public_data(notification)
        else:
            params = notification["params"]
            event = params["event"]
            kind = event["type"]
            if kind == "request/header":
                # The header carries the full request config; retain only the
                # route identity fields that the lock pins.
                header = event.get("data", {}).get("header", {}) or {}
                config = header.get("config") or event.get("data", {}).get("config") or {}
                safe = {key: config[key] for key in _SAFE_REQUEST_KEYS if key in config}
                event = {"type": kind, "data": {"config": safe}}
            elif kind in ("request/body", "request/headers"):
                event = {"type": kind, "data": {}}
            else:
                event = _public_data(event)
            record = {
                "method": method,
                "params": {"sessionId": params["sessionId"], "event": event},
            }

        payload = {"elapsed_seconds": elapsed_seconds, "notification": record}
        line = json.dumps(payload, ensure_ascii=False, allow_nan=False).encode("utf-8")
        self._file.write(line + b"\n")
        self._file.flush()
        os.fsync(self._file.fileno())

    def close(self):
        self._file.close()

    def __enter__(self):
        return self

    def __exit__(self, *exc):
        self.close()


def read_committed(path: Path) -> tuple[list, bytes]:
    """Return complete records plus the trailing torn line, if any."""
    rows = []
    with Path(path).open("rb") as stream:
        for line in stream:
            if not line.endswith(b"\n"):
                return rows, line
            rows.append(json.loads(line))
    return rows, b""
