"""Build a synthetic tree shaped like Windows File Explorer, for tests.

It mimics the structure UIA reports (nested unnamed panes, icon images, text
children that repeat their parent's name, offscreen rows). It is not a real
capture. Real captures go in fixtures/real/.
"""
import json
import random

R = random.Random(3)


def node(role, name="", rect=(0, 0, 0, 0), children=(), **kw):
    return {"role": role, "name": name, "id": kw.get("id", ""), "cls": kw.get("cls", ""), "rect": list(rect),
            "enabled": kw.get("enabled", True), "offscreen": kw.get("offscreen", False),
            **({"value": kw["value"]} if "value" in kw else {}), "children": list(children)}


def wrap(child, depth=3, rect=(0, 0, 1600, 1000)):
    for _ in range(depth):
        child = node("Pane", "", rect, [child])
    return child


def row(i, y):
    name = f"report_{2026 - i % 3}_{i:03d}.xlsx"
    off = y > 960
    cells = [node("Edit", name, (400, y, 800, y + 28), offscreen=off),
             node("Text", "12/%02d/2026 3:%02d PM" % (1 + i % 28, i % 60), (800, y, 1000, y + 28), offscreen=off),
             node("Text", "Microsoft Excel Worksheet", (1000, y, 1250, y + 28), offscreen=off),
             node("Text", f"{R.randint(10, 900)}KB", (1250, y, 1350, y + 28), offscreen=off)]
    return node("ListItem", name, (380, y, 1580, y + 28),
                [node("Image", "", (384, y + 4, 404, y + 24), offscreen=off), *cells], offscreen=off)


nav = [node("TreeItem", n, (10, 200 + i * 30, 360, 228 + i * 30),
            [node("Image", "", (14, 204 + i * 30, 34, 224 + i * 30)), node("Text", n, (40, 200 + i * 30, 360, 228 + i * 30))])
       for i, n in enumerate(["Home", "Gallery", "Desktop", "Downloads", "Documents", "Pictures", "Music", "Videos", "This PC", "Network"])]
toolbar = [node("Button", n, (20 + i * 90, 110, 100 + i * 90, 150), [node("Image", "", (30 + i * 90, 115, 50 + i * 90, 135)), node("Text", n, (55 + i * 90, 115, 100 + i * 90, 145))])
           for i, n in enumerate(["New", "Cut", "Copy", "Paste", "Rename", "Share", "Delete", "Sort", "View"])]
rows = [row(i, 220 + i * 30) for i in range(140)]
header = [node("HeaderItem", n, (400 + i * 200, 190, 600 + i * 200, 218)) for i, n in enumerate(["Name", "Date modified", "Type", "Size"])]
tree = node("Window", "Documents - File Explorer", (0, 0, 1600, 1000), [
    node("TitleBar", "", (0, 0, 1600, 40), [node("Button", "Minimize", (1450, 0, 1500, 40)), node("Button", "Maximize", (1500, 0, 1550, 40)), node("Button", "Close", (1550, 0, 1600, 40))]),
    wrap(node("ToolBar", "", (0, 100, 1600, 160), toolbar), 2),
    wrap(node("Edit", "Address", (200, 50, 1100, 90), value="C:\\Users\\mj\\Documents"), 2),
    wrap(node("Edit", "Search", (1150, 50, 1580, 90), value=""), 2),
    wrap(node("Tree", "Navigation Pane", (0, 180, 370, 980), nav), 3),
    wrap(node("List", "Items View", (380, 180, 1580, 980), [node("Header", "", (380, 185, 1580, 218), header), *rows,
                                                         node("ScrollBar", "Vertical", (1580, 180, 1600, 980))]), 4),
    node("StatusBar", "", (0, 980, 1600, 1000), [node("Text", "140 items", (10, 980, 200, 1000))]),
])
json.dump(tree, open("fixtures/explorer_synthetic.json", "w", encoding="utf-8"), ensure_ascii=False)
