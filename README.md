# uia-compact

<p align="center">
  <img src="header.png" alt="uia-compact: turns a Windows window into a short numbered list an AI agent can click. Calculator goes from 2,764 tokens to 338." width="820">
</p>

<p align="center">You hand it a Windows window. It hands back a short numbered list of what is on screen, and the click point for each number.</p>

## What it is

| You bring | You get back |
|---|---|
| A window (or the one in front) | A few dozen lines of text the model can read |
| | `[n]` on every control the model can use |
| | `point(n)`: the screen point to click for `[n]` |

The compaction itself is plain Python and runs anywhere. Reading a live window needs Windows and [`uiautomation`](https://github.com/yinkaisheng/Python-UIAutomation-for-Windows).

## Why it matters

Computer-use agents either send a screenshot (and guess pixels) or dump the accessibility tree (and pay for thousands of tokens of empty panes). Most of that tree is wrappers, icons and labels that repeat their parent.

![Same window, two ways to show it](before-after.png)

A real Windows Calculator capture ([`fixtures/calculator_real.json`](fixtures/calculator_real.json), 89 nodes):

| | Tokens (≈ chars / 4) |
|---|---|
| naive dump, every node and property | 2,764 |
| uia-compact | 338 |

That is **12%** of the naive dump, and the compact view still lists every button an agent can click. A real File Explorer window (260 nodes) comes out at 19% the same way. Reproduce with `uia-compact stats fixtures/calculator_real.json`.

## What it drops, and what it keeps

| | |
|---|---|
| Unnamed Pane / Group / Custom | removed, children move up |
| Icons, separators, scrollbars | removed |
| A Text or Edit child that repeats its parent's name | removed |
| Offscreen, zero-size, outside the window | removed |
| Row cells (name, date, type, size) | folded into one line per row |
| Lists past 12 items | first 12, then `… 13 more items` |
| Disabled controls | shown with `(off)`, no number |
| Edit and combo values | shown as `= "..."` |

## The limits

| | |
|---|---|
| Apps that draw their own UI (games, some Electron and Qt apps) | UIA sees one big pane. Use a screenshot there |
| Cut lists | the model cannot click item 20 if only 12 are shown. Scroll, or raise `max_items` |
| Token count | estimated from characters. Korean text runs heavier per character |
| Live capture | written against `uiautomation` 2.x. Not yet run on a real machine for this release |

## Install and run

```bash
pip install "uia-compact[windows] @ git+https://github.com/MinjaeKIM753/uia-compact"
```

```python
from uia_compact import compact
from uia_compact.extract import tree, find_window

view = compact(tree(find_window("File Explorer")))
print(view.text)            # send this to the model
x, y = view.point(13)       # the model said "click 13"
```

From the shell:

```bash
uia-compact list                                  # Windows: open window titles, to pick one
uia-compact dump --title "Excel" -o excel.json    # Windows
uia-compact show excel.json
uia-compact stats excel.json explorer.json        # size table like the one above
```

`--title` matches on the window's title, and a window is titled by its content,
not its app: File Explorer shows the open folder's name (e.g. `Downloads`), not
"File Explorer". Run `uia-compact list` first to see the titles you can pass.

## Next

- [ ] real captures from 5 common apps and a stats table from them
- [ ] click accuracy: same task, screenshot vs compact list, on a few models
- [ ] keep the previous view and send only what changed

MIT.
