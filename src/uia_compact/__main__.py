"""python -m uia_compact list
python -m uia_compact dump [--title Notepad] -o tree.json
python -m uia_compact show tree.json
python -m uia_compact stats tree.json [more.json ...]"""

from __future__ import annotations

import argparse
import json
import sys

from .compact import compact, naive


def approx_tokens(s: str) -> int:
    # About 4 characters a token for English UI text, fewer for Korean. Use your tokenizer for exact numbers.
    return max(1, round(len(s) / 4))


def _load(path: str) -> dict:
    # utf-8-sig also reads files saved with a BOM; fall back to UTF-16 from PowerShell's '>'.
    raw = open(path, "rb").read()
    if raw[:2] in (b"\xff\xfe", b"\xfe\xff"):
        return json.loads(raw.decode("utf-16"))
    return json.loads(raw.decode("utf-8-sig"))


def main(argv: list[str] | None = None) -> int:
    p = argparse.ArgumentParser(prog="uia-compact")
    sub = p.add_subparsers(dest="cmd", required=True)
    lw = sub.add_parser("list", help="list open top-level window titles, to pick a --title (Windows)")
    lw.add_argument("--all", action="store_true", help="include off-screen windows too")
    d = sub.add_parser("dump", help="write the foreground (or --title) window tree as JSON (Windows)")
    d.add_argument("--title")
    d.add_argument("--delay", type=float, default=3.0, help="seconds to switch to the window first")
    d.add_argument("-o", "--out", help="write UTF-8 JSON here. Safer than '>' in PowerShell, which writes UTF-16")
    s = sub.add_parser("show", help="print the compact view of a JSON tree")
    s.add_argument("file")
    st = sub.add_parser("stats", help="size of naive dump, JSON and compact view")
    st.add_argument("files", nargs="+")
    a = p.parse_args(argv)
    # Windows consoles default to cp949/cp1252 and choke on app names with Korean or emoji.
    for stream in (sys.stdout, sys.stderr):
        if hasattr(stream, "reconfigure"):
            stream.reconfigure(encoding="utf-8", errors="replace")

    if a.cmd == "list":
        from .extract import list_windows
        wins = list_windows(include_offscreen=a.all)
        if not wins:
            print("no titled top-level windows found", file=sys.stderr)
            return 1
        print("| title | class | role |")
        print("|---|---|---|")
        for w in wins:
            print(f"| {w['title']} | {w['cls']} | {w['role']} |")
        print(f"\n{len(wins)} windows. Copy a title into: uia-compact dump --title \"...\"",
              file=sys.stderr)
        return 0

    if a.cmd == "dump":
        import time

        from .extract import find_window, tree
        if not a.title:
            time.sleep(a.delay)
        win = find_window(a.title) if a.title else None
        data = tree(win)
        if a.out:
            with open(a.out, "w", encoding="utf-8") as f:
                json.dump(data, f, ensure_ascii=False)
            print(f"wrote {a.out}", file=sys.stderr)
        else:
            json.dump(data, sys.stdout, ensure_ascii=False)
        return 0

    if a.cmd == "show":
        c = compact(_load(a.file))
        print(c.text)
        print(f"\n{c.kept}/{c.total} nodes, {len(c.targets)} clickable", file=sys.stderr)
        return 0

    print("| file | nodes | naive dump | JSON | compact | kept |")
    print("|---|---|---|---|---|---|")
    for f in a.files:
        t = _load(f)
        c = compact(t)
        n, j, k = approx_tokens(naive(t)), approx_tokens(json.dumps(t, ensure_ascii=False)), approx_tokens(c.text)
        print(f"| {f} | {c.total} | {n:,} | {j:,} | {k:,} | {k / n:.1%} |")
    return 0


if __name__ == "__main__":
    sys.exit(main())
