import sys


def _db():
    from kao.db import load

    return load()


def _take_opts(argv):
    # pull "-n N"/"-nN" and "--max-width N"/"--max-width=N" out of argv
    # returns (n, max_width, rest), unset values None, or an error string
    rest = []
    opts = {"-n": None, "--max-width": None}
    it = iter(argv)
    for arg in it:
        if arg in opts:
            name, val = arg, next(it, None)
        elif arg.startswith("-n") and arg[2:].isdigit():
            name, val = "-n", arg[2:]
        elif arg.startswith("--max-width="):
            name, val = "--max-width", arg[12:]
        else:
            rest.append(arg)
            continue
        if val is None:
            return "kao: %s needs a number" % name
        if not val.isdigit() or int(val) < 1:
            return "kao: %s needs a positive integer, got %s" % (name, val)
        opts[name] = int(val)
    return opts["-n"], opts["--max-width"], rest


def _matches(argv, db, n=None, max_width=None):
    # ranked matches, narrowed to faces at most max_width cells wide, then cut to n
    from kao.search import search

    query = " ".join(argv)
    if max_width is None:
        return search(query, db, limit=n)
    widths = db.widths
    found = [i for i in search(query, db) if widths[i] <= max_width]
    return found if n is None else found[:n]


def _write_lines(lines):
    try:
        sys.stdout.flush()
        sys.stdout.buffer.write("".join(line + "\n" for line in lines).encode("utf-8"))
        sys.stdout.buffer.flush()
    except BrokenPipeError:
        sys.stdout = None


def cmd_top(argv, n, max_width=None):
    db = _db()
    matches = _matches(argv, db, n, max_width)
    if not matches:
        return 1
    _write_lines([db.face(i) for i in matches])
    return 0


def cmd_tags(argv, n=None):
    from kao.search import search_tags

    db = _db()
    found = search_tags(" ".join(argv), db)
    if n is not None:
        found = found[:n]
    if not found:
        return 1
    words = db.words()
    _write_lines(["%s\t%d" % (words[w], db.tag_count(w)) for w in found])
    return 0


def cmd_list(argv):
    db = _db()
    # whole blobs at once: one decode and split instead of per-entry slices
    faces = db.faces.split(b"\n")
    lines = db.tag_lines.split(b"\n")
    try:
        sys.stdout.flush()
        sys.stdout.buffer.write(b"".join([lines[i] + b"\t" + faces[i] + b"\n" for i in range(db.count)]))
        sys.stdout.buffer.flush()
    except BrokenPipeError:
        # e.g. `kao list | head`
        sys.stdout = None
    return 0


def cmd_random(argv, n=1, max_width=None):
    db = _db()
    matches = _matches(argv, db, max_width=max_width)
    if not matches:
        return 1
    n = min(n, len(matches))
    with open("/dev/urandom", "rb") as f:
        rnd = f.read(4 * n)
    if n == 1:
        picks = [matches[int.from_bytes(rnd, "big") % len(matches)]]
    else:
        # partial Fisher-Yates: n distinct picks without the random module
        pool = list(matches)
        for k in range(n):
            j = k + int.from_bytes(rnd[4 * k : 4 * k + 4], "big") % (len(pool) - k)
            pool[k], pool[j] = pool[j], pool[k]
        picks = pool[:n]
    _write_lines([db.face(i) for i in picks])
    return 0


def cmd_json(argv, n=50, max_width=None):
    import json

    db = _db()
    matches = _matches(argv, db, n, max_width)
    out = [{"text": db.face(i), "tags": db.tags(i).split(), "category": db.category(i)} for i in matches]
    print(json.dumps(out))
    return 0


def cmd_help():
    print("usage: kao [command|query] [-n N] [--max-width N]")
    print("commands:")
    print("  [query]                  open the TUI")
    print("  -n N [query]             print the top N matches, one per line")
    print("  --max-width N [query]    print matches at most N cells wide (with -n,")
    print("                           --random, --json too)")
    print("  list                     list all kaomoji (tags<TAB>category<TAB>face)")
    print("  --random [-n N] [query]  print N (default 1) distinct random matches")
    print("  --json [-n N] [query]    print JSON array of matches (default limit 50)")
    print("  --tags [-n N] [query]    print word<TAB>count, most used first")
    print("  --help                   show this help")
    print("  --version                show version")
    print("query: words match tags, category or face; tag:x, cat:x; all must match")
    return 0


def cmd_version():
    print("kao 0.1.0")
    return 0


def main(argv=None):
    if argv is None:
        argv = sys.argv[1:]

    if not argv:
        from kao.tui import run

        return run("")

    taken = _take_opts(argv)
    if isinstance(taken, str):
        print(taken, file=sys.stderr)
        return 2
    n, max_width, argv = taken
    if not argv:
        return cmd_top(argv, n, max_width)

    head = argv[0]
    rest = argv[1:]
    if n is not None and head in ("list", "--serve", "--version", "-h", "--help"):
        print("kao: -n does not apply to %s" % head, file=sys.stderr)
        return 2
    if max_width is not None and head in ("list", "--serve", "--version", "-h", "--help", "--tags"):
        print("kao: --max-width does not apply to %s" % head, file=sys.stderr)
        return 2

    if head in ("-h", "--help"):
        return cmd_help()
    if head == "--version":
        return cmd_version()
    if head == "list":
        if rest:
            print("kao: unexpected argument for list", file=sys.stderr)
            return 2
        return cmd_list(rest)
    if head == "--random":
        return cmd_random(rest, n or 1, max_width)
    if head == "--json":
        return cmd_json(rest, n or 50, max_width)
    if head == "--tags":
        return cmd_tags(rest, n)
    if head == "--serve":
        from kao.serve import main

        return main(rest)

    if head.startswith("-"):
        print("kao: unknown option %s" % head, file=sys.stderr)
        return 2
    if n is not None or max_width is not None:
        return cmd_top(argv, n, max_width)

    from kao.tui import run

    return run(" ".join(argv))


if __name__ == "__main__":
    raise SystemExit(main())
