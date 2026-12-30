import sys


def run(initial_query="", db=None):
    import os

    if db is None:
        from kao.db import load

        db = load()
    categories = db.categories

    import curses

    from kao import actions, draw
    from kao.keys import adjust_scroll, clamp_cursor, handle_key, help_lines
    from kao.layout import Grid, cell_spans, chip_rects, popup_rect
    from kao.search import search, search_tags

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

        # one state per view; both reuse the same layout, chips and keys
        views = {"faces": {"query": initial_query or ""}, "tags": {"query": ""}}
        for v in views.values():
            v.update(mode="insert", cursor=0, scroll=0, cache_key=None, results=[], layout_key=None, grid=None, cells=[(0, 1)])
        name = "faces"
        category = None
        pending = ""
        help_open = False
        message = ""
        yanked_stay_message = ""

        # labels on the terminal from the last frame (outside ncurses), the screen size and cursor then
        shown, shown_size, shown_at = [], None, (0, 0)

        def tag_label(t):
            return "%s %d" % (db.words()[t], db.tag_count(t))

        while True:
            view = views[name]
            faces = name == "faces"
            query, mode = view["query"], view["mode"]
            cache_key = (query, category) if faces else query
            if view["cache_key"] != cache_key:
                view["cache_key"] = cache_key
                view["results"] = search(query, db, category=category) if faces else search_tags(query, db)
            results = view["results"]
            cursor = clamp_cursor(view["cursor"], len(results))
            h, w = stdscr.getmaxyx()
            # search pane rows 0-2, results pane rows 3..h-2 (3 rows per chip row), status row h-1
            visible = max((h - 6) // 3, 1)
            inner = max(w - 2, 1)
            if view["layout_key"] != (cache_key, w):
                view["layout_key"] = (cache_key, w)
                if not faces:
                    widths = [len(tag_label(t)) for t in results]
                elif isinstance(results, range):
                    # a range (empty query) indexes the width bytes directly
                    widths = db.widths
                else:
                    widths = [db.widths[i] for i in results]
                view["grid"] = Grid(widths, inner, gap=0, pad=4)
                view["cells"] = cell_spans(inner, view["grid"].ncells, gap=0)
            grid, cells = view["grid"], view["cells"]
            grid.extend(index=cursor)
            pos = grid.pos
            # rows past the cursor so page keys and the scrolled view have their targets packed
            grid.extend(row=(pos[cursor][0] if pos else 0) + 2 * visible + 1)
            nrows = grid.row + 1 if grid.done() else None
            scroll = view["scroll"] = adjust_scroll(pos[cursor][0] if pos else 0, view["scroll"], visible, nrows)

            stdscr.erase()
            # the focused pane (search in INSERT, results in NORMAL) gets the selected colour
            draw.box(stdscr, 0, 0, 3, w, selected if mode == "insert" else border, title="search" if faces else "tags")
            draw.put(stdscr, 1, 2, ("> " + query)[: max(0, w - 4)])
            if faces:
                title = "%d kaomoji  cat:%s" % (len(results), category or "all")
            else:
                title = "%d tags" % len(results)
            draw.box(stdscr, 3, 0, max(h - 4, 3), w, selected if mode == "normal" else border, title=title)

            def label(i):
                if not faces:
                    text = tag_label(results[i])
                    return text, len(text)
                k = results[i]
                return db.face(k), db.widths[k]

            rects = [r for r in chip_rects(grid, cells, scroll, visible) if 4 + 3 * r[1] + 2 < h - 2]
            draw.chips(stdscr, 4, 1, rects, cursor, attrs)

            mode_label = "-- %s%s --" % ("" if faces else "TAGS ", mode.upper())
            if pending:
                mode_label = mode_label + " " + pending
            status = yanked_stay_message or message or mode_label
            places = draw.placements(4, 1, rects, label, cursor)
            if help_open:
                # raw labels would paint over the popup, so none go out while it is open
                places = []
                lines = help_lines()
                py, px, ph, pw = popup_rect(h, w, lines)
                draw.box(stdscr, py, px, ph, pw, selected, title="keys")
                for k, text in enumerate(lines[: ph - 2]):
                    draw.put(stdscr, py + 1 + k, px + 2, text[: max(pw - 4, 0)])
                status = "-- HELP -- any key closes"
            yanked_stay_message = ""
            message = ""
            draw.put(stdscr, h - 1, 0, status[: max(0, w - 1)])
            stdscr.move(min(1, h - 1), min(len(query) + 4, w - 1))
            # a resize repaints the whole screen; otherwise blank labels whose chips moved or went away
            if shown_size == (h, w) and [p[:3] for p in shown] != [p[:3] for p in places]:
                draw.clear_labels(shown, cup, codes, shown_at)
            stdscr.refresh()
            shown_at = draw.write_labels(stdscr, places, cup, codes)
            shown, shown_size = places, (h, w)

            key = stdscr.getch()

            state = {
                "mode": mode,
                "query": query,
                "cursor": cursor,
                "category": category if faces else None,
                "pending": pending,
                "count": len(results),
                "categories": categories if faces else (),
                "pos": grid.pos,
                "help": help_open,
            }
            state, outcome = handle_key(state, key, visible)
            view.update(mode=state["mode"], query=state["query"], cursor=state["cursor"])
            pending = state["pending"]
            help_open = state.get("help", False)

            if not faces:
                if outcome == "select" and results:
                    # replace the face query with the picked tag
                    views["faces"].update(query="tag:" + db.words()[results[cursor]], cursor=0, scroll=0, mode="normal")
                    name = "faces"
                elif outcome == "cancel":
                    if key == 3:
                        cancelled["value"] = True
                        return
                    name = "faces"
                continue

            category = state["category"]
            current = db.face(results[cursor]) if results else None
            if outcome == "tags":
                views["tags"].update(query="", cursor=0, scroll=0, mode="insert")
                pending = ""
                name = "tags"
                continue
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
