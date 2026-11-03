"""Print every face in this terminal and compare the cursor column it ends at with the stored width.

Run in the terminal (or tmux) to check: python3 tools/probe_widths.py > mismatches.tsv
Output lines: index, stored width, terminal width, face. Exit 1 if any face differs.
"""

import os
import sys
import termios
import tty

sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), ".."))

from kao.db import load  # noqa: E402


def main():
    db = load()
    fd = os.open("/dev/tty", os.O_RDWR)
    old = termios.tcgetattr(fd)
    bad = 0
    tty.setraw(fd)
    try:
        for i in range(db.count):
            # DSR 6n: the terminal answers ESC [ row ; col R
            os.write(fd, b"\r\x1b[2K" + db.face(i).encode() + b"\x1b[6n")
            reply = b""
            while not reply.endswith(b"R"):
                reply += os.read(fd, 32)
            col = int(reply[reply.rindex(b";") + 1 : -1]) - 1
            if col != db.widths[i]:
                bad += 1
                sys.stdout.write("%d\t%d\t%d\t%s\n" % (i, db.widths[i], col, db.face(i)))
    finally:
        os.write(fd, b"\r\x1b[2K")
        termios.tcsetattr(fd, termios.TCSADRAIN, old)
        os.close(fd)
    sys.stderr.write("%d of %d faces differ\n" % (bad, db.count))
    return 1 if bad else 0


if __name__ == "__main__":
    sys.exit(main())
