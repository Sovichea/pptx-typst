"""Validate editable rectangular table merges without giving up any cells."""
import re


def _integer(value):
    if not re.fullmatch(r"[0-9]+", value):
        raise ValueError("table span and coordinates must be literal integers")
    return int(value)


def _claim(occupied, rows, cols, row, col, rowspan, colspan):
    if (row < 0 or col < 0 or rowspan < 1 or colspan < 1
            or row + rowspan > rows or col + colspan > cols):
        raise ValueError("table cell extends outside its declared grid")
    region = {(r, c) for r in range(row, row + rowspan)
              for c in range(col, col + colspan)}
    if occupied.intersection(region):
        raise ValueError("table cells overlap")
    occupied.update(region)
    return region


def source_spans(table):
    rows, cols = len(table.rows), len(table.columns)
    if not rows or not cols:
        raise ValueError("PowerPoint table grid is empty")
    slots = [list(row.cells) for row in table.rows]
    occupied = set()
    covered = {}
    origins = []
    on = {"1", "true", "on"}
    if any(len(row) != cols for row in slots):
        raise ValueError("PowerPoint table row has the wrong number of cells")
    for r, cells in enumerate(slots):
        for c, cell in enumerate(cells):
            attrs = cell._tc.attrib
            flags = (attrs.get("vMerge") in on, attrs.get("hMerge") in on)
            rowspan = _integer(attrs.get("rowSpan", "1"))
            colspan = _integer(attrs.get("gridSpan", "1"))
            if (r, c) in covered:
                r0, c0, nr, nc = covered[(r, c)]
                if flags != (r > r0, c > c0):
                    raise ValueError("PowerPoint table has inconsistent merge continuations")
                if rowspan not in (1, nr if r == r0 else 1) or colspan not in (1, nc if c == c0 else 1):
                    raise ValueError("PowerPoint continuation carries a conflicting cell span")
                continue
            if any(flags):
                raise ValueError("PowerPoint table contains an orphan merge continuation")
            region = _claim(occupied, rows, cols, r, c, rowspan, colspan)
            covered.update((p, (r, c, rowspan, colspan)) for p in region if p != (r, c))
            origins.append((r, c, rowspan, colspan))
    return origins


def target_spans(cells, rows, cols):
    occupied = set()
    cursor = 0
    origins = []
    for style, body in cells:
        while cursor < rows * cols and divmod(cursor, cols) in occupied:
            cursor += 1
        row, col = divmod(cursor, cols)
        x,y=style.get("x","auto"),style.get("y","auto")
        if (x=="auto") != (y=="auto"):
            raise ValueError("table cells require both explicit coordinates or neither")
        if x!="auto":
            col,row=_integer(x),_integer(y)
        rowspan = _integer(style.get("rowspan", "1"))
        colspan = _integer(style.get("colspan", "1"))
        _claim(occupied, rows, cols, row, col, rowspan, colspan)
        if x=="auto":
            cursor = row * cols + col + 1
        origins.append((row, col, rowspan, colspan, style, body))
    if len(occupied) != rows * cols:
        raise ValueError("table cells do not cover the declared grid")
    return origins
