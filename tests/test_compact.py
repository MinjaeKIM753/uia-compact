import json
from pathlib import Path

from uia_compact import Options, compact, naive

FIX = json.loads((Path(__file__).parents[1] / "fixtures" / "explorer_synthetic.json").read_text(encoding="utf-8"))
CALC = json.loads((Path(__file__).parents[1] / "fixtures" / "calculator_real.json").read_text(encoding="utf-8"))


def n(role, name="", rect=(0, 0, 100, 100), children=(), **kw):
    return {"role": role, "name": name, "rect": list(rect), "children": list(children), **kw}


def test_unnamed_wrappers_are_flattened():
    t = n("Window", "앱", children=[n("Pane", children=[n("Pane", children=[n("Button", "확인", (10, 10, 50, 30))])])])
    c = compact(t)
    assert c.text == 'win "앱"\n  [1] btn "확인"'
    assert c.point(1) == (30, 20)


def test_offscreen_zero_size_and_outside_are_dropped():
    t = n("Window", "앱", (0, 0, 100, 100), [
        n("Button", "a", (0, 0, 10, 10), offscreen=True),
        n("Button", "b", (5, 5, 5, 5)),
        n("Button", "c", (200, 200, 220, 220)),
        n("Button", "d", (10, 10, 20, 20)),
    ])
    assert compact(t).text.count("btn") == 1


def test_decor_and_duplicate_labels_go():
    t = n("Window", "앱", children=[n("Button", "저장", (0, 0, 40, 20), [n("Image"), n("Text", "저장", (0, 0, 40, 20))])])
    assert compact(t).text.splitlines()[1] == '  [1] btn "저장"'


def test_disabled_controls_get_no_number():
    t = n("Window", "앱", children=[n("Button", "다음", (0, 0, 40, 20), enabled=False)])
    c = compact(t)
    assert "(off)" in c.text and c.targets == {}


def test_long_lists_are_cut():
    items = [n("ListItem", f"f{i}", (0, i, 100, i + 2)) for i in range(50)]
    t = n("Window", "앱", children=[n("List", "파일", children=items)])
    c = compact(t, Options(max_items=5))
    assert "… 45 more items" in c.text and len(c.targets) == 5


def test_edit_value_is_shown():
    t = n("Window", "앱", children=[n("Edit", "주소", (0, 0, 90, 20), value="C:\\Users")])
    assert 'edit "주소" = "C:\\Users"' in compact(t).text


def test_fixture_shrinks_a_lot():
    c = compact(FIX)
    assert len(c.text) < len(naive(FIX)) * 0.05
    assert '"Close"' in c.text and '"Search"' in c.text and "… " in c.text


def test_real_calculator_capture_shrinks_and_keeps_buttons():
    # A real Windows Calculator capture (no personal data). Compaction should keep
    # the real actionable controls and cut the tree to a fraction of the naive dump.
    c = compact(CALC)
    assert len(c.text) < len(naive(CALC)) * 0.2          # ~12% of naive
    for label in ('"더하기"', '"일치"', '"공"', '"백스페이스"'):
        assert label in c.text
    assert len(c.targets) >= 20                           # the keypad is clickable


def test_load_reads_utf16_and_bom(tmp_path):
    from uia_compact.__main__ import _load
    tree = {"role": "Window", "name": "메모장", "rect": [0, 0, 100, 100]}
    for enc in ("utf-16", "utf-8-sig", "utf-8"):
        p = tmp_path / f"t-{enc}.json"
        p.write_text(json.dumps(tree, ensure_ascii=False), encoding=enc)
        assert _load(str(p))["name"] == "메모장"


def test_list_subcommand_parses_and_needs_windows():
    # `list` is a real subcommand (not an argparse error), and off Windows it
    # fails the same friendly way `dump` does rather than being unknown.
    import pytest
    from uia_compact.__main__ import main
    with pytest.raises((RuntimeError, SystemExit)) as e:
        main(["list"])
    # a RuntimeError means it reached the Windows-only extractor (expected off-Win);
    # SystemExit(2) would mean argparse rejected the subcommand — that must not happen.
    if isinstance(e.value, SystemExit):
        assert e.value.code != 2


def test_list_all_flag_parses():
    import pytest
    from uia_compact.__main__ import main
    with pytest.raises((RuntimeError, SystemExit)):
        main(["list", "--all"])
