# Box drawing shared by every boxed widget (panes, face chips, tag chips).
# Pure string builders are separate from the curses writers so tests need no curses.

LIGHT = "┌┐└┘─│"
HEAVY = "┏┓┗┛━┃"


def box_rows(width, height, heavy=False, title=""):
    # rows of a width x height box; a title sits in the top border after one line char
    if width < 2 or height < 2:
        return []
    tl, tr, bl, br, hz, vt = HEAVY if heavy else LIGHT
    label = " %s " % title[: width - 5] if title and width >= 6 else ""
    top = tl + hz + label + hz * (width - 3 - len(label)) + tr if label else tl + hz * (width - 2) + tr
    mid = vt + " " * (width - 2) + vt
    return [top] + [mid] * (height - 2) + [bl + hz * (width - 2) + br]


def styles(curses):
    # (border, selected): the selected colour is an ANSI palette slot, so the terminal theme picks it
    selected = curses.A_BOLD
    if curses.has_colors():
        try:
            curses.use_default_colors()
            curses.init_pair(1, curses.COLOR_GREEN, -1)
            selected |= curses.color_pair(1)
        except curses.error:
            pass
    return curses.A_DIM, selected


def put(win, y, x, text, attr=0):
    # writes that fall off the window (small terminals, bottom-right cell) are dropped
    import curses

    try:
        win.addstr(y, x, text, attr)
    except curses.error:
        pass


def box(win, y, x, height, width, attr=0, heavy=False, title=""):
    for k, row in enumerate(box_rows(width, height, heavy, title)):
        put(win, y + k, x, row, attr)


def chips(win, top, left, rects, cursor, attrs):
    # boxes only: labels go out with absolute moves (label_bytes), so ncurses never sees their widths
    border, selected = attrs
    for i, row, x, width in rects:
        on = i == cursor
        box(win, top + 3 * row, left + x, 3, width, selected if on else border, heavy=on)


def placements(top, left, rects, label, cursor):
    # (y, x, width, text, text width, selected) per chip, label(i) -> (text, display width)
    out = []
    for i, row, x, width in rects:
        text, tw = label(i)
        out.append((top + 3 * row + 1, left + x, width, text, tw, i == cursor))
    return out


def clean(text):
    # faces come from imported data: never pass control characters to the terminal raw
    return "".join("?" if ord(c) < 32 or 127 <= ord(c) < 160 else c for c in text)


def label_bytes(places, cup, codes):
    # Terminals (tmux variation-selector-always-wide, combining marks) may disagree with ncurses on a
    # face's width, and ncurses moves relatively along a row, so one face would shift the rest of it.
    # Each label is placed absolutely and its right border is resent, so a mismatch stays in its box.
    from kao.layout import centre

    reset, dim, sel = codes
    out = []
    for y, x, width, text, tw, on in places:
        inner = max(width - 2, 0)
        out.append(cup(y, x + 1) + reset + b" " * inner)
        out.append(cup(y, centre(x + 1, inner, tw)) + (sel if on else b"") + clean(text)[:inner].encode() + reset)
        out.append(cup(y, x + width - 1) + (sel if on else dim) + (HEAVY if on else LIGHT)[5].encode() + reset)
    return b"".join(out)


def raw_codes(curses):
    # terminfo strings for label_bytes (reset, dim, selected) matching styles(); cup is None without cursor addressing
    def get(name):
        return curses.tigetstr(name) or b""

    sel = get("bold")
    if curses.has_colors() and get("setaf"):
        sel += curses.tparm(get("setaf"), curses.COLOR_GREEN)
    cap = get("cup")
    cup = (lambda y, x: curses.tparm(cap, y, x)) if cap else None
    return cup, (get("sgr0"), get("dim"), sel)


def _write(data):
    import os

    while data:
        data = data[os.write(1, data) :]


def write_labels(win, places, cup, codes):
    # call right after win.refresh(); ends with the cursor where ncurses believes it is, which it returns
    y, x = win.getyx()
    if cup is None:
        for py, px, width, text, tw, on in places:
            put(win, py, px + 1, clean(text)[: max(width - 2, 0)])
        return y, x
    _write(label_bytes(places, cup, codes) + cup(y, x))
    return y, x


def clear_labels(places, cup, codes, at):
    # call before win.refresh() when the chips moved: ncurses holds blanks where these labels were,
    # so blank them on the terminal too; `at` is the cursor position write_labels returned
    if cup is None or not places:
        return
    reset = codes[0]
    _write(b"".join(cup(y, x + 1) + reset + b" " * max(width - 2, 0) for y, x, width, _, _, _ in places) + cup(*at))
