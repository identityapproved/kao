# kao

Kaomoji picker: a fast curses TUI with search by tag, category and emotion, plus a Neovim plugin. Python 3 standard library only.

MIT licensed; bundled data credits are in `NOTICE`.

## Install

```sh
ln -s ~/github/kao/bin/kao ~/.local/bin/kao
```

Runtime dependencies: Python 3.11 or newer and a terminal that supports OSC 52 clipboard writes. Nothing else is required.

### Fonts

Faces mix many scripts and symbols, so a single coding font is not enough: missing glyphs show as boxes (tofu). Use your usual monospace font and let fontconfig fall back to fonts that cover the rest:

- Noto fonts (Noto Sans, Noto Sans Symbols, Symbols 2, Math and the script families): Latin, Greek, Cyrillic, Indic, Thai, Lao, Tibetan, Canadian syllabics, math and symbol characters.
- A CJK font, needed for kana and especially halfwidth katakana (`ﾉ`, `ﾟ`, `ｰ`), which appear in about a fifth of the faces: Noto Sans CJK, or Sarasa Gothic / Sarasa Term (CJK built on Iosevka, so its cells line up with Iosevka terminals; much larger).

| Distribution | Packages |
| --- | --- |
| Void | `noto-fonts-ttf noto-fonts-cjk-sans` (optional: `font-sarasa-gothic`) |
| Arch | `noto-fonts noto-fonts-cjk` |
| Debian, Ubuntu | `fonts-noto-core fonts-noto-cjk` |

Check that a fallback covers halfwidth katakana (prints at least one family):

```sh
fc-list ':charset=ff89' family
```

Some terminals use an explicit fallback list instead of, or before, fontconfig's; in foot, for example:

```ini
font=IosevkaTerm Nerd Font Mono:size=10,Noto Sans Mono CJK JP:size=10
```

## Usage

```sh
kao                 # open the TUI
kao cat             # open the TUI with a prefilled query
kao --random        # print one random face
kao --random happy  # print one random happy face
kao -n 5 tag:happy  # print the top 5 matches, one per line, no TUI
kao --random -n 3 cat:sad  # print 3 distinct random sad faces
kao -n 10 --max-width 10 tag:thanks  # top 10 faces at most 10 cells wide
kao list            # print tags<TAB>category<TAB>face
kao --json happy    # print a JSON array of matches (limit 50)
kao --json -n 10 love      # same, limit 10
kao --tags -n 20    # print the 20 most used tags as word<TAB>count
kao --tags ca       # tags containing "ca", prefix matches first
kao --serve         # Neovim protocol on stdin/stdout
kao --help
kao --version
```

Exit codes: 0 ok, 1 no match or cancelled, 2 usage error.

`-n N` and `--max-width N` may go anywhere in the arguments (`-n5`, `--max-width=10` work too); `--max-width` applies to `-n`, `--random` and `--json` and skips long faces with trailing text or sparkle trails. Everything except the TUI prints plain lines, so scripts and coding agents can call kao directly: `kao --tags` to find a tag, then `kao -n 10 tag:<word>` or `kao --random tag:<word>`.

## Keys

The TUI shows a search pane and a results pane with only the faces, each in its own box, in a grid that fills the window; wide faces take several cells instead of being cut. The selected face has a heavy, coloured box (colour from your terminal theme). It starts in INSERT mode, which is for searching only, so h / j / k / l type letters there.

INSERT mode:

- printable chars edit the query
- Backspace deletes a character
- Ctrl-W deletes the previous word
- Ctrl-U clears the query
- Enter selects the highlighted face
- Esc switches to NORMAL mode
- Ctrl-C cancels

NORMAL mode:

- h / j / k / l and the arrow keys move left / down / up / right in the grid
- gg top, G bottom
- Ctrl-D / Ctrl-U half page down / up
- Ctrl-F / Ctrl-B and PgDn / PgUp full page down / up
- i, a, / back to INSERT (`/` also clears the query)
- x clears the query
- ]c / [c next / previous category filter
- r random entry
- t opens the tag list
- ? shows a popup with every key; any key closes it
- Enter selects
- y yanks (OSC 52) and quits
- Y yanks (OSC 52) and stays open
- q, Esc, Ctrl-C cancel

A pending `g`, `]`, or `[` is shown on the status line.

Tag list (`t`): the results pane shows every tag as a box with its face count, most used first, and the status line reads `-- TAGS INSERT --`. Typing filters the tags (prefix matches first); the INSERT and NORMAL keys above move and edit the same way. Enter replaces the query with `tag:<word>` and returns to the faces in NORMAL mode; q or Esc in NORMAL returns without changing the query; Ctrl-C quits.

Inside tmux (`$TMUX` set) kao sends the sequence only through tmux passthrough, which needs `set -g allow-passthrough on`.

## Neovim

lazy.nvim:

```lua
{ dir = "~/github/kao" }
```

Then run `:Kao`. The default command resolves to this repository's `bin/kao`; override with `require("kao").setup({ cmd = { "kao" } })`.

The prompt starts in insert mode:

- typing filters; `<C-n>` / `<C-j>` / `<Down>` and `<C-p>` / `<C-k>` / `<Up>` move the selection
- `<CR>` inserts the face at the cursor you started from
- `<Esc>` switches the prompt to normal mode: `j` / `k` move, `gg` / `G` jump, `<CR>` inserts, `i` / `a` back to insert, `q` / `<Esc>` close
- `<C-c>` closes from either mode

## Data

`data/kaomoji.json` is the source of truth. Rebuild the runtime data after editing it:

```sh
python3 tools/build_data.py
```

Larger datasets whose license is not settled stay local: they live in the gitignored `data/local/` and build into the gitignored `kao/_data_local.py`, which kao prefers when it exists. For the Gboard kaomoji list (`label<TAB>face`):

```sh
python3 tools/import_gboard.py ~/downloads/kaomojis-gboard.txt
python3 tools/build_data.py
```

The build keeps kaomoji only: it drops faces containing emoji, Japanese phrases (3+ kana/kanji in a row) or Latin words (4+ letters), plus faces whose width terminals disagree on (they would shift the grid), and prints how many it dropped. To check another terminal, run `python3 tools/probe_widths.py > mismatches.tsv` inside it; it lists faces whose real width differs.

Run the tests:

```sh
python3 -m unittest -v
```

Startup benchmark:

```sh
tools/bench.sh
```

Neovim headless check:

```sh
nvim --headless -u NONE --cmd 'set rtp+=.' -c 'runtime plugin/kao.lua' -c 'luafile tools/nvim_check.lua'
```

## Attribution

Seed data is hand-picked. Imported faces and tags come from kaomojidict (MIT, Copyright (c) 2026 netrom, github.com/netromdk/kaomojidict); see `NOTICE`.
