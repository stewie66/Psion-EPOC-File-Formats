#!/usr/bin/env python3
"""Read Psion (EPOC) Sheet data: cell values, formats and sizes of the first
worksheet.  Formulas are not evaluated (the file stores each result) and charts
are not read.  See docs/epoc32/sheet.md."""
from psion_objects import (Cursor, FormatError, S_SHEET, S_CHART, char_list, para_list)

ERRORS = {0: "", 1: "#NULL!", 2: "#DIV/0!", 3: "#VALUE!", 4: "#REF!", 5: "#NAME?",
          6: "#NUM!", 7: "#N/A"}


def cell_layout(c):
    marker, flags = c.u8(), c.u8()
    if marker != 2 or flags & ~7:
        raise FormatError("bad cell layout at offset %d" % (c.p - 2))
    out = {}
    if flags & 1:
        out["para"] = para_list(c)
    if flags & 2:
        out["char"] = char_list(c)
    if flags & 4:
        if c.u8() != 2:
            raise FormatError("bad number format at offset %d" % (c.p - 1))
        out["format"], out["decimals"] = c.u8(), c.u8() >> 1
    return out


def cell(c):
    position = int.from_bytes(c.take(3), "little")
    flags = c.u8()
    out = {"column": position >> 2 & 0xFF, "row": position >> 10 & 0x3FFF}
    kind = flags >> 5
    if kind == 0:
        out["type"], out["value"] = "blank", None
    elif kind == 1:
        out["type"], out["value"] = "number", c.i32()
    elif kind == 2:
        out["type"], out["value"] = "boolean", bool(c.u8())
    elif kind == 3:
        out["type"], out["value"] = "error", ERRORS.get(c.u16(), "#ERR")
    elif kind == 4:
        out["type"], out["value"] = "number", c.real()
    elif kind == 5:
        out["type"], out["value"] = "string", c.desc()
    else:
        raise FormatError("unknown cell type %d at offset %d" % (kind, c.p - 1))
    if flags & 0x10:
        out["layout"] = cell_layout(c)
    if flags & 0x08:
        out["formula"] = c.card()  # index counted back from the end of the formula list
    return out


def lines(store, offset):
    """Default layouts of whole rows or columns."""
    c = store.at(offset)
    if c.u8() != 2:
        raise FormatError("bad line list at offset %d" % (c.p - 1))
    out = {}
    for _ in c.count(c.card(), 3):
        number = c.card()
        out[number] = cell_layout(c)
    return out


def grid(store, offset):
    c = store.at(offset)
    show = c.u8()
    c.take(3)
    out = {"column_titles": bool(show & 1), "row_titles": bool(show & 2),
           "vertical_lines": bool(show & 4), "horizontal_lines": bool(show & 8)}
    # first row, first column, last row, last column
    out["grid_range"] = [c.u32() for _ in range(4)]
    for axis in ("row", "column"):
        out["default_%s_size" % axis] = c.u32()
        sizes = {}
        for _ in c.count(c.card(), 8):
            n = c.u32()
            sizes[n] = c.u32()
        out["%s_sizes" % axis] = sizes
    return out


def parse_sheet(store, depth=0):
    c = store.stream(S_SHEET)
    marker = c.u8()
    if marker not in (2, 4):
        raise FormatError("unknown workbook version %d" % marker)
    c.u32()  # info
    formulas_at, sheets_at = c.u32(), c.u32()
    c.u32()  # variables (named cells)
    c = store.at(sheets_at)
    if c.u8() != 2:
        raise FormatError("bad worksheet list")
    n = c.card()
    if n < 1:
        raise FormatError("no worksheet")
    c.u8()
    w = store.at(c.u32())
    w.u8()
    out = {"show_zeros": bool(w.u8()), "default": cell_layout(w), "worksheets": n,
           "charts": 0}
    if S_CHART in store.streams:
        g = store.stream(S_CHART)
        if g.u8() != 2:
            raise FormatError("bad chart list")
        out["charts"] = g.card()  # chart contents are not read
    rows_at, cols_at, cells_at, grid_at = w.u32(), w.u32(), w.u32(), w.u32()
    out["rows"], out["columns"] = lines(store, rows_at), lines(store, cols_at)
    out["grid"] = grid(store, grid_at)
    c = store.at(cells_at)
    if c.u8() != 2:
        raise FormatError("bad cell list")
    c.u8()
    out["cells"] = [cell(c) for _ in c.count(c.card(), 4)]
    f = store.at(formulas_at)
    if f.u8() != 2:
        raise FormatError("bad formula list")
    out["formulas"] = []
    for _ in f.count(f.card()):
        out["formulas"].append(f.desc_bytes())
    return out
