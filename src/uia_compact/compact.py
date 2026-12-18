"""Shrink a UI Automation tree into a short numbered list an LLM can act on.

Input is a plain dict tree, so this module runs anywhere. `extract.py` builds
that dict on Windows.

Node keys: role, name, id (AutomationId), cls (ClassName), rect [l, t, r, b],
enabled, offscreen, value, children.
"""

from __future__ import annotations

from dataclasses import dataclass, field
from typing import Any

INTERACTIVE = {
    "Button", "SplitButton", "CheckBox", "RadioButton", "ComboBox", "Edit", "Hyperlink",
    "ListItem", "MenuItem", "TabItem", "TreeItem", "DataItem", "Slider", "Spinner",
    "Document", "ScrollBar", "Thumb", "HeaderItem", "Calendar", "AppBar",
}
CONTAINER = {"Pane", "Group", "Custom", "Window", "Toolbar", "ToolBar", "MenuBar", "Menu", "Tab", "List", "Tree",
             "DataGrid", "Table", "StatusBar", "TitleBar", "Header"}
DECOR = {"Image", "Separator", "Thumb"}
SHORT = {
    "Button": "btn", "SplitButton": "split", "CheckBox": "check", "RadioButton": "radio", "ComboBox": "combo",
    "Edit": "edit", "Hyperlink": "link", "ListItem": "item", "MenuItem": "menu", "TabItem": "tab",
    "TreeItem": "node", "DataItem": "row", "Text": "text", "Document": "doc", "Slider": "slider",
    "ScrollBar": "scroll", "HeaderItem": "col", "Window": "win", "Group": "group", "List": "list",
    "Tree": "tree", "Toolbar": "bar", "ToolBar": "bar", "MenuBar": "menubar", "Tab": "tabs", "Pane": "pane",
    "DataGrid": "grid", "Table": "grid", "StatusBar": "status", "TitleBar": "title",
}


@dataclass
class Options:
    max_items: int = 12
    """Keep this many items of a long list, summarise the rest."""
    max_name: int = 60
    keep_scrollbars: bool = False
    keep_text: bool = True
    """Static text is context (labels, messages). Turn off for the shortest output."""
    window: tuple[int, int, int, int] | None = None
    """Drop nodes whose centre falls outside this rect. Defaults to the root's rect."""


@dataclass
class Compact:
    text: str
    targets: dict[int, tuple[int, int]] = field(default_factory=dict)
    """number -> screen point to click"""
    kept: int = 0
    total: int = 0

    def point(self, n: int) -> tuple[int, int]:
        return self.targets[n]


def _center(rect: list[int] | None) -> tuple[int, int] | None:
    if not rect or len(rect) != 4:
        return None
    l, t, r, b = rect
    if r - l <= 1 or b - t <= 1:
        return None
    return (l + r) // 2, (t + b) // 2


def _inside(pt: tuple[int, int], win: tuple[int, int, int, int]) -> bool:
    return win[0] <= pt[0] <= win[2] and win[1] <= pt[1] <= win[3]


def _clip(s: str, n: int) -> str:
    s = " ".join((s or "").split())
    return s if len(s) <= n else s[: n - 1] + "…"


def count(node: dict) -> int:
    return 1 + sum(count(c) for c in node.get("children") or [])


def _prune(node: dict, opt: Options, win) -> list[dict]:
    """Return the nodes that replace `node` in its parent's child list (0, 1 or many)."""
    role = node.get("role", "")
    name = _clip(node.get("name", ""), opt.max_name)
    if node.get("offscreen"):
        return []
    c = _center(node.get("rect"))
    if c is None and role not in CONTAINER:
        return []
    if c is not None and win and not _inside(c, win):
        return []
    if role == "ScrollBar" and not opt.keep_scrollbars:
        return []

    kids: list[dict] = []
    for ch in node.get("children") or []:
        kids.extend(_prune(ch, opt, win))

    # A child that only repeats its parent's name adds nothing (Text label, in-place rename Edit).
    kids = [k for k in kids if not (k["name"] == name and not k["kids"] and k["role"] in ("Text", "Edit"))]
    # Rows: fold plain text cells into the row's own line.
    detail = ""
    if role in ("ListItem", "DataItem", "TreeItem") and kids and all(k["role"] == "Text" and not k["kids"] for k in kids):
        detail = " · ".join(k["name"] for k in kids)
        kids = []

    out = {"role": role, "name": name, "detail": detail, "value": _clip(str(node.get("value") or ""), opt.max_name),
           "enabled": node.get("enabled", True), "c": c, "kids": kids}

    if role in DECOR and not name:
        return []
    if role == "Text" and (not opt.keep_text or not name):
        return []
    # Unnamed containers are just wrappers: hand their children up.
    if role in CONTAINER and not name and role not in ("List", "Tree", "DataGrid", "Table", "Menu"):
        return kids
    if role not in INTERACTIVE and role not in CONTAINER and role != "Text" and not name and not kids:
        return []
    if role in CONTAINER and not kids:
        return [] if role not in ("Window",) else [out]
    return [out]


def compact(root: dict, opt: Options | None = None) -> Compact:
    opt = opt or Options()
    win = opt.window or (tuple(root["rect"]) if root.get("rect") else None)
    total = count(root)
    top = _prune(root, opt, win)
    lines: list[str] = []
    targets: dict[int, tuple[int, int]] = {}
    kept = 0

    def emit(n: dict, depth: int) -> None:
        nonlocal kept
        kept += 1
        role = SHORT.get(n["role"], n["role"].lower())
        label = f' "{n["name"]}"' if n["name"] else ""
        val = f' = "{n["value"]}"' if n["value"] and n["value"] != n["name"] else ""
        off = " (off)" if not n["enabled"] else ""
        if n.get("detail"):
            val += f" · {n['detail']}"
        if n["role"] in INTERACTIVE and n["c"] is not None and n["enabled"]:
            k = len(targets) + 1
            targets[k] = n["c"]
            lines.append(f'{"  " * depth}[{k}] {role}{label}{val}{off}')
        else:
            lines.append(f'{"  " * depth}{role}{label}{val}{off}')
        kids = n["kids"]
        same = [k for k in kids if k["role"] in ("ListItem", "TreeItem", "DataItem", "MenuItem")]
        if len(same) > opt.max_items:
            shown = set(map(id, same[: opt.max_items]))
            same_ids = set(map(id, same))
            rest = len(same) - opt.max_items
            for k in kids:
                if id(k) in same_ids and id(k) not in shown:
                    continue
                emit(k, depth + 1)
            lines.append(f'{"  " * (depth + 1)}… {rest} more {SHORT.get(same[0]["role"], "item")}s')
        else:
            for k in kids:
                emit(k, depth + 1)

    for n in top:
        emit(n, 0)
    return Compact("\n".join(lines), targets, kept, total)


def naive(root: dict) -> str:
    """The dump most scripts start with: every node, every property, indented."""
    lines: list[str] = []

    def walk(n: dict, d: int) -> None:
        props = ", ".join(f"{k}={n[k]!r}" for k in ("role", "name", "id", "cls", "rect", "enabled", "offscreen", "value") if k in n)
        lines.append("  " * d + props)
        for c in n.get("children") or []:
            walk(c, d + 1)

    walk(root, 0)
    return "\n".join(lines)
