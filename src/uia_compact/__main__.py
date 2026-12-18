"""python -m uia_compact dump [--title Notepad] > tree.json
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


def main(argv: list[str] | None = None) -> int:
    p = argparse.ArgumentParser(prog="uia-compact")
    sub = p.add_subparsers(dest="cmd", required=True)
    d = sub.add_parser("dump", help="write the foreground (or --title) window tree as JSON (Windows)")
    d.add_argument("--title")
    d.add_argument("--delay", type=float, default=3.0, help="seconds to switch to the window first")
    s = sub.add_parser("show", help="print the compact view of a JSON tree")
    s.add_argument("file")
    st = sub.add_parser("stats", help="size of naive dump, JSON and compact view")
    st.add_argument("files", nargs="+")
    a = p.parse_args(argv)

    if a.cmd == "dump":
        import time

        from .extract import find_window, tree
        if not a.title:
            time.sleep(a.delay)
        win = find_window(a.title) if a.title else None
        json.dump(tree(win), sys.stdout, ensure_ascii=False)
        return 0

    if a.cmd == "show":
        c = compact(json.load(open(a.file, encoding="utf-8")))
        print(c.text)
        print(f"\n{c.kept}/{c.total} nodes, {len(c.targets)} clickable", file=sys.stderr)
        return 0

    print("| file | nodes | naive dump | JSON | compact | kept |")
    print("|---|---|---|---|---|---|")
    for f in a.files:
        t = json.load(open(f, encoding="utf-8"))
        c = compact(t)
        n, j, k = approx_tokens(naive(t)), approx_tokens(json.dumps(t, ensure_ascii=False)), approx_tokens(c.text)
        print(f"| {f} | {c.total} | {n:,} | {j:,} | {k:,} | {k / n:.1%} |")
    return 0


if __name__ == "__main__":
    sys.exit(main())
