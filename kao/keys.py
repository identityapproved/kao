KEY_UP = 259
KEY_DOWN = 258
KEY_LEFT = 260
KEY_RIGHT = 261
KEY_BACKSPACE = 263
KEY_NPAGE = 338
KEY_PPAGE = 339
KEY_ENTER = 343
KEY_RESIZE = 410

# (keys, action) rows for the `?` popup; a None action is a section heading
HELP = (
    ("INSERT", None),
    ("type", "edit the query"),
    ("BS C-w C-u", "delete char / word / all"),
    ("Enter", "select"),
    ("Esc", "NORMAL mode"),
    ("C-c", "cancel"),
    ("NORMAL", None),
    ("hjkl arrows", "move"),
    ("gg G", "top / bottom"),
    ("C-d C-u", "half page down / up"),
    ("C-f C-b PgDn PgUp", "page down / up"),
    ("i a /", "INSERT (/ clears query)"),
    ("x", "clear query"),
    ("]c [c", "next / prev category"),
    ("r", "random entry"),
    ("t", "tag list"),
    ("Enter", "select"),
    ("y Y", "yank and quit / stay"),
    ("q Esc C-c", "cancel"),
    ("?", "this help"),
)


def help_lines():
    width = max(len(k) for k, a in HELP if a)
    return [k if a is None else "  %-*s  %s" % (width, k, a) for k, a in HELP]


def clamp_cursor(position, count):
    if count <= 0 or position < 0:
        return 0
    if position >= count:
        return count - 1
    return position


def adjust_scroll(cursor, scroll, page_size, total=None):
    if page_size <= 0:
        return 0
    if cursor < scroll:
        scroll = cursor
    elif cursor >= scroll + page_size:
        scroll = cursor - page_size + 1
    if total is not None and total > page_size:
        scroll = min(scroll, total - page_size)
    return max(scroll, 0)


def cycle_category(current, categories, step=1):
    choices = [None] + list(categories)
    try:
        idx = choices.index(current)
    except ValueError:
        idx = -1
    return choices[(idx + step) % len(choices)]


def _delete_word(query):
    if not query:
        return query
    i = len(query)
    while i > 0 and query[i - 1].isspace():
        i -= 1
    while i > 0 and not query[i - 1].isspace():
        i -= 1
    return query[:i]


def handle_key(state, key, page):
    outcome = None
    mode = state.get("mode", "insert")
    if mode not in ("insert", "normal"):
        mode = "insert"
    query = state.get("query", "")
    cursor = state.get("cursor", 0)
    category = state.get("category", None)
    pending = state.get("pending", "")
    if state.get("help"):
        # the help popup eats the next key; a resize only redraws it
        if key != KEY_RESIZE:
            state["help"] = False
        return state, None
    count = state["count"]
    categories = state["categories"]
    pos = state.get("pos") or [(i, 0, 1) for i in range(count)]
    page = max(page, 1)
    half = max(page // 2, 1)

    import os

    from kao.layout import grid_move

    # INSERT mode
    if mode == "insert":
        if key == KEY_RESIZE:
            state.update(mode=mode, query=query, cursor=cursor, category=category, pending=pending)
            return state, None
        if key in (27,):
            mode = "normal"
            pending = ""
        elif key == 3:
            outcome = "cancel"
        elif key in (13, KEY_ENTER):
            outcome = "select"
        elif key == 21:  # Ctrl-U
            query = ""
            cursor = 0
            pending = ""
        elif key == 23:  # Ctrl-W
            query = _delete_word(query)
            cursor = 0
            pending = ""
        elif key in (KEY_BACKSPACE, 127, 8):
            if query:
                query = query[:-1]
            cursor = 0
            pending = ""
        elif isinstance(key, int) and 32 <= key <= 126:
            query += chr(key)
            cursor = 0
            pending = ""
        else:
            pending = ""
        state.update(mode=mode, query=query, cursor=cursor, category=category, pending=pending)
        return state, outcome

    # NORMAL mode pending prefix handling
    if pending == "g":
        if key == ord("g"):
            cursor = 0
            pending = ""
            state.update(mode=mode, query=query, cursor=cursor, category=category, pending=pending)
            return state, None
        pending = ""
    elif pending in ("]", "["):
        if key == ord("c"):
            if pending == "]":
                category = cycle_category(category, categories, 1)
            else:
                category = cycle_category(category, categories, -1)
            cursor = 0
            pending = ""
            state.update(mode=mode, query=query, cursor=cursor, category=category, pending=pending)
            return state, None
        pending = ""

    # NORMAL mode keys
    if key == KEY_RESIZE:
        pass
    elif key == ord("g"):
        pending = "g"
    elif key == ord("]"):
        pending = "]"
    elif key == ord("["):
        pending = "["
    elif key in (ord("h"), KEY_LEFT):
        cursor = grid_move(cursor, "h", pos)
    elif key in (ord("j"), KEY_DOWN, 10):  # 10 is Ctrl-J
        cursor = grid_move(cursor, "j", pos)
    elif key in (ord("k"), KEY_UP):
        cursor = grid_move(cursor, "k", pos)
    elif key in (ord("l"), KEY_RIGHT):
        cursor = grid_move(cursor, "l", pos)
    elif key == ord("G"):
        cursor = count - 1 if count > 0 else 0
    elif key == 4:  # Ctrl-D
        cursor = grid_move(cursor, "j", pos, half)
    elif key == 21:  # Ctrl-U
        cursor = grid_move(cursor, "k", pos, half)
    elif key in (6, KEY_NPAGE):  # Ctrl-F
        cursor = grid_move(cursor, "j", pos, page)
    elif key in (2, KEY_PPAGE):  # Ctrl-B
        cursor = grid_move(cursor, "k", pos, page)
    elif key in (ord("i"), ord("a")):
        mode = "insert"
        pending = ""
    elif key == ord("/"):
        query = ""
        cursor = 0
        mode = "insert"
        pending = ""
    elif key == ord("x"):
        query = ""
        cursor = 0
        pending = ""
    elif key == ord("t"):
        outcome = "tags"
    elif key == ord("?"):
        state["help"] = True
    elif key == ord("r"):
        if count > 0:
            cursor = int.from_bytes(os.urandom(4), "big") % count
    elif key in (13, KEY_ENTER):
        outcome = "select"
    elif key == ord("y"):
        outcome = "yank"
    elif key == ord("Y"):
        outcome = "yank-stay"
    elif key in (ord("q"), 27, 3):
        outcome = "cancel"

    state.update(mode=mode, query=query, cursor=cursor, category=category, pending=pending)
    return state, outcome
