# Done

- 2026-10-26 repo router bootstrap, architecture, task queue.
- 2026-10-26 T1: seed data (30 entries), tools/build_data.py, kao/__init__.py, tests/test_build_data.py; build and unittest pass.
- 2026-10-26 T1b: imported kaomojidict (111 entries, 30 misc = 27.0%); NOTICE added; tests pass.
- 2026-10-26 T2: search module and tests (17 tests pass).
- 2026-10-26 T3: bin/kao launcher, kao/__main__.py, tests/test_cli.py; checks pass.
- 2026-10-26 T4: kao/tui.py, wired CLI, tests/test_tui.py; unittest pass. Interactive TUI not verified headless.
- 2026-10-26 T5: kao/actions.py, tests/test_actions.py; missing-binary handling verified.
- 2026-10-26 T6: tools/bench.sh; results recorded; within budget.
- 2026-10-26 T7: kao/serve.py, lua/kao/init.lua, plugin/kao.lua, tests/test_serve.py; nvim require check passes.
- 2026-10-26 T9: OSC 52 actions, TUI Ctrl-Y/Ctrl-T removed, tests pass.
- 2026-10-26 T10: modal TUI handle_key, OSC 52 y/Y, Neovim picker keys; checks pass.
- 2026-10-26 T8: README written and commands verified.
- 2026-11-03 T13: boxed panes and face chips; tui split into keys/layout/draw; tests pass.
- 2026-11-03 T12: tag view on the chip grid (`t`), search_tags, stale label clearing; tests pass.
- 2026-12-09 T14: CLI `-n N`, `--random -n`, `--json -n`, `--tags` for agents; tests pass.
- 2026-12-09 T15: CLI `--max-width N` for `-n`, `--random`, `--json`; tests pass.
- 2026-12-30 T11: help popup on `?` (NORMAL, both views), `state["help"]` eats the next key; tests pass.
