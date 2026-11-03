import sys


def run(initial_query="", db=None):
    import os

    if db is None:
        from kao.db import load

        db = load()
    categories = db.categories

    import curses

    from kao import actions, draw
    from kao.keys import adjust_scroll, clamp_cursor, handle_key
    from kao.layout import Grid, cell_spans, chip_rects
    from kao.search import search

    result = {"text": "", "yanked": False}
    cancelled = {"value": False}
    orig_stdout = os.dup(1)
    tty = None
    if not sys.stdout.isatty():
        try:
            tty = open("/dev/tty", "r+")
            os.dup2(tty.fileno(), 1)
        except OSError:
            tty = None

    def _main(stdscr):
        curses.set_escdelay(25)
        curses.nonl()
        border, selected = attrs = draw.styles(curses)
        cup, codes = draw.raw_codes(curses)
        stdscr.keypad(True)
        # insert/delete-char would shift label text that ncurses does not know about
        stdscr.idcok(False)

        query = initial_query or ""
        category = None
        cursor = 0
        scroll = 0
        mode = "insert"
        pending = ""
        message = ""
        cache_key = None
        results = []
        layout_key = None
        grid = None
        cells = [(0, 1)]
        yanked_stay_message = ""

        while True:
            if cache_key != (query, category):
                cache_key = (query, category)
                results = search(query, db, category=category)
            cursor = clamp_cursor(cursor, len(results))
            h, w = stdscr.getmaxyx()
            # search pane rows 0-2, results pane rows 3..h-2 (3 rows per chip row), status row h-1
            visible = max((h - 6) // 3, 1)
            inner = max(w - 2, 1)
            if layout_key != (cache_key, w):
                layout_key = (cache_key, w)
                # a range (empty query) indexes the width bytes directly
                widths = db.widths if isinstance(results, range) else [db.widths[i] for i in results]
                grid = Grid(widths, inner, gap=0, pad=4)
                cells = cell_spans(inner, grid.ncells, gap=0)
            grid.extend(index=cursor)
            pos = grid.pos
            # rows past the cursor so page keys and the scrolled view have their targets packed
            grid.extend(row=(pos[cursor][0] if pos else 0) + 2 * visible + 1)
            nrows = grid.row + 1 if grid.done() else None
            scroll = adjust_scroll(pos[cursor][0] if pos else 0, scroll, visible, nrows)

            stdscr.erase()
            # the focused pane (search in INSERT, results in NORMAL) gets the selected colour
            draw.box(stdscr, 0, 0, 3, w, selected if mode == "insert" else border, title="search")
            draw.put(stdscr, 1, 2, ("> " + query)[: max(0, w - 4)])
            title = "%d kaomoji  cat:%s" % (len(results), category or "all")
            draw.box(stdscr, 3, 0, max(h - 4, 3), w, selected if mode == "normal" else border, title=title)

            def label(i):
                k = results[i]
                return db.face(k), db.widths[k]

            rects = [r for r in chip_rects(grid, cells, scroll, visible) if 4 + 3 * r[1] + 2 < h - 2]
            draw.chips(stdscr, 4, 1, rects, cursor, attrs)

            mode_label = "-- INSERT --" if mode == "insert" else "-- NORMAL --"
            if pending:
                mode_label = mode_label + " " + pending
            status = yanked_stay_message or message or mode_label
            yanked_stay_message = ""
            message = ""
            draw.put(stdscr, h - 1, 0, status[: max(0, w - 1)])
            stdscr.move(min(1, h - 1), min(len(query) + 4, w - 1))
            stdscr.refresh()
            draw.write_labels(stdscr, draw.placements(4, 1, rects, label, cursor), cup, codes)

            key = stdscr.getch()
            current = db.face(results[cursor]) if results else None

            state = {
                "mode": mode,
                "query": query,
                "cursor": cursor,
                "category": category,
                "pending": pending,
                "count": len(results),
                "categories": categories,
                "pos": grid.pos,
            }
            state, outcome = handle_key(state, key, visible)
            mode = state["mode"]
            query = state["query"]
            cursor = state["cursor"]
            category = state["category"]
            pending = state["pending"]

            if outcome == "select":
                if current:
                    result["text"] = current
                return
            if outcome == "yank":
                if current:
                    err = actions.yank(current)
                    if err:
                        message = err
                    else:
                        result["yanked"] = True
                        result["text"] = ""
                        return
                continue
            if outcome == "yank-stay":
                if current:
                    err = actions.yank(current)
                    yanked_stay_message = err or ("yanked " + current)
                continue
            if outcome == "cancel":
                cancelled["value"] = True
                return

    try:
        curses.wrapper(_main)
    except KeyboardInterrupt:
        cancelled["value"] = True
    finally:
        if tty is not None:
            try:
                os.dup2(orig_stdout, 1)
                tty.close()
            except OSError:
                pass

    if cancelled["value"]:
        return 1
    if result.get("yanked"):
        return 0
    text = result["text"]
    if not text:
        return 1
    try:
        os.write(orig_stdout, (text + "\n").encode())
    except OSError:
        print(text)
    finally:
        try:
            os.close(orig_stdout)
        except OSError:
            pass
    return 0


def main(argv=None):
    if argv is None:
        argv = sys.argv[1:]
    return run(" ".join(argv))
