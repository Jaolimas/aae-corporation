"""Logs estruturados em JSON, uma linha por registro."""
import json
import logging
import sys
from datetime import datetime, timezone

_STD = set(logging.LogRecord("", 0, "", 0, "", (), None).__dict__) | {"message", "asctime", "taskName", "color_message"}


class JsonFormatter(logging.Formatter):
    def format(self, r):
        d = {"at": datetime.fromtimestamp(r.created, timezone.utc).isoformat(), "level": r.levelname.lower(), "logger": r.name, "message": r.getMessage()}
        d |= {k: v for k, v in r.__dict__.items() if k not in _STD}
        if r.exc_info:
            d["exception"] = self.formatException(r.exc_info)
        return json.dumps(d, ensure_ascii=False, default=str)


def setup() -> None:
    root = logging.getLogger("aae")
    if root.handlers:
        return
    if hasattr(sys.stderr, "reconfigure"):
        sys.stderr.reconfigure(encoding="utf-8")
    h = logging.StreamHandler()
    h.setFormatter(JsonFormatter())
    root.addHandler(h)
    root.setLevel(logging.INFO)
    root.propagate = False
