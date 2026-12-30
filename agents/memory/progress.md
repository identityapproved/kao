# Progress

Current focus:

- All tasks T1-T10 complete and reviewed by Claude Code (2026-10-26). Next work comes from `agents/tasks/backlog.md`.
- T13 boxed TUI done (2026-11-03): panes, face chips, modules keys/layout/draw. Row drift in tmux on foot fixed by dropping faces with terminal-dependent width (`ambiguous_width`); `tools/probe_widths.py` reports 0 mismatches in both. T12 tag view done the same day (`t`). Next: T11 help popup (list `t`).
- T14 CLI for agents done (2026-12-09): `kao -n N <query>`, `--random -n N`, `--json -n N`, `--tags`; T15 `--max-width N` the same day. Open: collab skill Kaomojis queries should use `--max-width` (agentsdots repo).
- T11 help popup done (2026-12-30): every active task is ticked; next work comes from `agents/tasks/backlog.md`.
- Local library expansion done (2026-10-27): ~38k Gboard kaomoji in gitignored `data/local/` + `kao/_data_local.py`; committing waits on the source license (backlog).

Blocked:

- None.

Waiting on the user (cannot be checked headless):

- After T11: `?` in NORMAL opens the keys popup, any key (q, j, Enter) closes it without acting and labels come back; `?` in INSERT types `?`; `?` in the tag view; a small terminal (e.g. 40x12) clips the popup; resize while open.

- After T12: `t` in NORMAL opens tag chips by count; typing filters; hjkl/gg/G/Ctrl-D move; Enter shows `tag:<word>` faces in NORMAL; `q`/Esc from tag NORMAL returns with the old query; Ctrl-C quits; no stale labels when the result count shrinks.
- After T13: `bin/kao`, `bin/kao happy`: panes and boxed faces render, the selected face has a heavy green-slot box and follows h/j/k/l, gg/G, Ctrl-D/U/F/B; the focused pane switches with Esc/i; wide faces span cells; resize small and wide; `bin/kao | cat`.
- After T10: TUI modes and keys per architecture.md, `y` puts the face on the clipboard via OSC 52, `bin/kao | cat` still draws on the terminal.
- Neovim after T10: `{ dir = "~/github/kao" }` in lazy.nvim, then `:Kao` from normal and insert mode, insert-mode movement, `<Esc>` to normal, `j`/`k`/`gg`/`G`, `<CR>` inserts, `q` closes. Headless check passed: `:Kao` fills the results float and leaves no serve process.

Measurements (2026-10-26, Python 3.14.8, `tools/bench.sh`, 50 runs):

- `python3 -I -S -c pass` 42-52 ms (noisy), `bin/kao list` ~50 ms, `bin/kao --random` ~49 ms.
- `import os` under `-I -S` costs ~14 ms on this host; keep it out of non-TUI paths.
