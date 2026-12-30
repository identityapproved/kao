class Grid:
    # equal cells (median item width + pad) packed row by row; a wider item spans several cells, none is cut.
    # Rows are packed on demand: pos[i] = (row, first cell, span), starts[r] = first index of row r.
    # pad is what a chip adds around its label (border and inner space).
    def __init__(self, widths, width, gap=3, pad=0):
        self.widths = widths
        self.n = len(widths)
        self.pad = pad
        sample = sorted(widths[i] for i in range(min(self.n, 2000)))
        self.cell = max(sample[len(sample) // 2], 1) + pad if sample else 1 + pad
        self.ncells = max(1, (width + gap) // (self.cell + gap))
        self.gap = gap
        self.pos = []
        self.starts = []
        self.row = -1
        self.used = self.ncells

    def done(self):
        return len(self.pos) == self.n

    def extend(self, index=-1, row=-1):
        # pack until entry `index` is placed and row `row` is complete
        pos, widths, ncells, step = self.pos, self.widths, self.ncells, self.cell + self.gap
        extra = self.pad + self.gap
        i = len(pos)
        while i < self.n and (i <= index or self.row <= row):
            span = min(ncells, -(-(widths[i] + extra) // step))
            if self.used + span > ncells:
                self.row += 1
                self.used = 0
                self.starts.append(i)
            pos.append((self.row, self.used, span))
            self.used += span
            i += 1


def grid_layout(widths, width, gap=3, pad=0):
    grid = Grid(widths, width, gap, pad)
    grid.extend(index=grid.n - 1)
    return grid.cell, grid.pos


def cell_spans(width, ncells, gap=3):
    # (x, width) per cell, stretched so the grid reaches both screen edges
    free = max(width - gap * (ncells - 1), ncells)
    base, extra = divmod(free, ncells)
    cells = []
    x = 0
    for i in range(ncells):
        cw = base + (i < extra)
        cells.append((x, cw))
        x += cw + gap
    return cells


def centre(x, width, item_width):
    # left edge that centres an item in [x, x + width); never left of x
    return x + max((width - item_width) // 2, 0)


def popup_rect(h, w, lines):
    # (y, x, height, width) of a box centred over an h x w screen holding `lines`, clipped to fit
    height = min(len(lines) + 2, max(h - 1, 2))
    width = min(max((len(t) for t in lines), default=0) + 4, w)
    return max((h - 1 - height) // 2, 0), max((w - width) // 2, 0), height, width


def chip_rects(grid, cells, scroll, rows):
    # (index, screen row offset, x, width) of every item in grid rows scroll..scroll+rows-1
    pos, starts = grid.pos, grid.starts
    out = []
    for r in range(scroll, min(scroll + rows, len(starts))):
        i = starts[r]
        while i < len(pos) and pos[i][0] == r:
            _, c, span = pos[i]
            last = cells[c + span - 1]
            out.append((i, r - scroll, cells[c][0], last[0] + last[1] - cells[c][0]))
            i += 1
    return out


def grid_move(cursor, direction, pos, rows=1):
    # pos[i] = (row, first cell, span)
    count = len(pos)
    if count == 0:
        return 0
    row, cell, _ = pos[cursor]
    if direction == "h":
        return cursor - 1 if cursor > 0 and pos[cursor - 1][0] == row else cursor
    if direction == "l":
        return cursor + 1 if cursor + 1 < count and pos[cursor + 1][0] == row else cursor
    target = row + rows if direction == "j" else row - rows
    target = max(0, min(target, pos[-1][0]))
    if target == row:
        return cursor
    # the face covering this cell in the target row, else the last one starting left of it
    best = None
    for i, (r, c, _) in enumerate(pos):
        if r == target and (best is None or c <= cell):
            best = i
        elif r > target:
            break
    return best
