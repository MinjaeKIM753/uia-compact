"""Read a live window into the dict tree `compact()` takes. Windows only.

Needs `pip install uiautomation`.
"""

from __future__ import annotations

import sys
from typing import Any


def _require():
    if sys.platform != "win32":
        raise RuntimeError("extract needs Windows. compact() itself runs anywhere.")
    import uiautomation as auto  # noqa: WPS433
    return auto


def _node(ctrl: Any) -> dict:
    r = ctrl.BoundingRectangle
    node = {
        "role": ctrl.ControlTypeName.replace("Control", ""),
        "name": ctrl.Name or "",
        "id": ctrl.AutomationId or "",
        "cls": ctrl.ClassName or "",
        "rect": [r.left, r.top, r.right, r.bottom],
        "enabled": bool(ctrl.IsEnabled),
        "offscreen": bool(ctrl.IsOffscreen),
    }
    if node["role"] in ("Edit", "ComboBox", "Document"):
        try:
            node["value"] = ctrl.GetValuePattern().Value
        except Exception:
            pass
    return node


def tree(window: Any = None, max_depth: int = 40, max_nodes: int = 5000) -> dict:
    """Dict tree of `window` (default: the foreground window)."""
    auto = _require()
    if window is None:
        window = auto.GetForegroundControl().GetTopLevelControl()
    seen = 0

    def walk(ctrl: Any, depth: int) -> dict:
        nonlocal seen
        seen += 1
        n = _node(ctrl)
        if depth < max_depth and seen < max_nodes:
            n["children"] = [walk(c, depth + 1) for c in ctrl.GetChildren()]
        return n

    return walk(window, 0)


def find_window(title_part: str) -> Any:
    auto = _require()
    for w in auto.GetRootControl().GetChildren():
        if title_part.lower() in (w.Name or "").lower():
            return w
    raise LookupError(f"no top-level window with '{title_part}' in its title")


def list_windows(include_offscreen: bool = False) -> list[dict]:
    """Top-level windows that have a title. Windows only.

    File Explorer titles itself by the open folder (e.g. "다운로드"), not
    "파일 탐색기", so this is how you find the title to pass to `--title`.
    """
    auto = _require()
    out = []
    for w in auto.GetRootControl().GetChildren():
        name = (w.Name or "").strip()
        if not name:
            continue
        offscreen = bool(w.IsOffscreen)
        if offscreen and not include_offscreen:
            continue
        r = w.BoundingRectangle
        out.append({
            "title": name,
            "cls": w.ClassName or "",
            "role": w.ControlTypeName.replace("Control", ""),
            "rect": [r.left, r.top, r.right, r.bottom],
            "offscreen": offscreen,
        })
    return out
