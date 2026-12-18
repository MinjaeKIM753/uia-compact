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
             node("Text", "2026-12-%02d 오후 3:%02d" % (1 + i % 28, i % 60), (800, y, 1000, y + 28), offscreen=off),
             node("Text", "Microsoft Excel 워크시트", (1000, y, 1250, y + 28), offscreen=off),
             node("Text", f"{R.randint(10, 900)}KB", (1250, y, 1350, y + 28), offscreen=off)]
    return node("ListItem", name, (380, y, 1580, y + 28),
                [node("Image", "", (384, y + 4, 404, y + 24), offscreen=off), *cells], offscreen=off)


nav = [node("TreeItem", n, (10, 200 + i * 30, 360, 228 + i * 30),
            [node("Image", "", (14, 204 + i * 30, 34, 224 + i * 30)), node("Text", n, (40, 200 + i * 30, 360, 228 + i * 30))])
       for i, n in enumerate(["홈", "갤러리", "바탕 화면", "다운로드", "문서", "사진", "음악", "동영상", "내 PC", "네트워크"])]
toolbar = [node("Button", n, (20 + i * 90, 110, 100 + i * 90, 150), [node("Image", "", (30 + i * 90, 115, 50 + i * 90, 135)), node("Text", n, (55 + i * 90, 115, 100 + i * 90, 145))])
           for i, n in enumerate(["새로 만들기", "잘라내기", "복사", "붙여넣기", "이름 바꾸기", "공유", "삭제", "정렬", "보기"])]
rows = [row(i, 220 + i * 30) for i in range(140)]
header = [node("HeaderItem", n, (400 + i * 200, 190, 600 + i * 200, 218)) for i, n in enumerate(["이름", "수정한 날짜", "유형", "크기"])]
tree = node("Window", "문서 - 파일 탐색기", (0, 0, 1600, 1000), [
    node("TitleBar", "", (0, 0, 1600, 40), [node("Button", "최소화", (1450, 0, 1500, 40)), node("Button", "최대화", (1500, 0, 1550, 40)), node("Button", "닫기", (1550, 0, 1600, 40))]),
    wrap(node("ToolBar", "", (0, 100, 1600, 160), toolbar), 2),
    wrap(node("Edit", "주소", (200, 50, 1100, 90), value="C:\\Users\\mj\\Documents"), 2),
    wrap(node("Edit", "검색", (1150, 50, 1580, 90), value=""), 2),
    wrap(node("Tree", "탐색 창", (0, 180, 370, 980), nav), 3),
    wrap(node("List", "항목 보기", (380, 180, 1580, 980), [node("Header", "", (380, 185, 1580, 218), header), *rows,
                                                         node("ScrollBar", "세로", (1580, 180, 1600, 980))]), 4),
    node("StatusBar", "", (0, 980, 1600, 1000), [node("Text", "140개 항목", (10, 980, 200, 1000))]),
])
json.dump(tree, open("fixtures/explorer_synthetic.json", "w", encoding="utf-8"), ensure_ascii=False)
