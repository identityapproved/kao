import unittest

from kao.draw import box_rows, clean, clear_labels, label_bytes, placements
from kao.keys import KEY_RESIZE, handle_key, help_lines
from kao.layout import Grid, cell_spans, centre, chip_rects, grid_layout, grid_move, popup_rect


def state(**kw):
    base = {
        "mode": "insert",
        "query": "",
        "cursor": 0,
        "category": None,
        "pending": "",
        "count": 10,
        "categories": ("a", "b"),
    }
    base.update(kw)
    return base


class TestTUIHelpers(unittest.TestCase):
    def test_typing_insert(self):
        s = state()
        s, out = handle_key(s, ord("a"), 5)
        self.assertEqual(s["query"], "a")
        self.assertEqual(out, None)

    def test_esc_enters_normal(self):
        s = state()
        s, out = handle_key(s, 27, 5)
        self.assertEqual(s["mode"], "normal")

    def test_j_k_clamp(self):
        s = state(mode="normal", cursor=0)
        s, _ = handle_key(s, ord("j"), 5)
        self.assertEqual(s["cursor"], 1)
        s, _ = handle_key(s, ord("k"), 5)
        self.assertEqual(s["cursor"], 0)
        s, _ = handle_key(s, ord("k"), 5)
        self.assertEqual(s["cursor"], 0)

    def test_gg_and_G(self):
        s = state(mode="normal", cursor=5)
        s, _ = handle_key(s, ord("g"), 5)
        self.assertEqual(s["pending"], "g")
        s, _ = handle_key(s, ord("g"), 5)
        self.assertEqual(s["cursor"], 0)
        self.assertEqual(s["pending"], "")
        s, _ = handle_key(s, ord("G"), 5)
        self.assertEqual(s["cursor"], 9)

    def test_g_then_x_clears_pending(self):
        s = state(mode="normal", cursor=5)
        s, _ = handle_key(s, ord("g"), 5)
        self.assertEqual(s["pending"], "g")
        s, _ = handle_key(s, ord("x"), 5)
        self.assertEqual(s["pending"], "")
        self.assertEqual(s["query"], "")

    def test_ctrl_d_half_page(self):
        s = state(mode="normal", cursor=0)
        s, _ = handle_key(s, 4, 10)
        self.assertEqual(s["cursor"], 5)

    def test_bracket_c_cycle(self):
        s = state(mode="normal", category=None)
        s, _ = handle_key(s, ord("]"), 5)
        self.assertEqual(s["pending"], "]")
        s, _ = handle_key(s, ord("c"), 5)
        self.assertEqual(s["category"], "a")
        s, _ = handle_key(s, ord("["), 5)
        self.assertEqual(s["pending"], "[")
        s, _ = handle_key(s, ord("c"), 5)
        self.assertEqual(s["category"], None)

    def test_slash_clears_and_insert(self):
        s = state(mode="normal", query="abc")
        s, _ = handle_key(s, ord("/"), 5)
        self.assertEqual(s["query"], "")
        self.assertEqual(s["mode"], "insert")

    def test_y_returns_yank(self):
        s = state(mode="normal")
        s, out = handle_key(s, ord("y"), 5)
        self.assertEqual(out, "yank")

    def test_t_opens_tags_in_normal_only(self):
        s, out = handle_key(state(mode="normal"), ord("t"), 5)
        self.assertEqual(out, "tags")
        s, out = handle_key(state(), ord("t"), 5)
        self.assertEqual((s["query"], out), ("t", None))

    def test_help_opens_in_normal_and_next_key_closes(self):
        s, out = handle_key(state(mode="normal", cursor=3), ord("?"), 5)
        self.assertEqual((s["help"], out), (True, None))
        s, out = handle_key(s, KEY_RESIZE, 5)
        self.assertTrue(s["help"])
        # q would cancel and j would move; with help open they only close it
        s, out = handle_key(s, ord("q"), 5)
        self.assertEqual((s["help"], out, s["cursor"]), (False, None, 3))
        s, out = handle_key(state(mode="normal", cursor=3, help=True), ord("j"), 5)
        self.assertEqual((s["help"], out, s["cursor"], s["mode"]), (False, None, 3, "normal"))

    def test_help_question_mark_in_insert_is_query(self):
        s, out = handle_key(state(query="a"), ord("?"), 5)
        self.assertEqual((s["query"], out, s.get("help", False)), ("a?", None, False))

    def test_help_lines_list_every_normal_key(self):
        text = "\n".join(help_lines())
        for k in ("INSERT", "NORMAL", "C-w", "gg", "C-d", "]c", "t", "y Y", "?", "q Esc C-c"):
            self.assertIn(k, text)

    def test_popup_rect_centres_and_clips(self):
        lines = ["x" * 10] * 4
        self.assertEqual(popup_rect(24, 80, lines), (8, 33, 6, 14))
        y, x, ph, pw = popup_rect(5, 8, lines)
        self.assertEqual((ph, pw), (4, 8))
        self.assertTrue(y >= 0 and x >= 0 and y + ph <= 5)

    def test_q_returns_cancel(self):
        s = state(mode="normal")
        s, out = handle_key(s, ord("q"), 5)
        self.assertEqual(out, "cancel")

    def test_ctrl_w_deletes_word(self):
        s = state(mode="insert", query="hello world")
        s, _ = handle_key(s, 23, 5)
        self.assertEqual(s["query"], "hello ")

    def test_insert_hjkl_type_and_enter_selects(self):
        s = state()
        for ch in "hjkl":
            s, out = handle_key(s, ord(ch), 5)
        self.assertEqual((s["query"], s["cursor"], out), ("hjkl", 0, None))
        s, out = handle_key(s, 13, 5)
        self.assertEqual(out, "select")

    def test_insert_ignores_movement_keys(self):
        s = state(cursor=3)
        for key in (10, 14, 16, 11):
            s, out = handle_key(s, key, 5)
        self.assertEqual((s["cursor"], s["query"], out), (3, "", None))

    def test_grid_hjkl(self):
        # 10 one-cell items, 4 per row: rows 0-3, 4-7, 8-9
        pos = [(i // 4, i % 4, 1) for i in range(10)]
        s = state(mode="normal", cursor=5, pos=pos)
        s, _ = handle_key(s, ord("l"), 5)
        self.assertEqual(s["cursor"], 6)
        s, _ = handle_key(s, ord("k"), 5)
        self.assertEqual(s["cursor"], 2)
        s, _ = handle_key(s, ord("h"), 5)
        self.assertEqual(s["cursor"], 1)
        s, _ = handle_key(s, ord("j"), 5)
        self.assertEqual(s["cursor"], 5)
        s, out = handle_key(s, ord("l"), 5)
        self.assertEqual(out, None)

    def test_grid_edges(self):
        pos = [(i // 4, i % 4, 1) for i in range(10)]
        self.assertEqual(grid_move(4, "h", pos), 4)
        self.assertEqual(grid_move(3, "l", pos), 3)
        self.assertEqual(grid_move(9, "l", pos), 9)
        self.assertEqual(grid_move(1, "k", pos), 1)
        self.assertEqual(grid_move(9, "j", pos), 9)
        # below is past the end of the short last row: its last face
        self.assertEqual(grid_move(7, "j", pos), 9)

    def test_grid_spanning_vertical(self):
        # row 0: a (cell 0), b spans cells 1-2, c (cell 3); row 1: d spans 0-1, e (cell 2)
        pos = [(0, 0, 1), (0, 1, 2), (0, 3, 1), (1, 0, 2), (1, 2, 1)]
        self.assertEqual(grid_move(2, "j", pos), 4)
        self.assertEqual(grid_move(1, "j", pos), 3)
        self.assertEqual(grid_move(4, "k", pos), 1)
        self.assertEqual(grid_move(3, "k", pos), 0)

    def test_grid_page_moves_rows(self):
        pos = [(i // 4, i % 4, 1) for i in range(100)]
        s = state(mode="normal", cursor=1, count=100, pos=pos)
        s, _ = handle_key(s, 4, 10)
        self.assertEqual(s["cursor"], 21)
        s, _ = handle_key(s, 6, 10)
        self.assertEqual(s["cursor"], 61)
        s, _ = handle_key(s, 2, 10)
        self.assertEqual(s["cursor"], 21)

    def test_grid_layout_fits(self):
        self.assertEqual(grid_layout([], 80), (1, []))
        # median 5 -> cells of 5 plus gap 3 -> 3 per 21 columns; 12 spans 2 cells
        cell, pos = grid_layout([5, 12, 5, 3, 5], 21)
        self.assertEqual(cell, 5)
        self.assertEqual(pos, [(0, 0, 1), (0, 1, 2), (1, 0, 1), (1, 1, 1), (1, 2, 1)])
        for w, (_, c, span) in zip([5, 12, 5, 3, 5], pos):
            self.assertLessEqual(c + span, 3)
            self.assertGreaterEqual(span * cell + (span - 1) * 3, w)
        # wider than the screen: one per row, never more cells than exist
        cell, pos = grid_layout([30, 30], 20)
        self.assertEqual(pos, [(0, 0, 1), (1, 0, 1)])

    def test_cell_spans_reach_both_edges(self):
        # 4 cells in 40 columns: 31 free over 4 cells -> 8, 8, 8, 7
        cells = cell_spans(40, 4)
        self.assertEqual(cells, [(0, 8), (11, 8), (22, 8), (33, 7)])
        self.assertEqual(cells[-1][0] + cells[-1][1], 40)

    def test_centre(self):
        self.assertEqual(centre(0, 8, 4), 2)
        self.assertEqual(centre(11, 19, 10), 15)
        # wider than its slot: never left of the slot
        self.assertEqual(centre(33, 7, 12), 33)

    def test_chip_grid_pads_items(self):
        # median 5 + pad 4 -> 9-wide cells, 3 in 30 columns; 12 + 4 spans 2 cells
        grid = Grid([5, 12, 5, 3, 5, 40], 30, gap=0, pad=4)
        grid.extend(index=grid.n - 1)
        self.assertEqual(grid.cell, 9)
        self.assertEqual(grid.pos, [(0, 0, 1), (0, 1, 2), (1, 0, 1), (1, 1, 1), (1, 2, 1), (2, 0, 3)])

    def test_chip_rects(self):
        grid = Grid([5, 12, 5, 3, 5, 40], 30, gap=0, pad=4)
        grid.extend(index=grid.n - 1)
        cells = cell_spans(30, grid.ncells, gap=0)
        self.assertEqual(cells, [(0, 10), (10, 10), (20, 10)])
        self.assertEqual(chip_rects(grid, cells, 0, 1), [(0, 0, 0, 10), (1, 0, 10, 20)])
        # scrolled by one row: row offsets restart at 0, past the last row nothing
        self.assertEqual(
            chip_rects(grid, cells, 1, 5),
            [(2, 0, 0, 10), (3, 0, 10, 10), (4, 0, 20, 10), (5, 1, 0, 30)],
        )

    def test_box_rows(self):
        self.assertEqual(box_rows(4, 3), ["\u250c\u2500\u2500\u2510", "\u2502  \u2502", "\u2514\u2500\u2500\u2518"])
        heavy = box_rows(4, 3, heavy=True)
        self.assertEqual((heavy[0][0], heavy[1][-1], heavy[2][-1]), ("\u250f", "\u2503", "\u251b"))
        top = box_rows(20, 2, title="search")[0]
        self.assertEqual(top, "\u250c\u2500 search " + "\u2500" * 9 + "\u2510")
        self.assertTrue(all(len(r) == 20 for r in box_rows(20, 5, title="x" * 50)))
        self.assertEqual(box_rows(1, 3), [])

    def test_label_bytes_absolute(self):
        def cup(y, x):
            return b"<%d,%d>" % (y, x)

        places = placements(4, 1, [(0, 0, 0, 9), (1, 1, 9, 9)], lambda i: (["ab", "\u00e9"][i], [2, 1][i]), 1)
        self.assertEqual(places, [(5, 1, 9, "ab", 2, False), (8, 10, 9, "\u00e9", 1, True)])
        out = label_bytes(places, cup, (b"R", b"D", b"S"))
        # blank the inside, label centred, right border resent: all with absolute moves
        self.assertEqual(
            out,
            b"<5,2>R       <5,4>abR<5,9>D\xe2\x94\x82R"
            b"<8,11>R       <8,14>S\xc3\xa9R<8,18>S\xe2\x94\x83R",
        )

    def test_clear_labels_blanks_old_interiors(self):
        import os

        r, w = os.pipe()
        saved = os.dup(1)
        try:
            os.dup2(w, 1)
            clear_labels([(5, 1, 6, "ab", 2, False)], lambda y, x: b"<%d,%d>" % (y, x), (b"R", b"D", b"S"), (1, 7))
            clear_labels([], lambda y, x: b"!", (b"R", b"D", b"S"), (1, 7))
        finally:
            os.dup2(saved, 1)
            os.close(saved)
            os.close(w)
        self.assertEqual(os.read(r, 100), b"<5,2>R    <1,7>")
        os.close(r)

    def test_clean_control_chars(self):
        self.assertEqual(clean("(\x1b[2J^_^\x9b)"), "(?[2J^_^?)")


if __name__ == "__main__":
    unittest.main()
