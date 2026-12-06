"""Read the records of a Series 5 Data file, with each field's rich-text formatting.

Usage: python3 tools/epoc32/data_records.py FILE [FILE ...]

Layout: docs/epoc32/data.md, "Records" and "Formatting and embedded objects".
Needs storecore.py from this folder. Standard library only.
"""
import os
import struct
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import storecore  # noqa: E402

BIT, INT32, REAL64, DATETIME, TEXT8, TEXT16, LONGTEXT8, LONGTEXT16, LONGBINARY = 0, 5, 9, 10, 11, 12, 14, 15, 16
FIXED_SIZES = {1: 1, 2: 1, 3: 2, 4: 2, 5: 4, 6: 4, 7: 8, 8: 4, 9: 8, 10: 8}
LONG_TYPES = (LONGTEXT8, LONGTEXT16, LONGBINARY)


def card(b, p):
    a = b[p]
    if not a & 1:
        return a >> 1, p + 1
    if not a & 2:
        return (a | b[p + 1] << 8) >> 2, p + 2
    return int.from_bytes(b[p:p + 4], 'little') >> 3, p + 4


def read_schema(b):
    """Stream 2: table name, then (name, type, attributes[, max length]) per column."""
    p = b.index(b'\x02', 6) + 1
    n, p = card(b, p)
    table = b[p:p + (n >> 1)].decode('cp1252')
    p += n >> 1
    count, p = card(b, p)
    cols = []
    for _ in range(count):
        n, p = card(b, p)
        name = b[p:p + (n >> 1)].decode('cp1252')
        p += n >> 1
        kind = b[p]
        p += 2
        if kind in (TEXT8, TEXT16):
            p += 1
        cols.append((name, kind))
    return table, cols


class BitReader:
    """Bitmap bits, lowest bit first. A new bitmap byte is taken from the record at the
    point where the next bit is first needed, so later bitmap bytes sit between values."""

    def __init__(self, rec):
        self.rec, self.pos, self.byte, self.used = rec, 0, 0, 8

    def bit(self):
        if self.used == 8:
            if self.pos >= len(self.rec):
                raise EOFError
            self.byte, self.pos, self.used = self.rec[self.pos], self.pos + 1, 0
        v = (self.byte >> self.used) & 1
        self.used += 1
        return v


def read_record(rec, cols, store):
    """Returns {column name: value}; absent columns are left out."""
    r, out = BitReader(rec), {}
    for name, kind in cols:
        try:
            if not r.bit():
                continue
        except EOFError:
            break  # columns after the end of the record are empty
        if kind == BIT:
            out[name] = bool(r.bit())
        elif kind in LONG_TYPES:
            if r.bit():  # inline: u8 length, bytes (at most 255)
                n = rec[r.pos]
                out[name] = rec[r.pos + 1:r.pos + 1 + n]
                r.pos += 1 + n
            else:  # own stream: u32 stream id, u32 length
                sid, size = struct.unpack_from('<II', rec, r.pos)
                out[name] = store.stream(sid)[:size]
                r.pos += 8
        elif kind == TEXT8:
            n = rec[r.pos]
            out[name] = rec[r.pos + 1:r.pos + 1 + n].decode('cp1252')
            r.pos += 1 + n
        elif kind == TEXT16:
            n = rec[r.pos]
            out[name] = rec[r.pos + 1:r.pos + 1 + 2 * n].decode('utf-16-le')
            r.pos += 1 + 2 * n
        elif kind == INT32:
            out[name] = struct.unpack_from('<i', rec, r.pos)[0]
            r.pos += 4
        elif kind == REAL64:
            out[name] = struct.unpack_from('<d', rec, r.pos)[0]
            r.pos += 8
        elif kind == DATETIME:
            out[name] = ('TTime', struct.unpack_from('<q', rec, r.pos)[0])
            r.pos += 8
        elif kind in FIXED_SIZES:
            out[name] = rec[r.pos:r.pos + FIXED_SIZES[kind]]
            r.pos += FIXED_SIZES[kind]
        else:
            raise ValueError('column type %d not handled' % kind)
    if r.pos != len(rec):
        raise ValueError('%d bytes left in record' % (len(rec) - r.pos))
    return out


def records(path):
    store = storecore.Store(path)
    table, cols = read_schema(store.stream(2))
    info = store.stream(4)
    cluster, (count, _) = struct.unpack_from('<I', info, 0)[0], card(info, 8)
    rows = []
    while cluster:
        b = store.stream(cluster)
        cluster, live = struct.unpack_from('<IH', b, 0)
        p, lengths = 6, []
        for _ in range(bin(live).count('1')):
            n, p = card(b, p)
            lengths.append(n)
        for n in lengths:
            rows.append(read_record(b[p:p + n], cols, store))
            p += n
    if len(rows) != count:
        raise ValueError('read %d records, stream 4 says %d' % (len(rows), count))
    return table, cols, rows


def u32(b, p):
    return struct.unpack_from('<I', b, p)[0], p + 4


def format_list(b, p):
    n, p = u32(b, p)
    return b[p:p + n], p + n


def read_formatting(blob):
    """A B column: u32 offset of the formatting (4 unless objects are stored first), then
    the rich-text formatting layout used by Word and Agenda (u16 styled, always 0 here)."""
    p, _ = u32(blob, 0)
    styled = struct.unpack_from('<H', blob, p)[0]
    p += 2
    shared = {}
    count = blob[p]
    p += 1
    for _ in range(count):
        number, p = u32(blob, p)
        para, p = format_list(blob, p)
        if styled:
            p += 1
        char, p = format_list(blob, p)
        shared[number] = (para, char)
    paragraphs, p = u32(blob, p)
    paras = []
    for _ in range(paragraphs):
        length, p = u32(blob, p)
        kind = blob[p]
        p += 1
        if kind == 0:
            para, p = format_list(blob, p)
            if styled:
                p += 1
            runs, p = u32(blob, p)
            paras.append((length, para, runs))
        else:
            paras.append((length, shared[kind], None))
    run_count, p = u32(blob, p)
    runs = []
    for _ in range(run_count):
        kind = blob[p]
        length, p = u32(blob, p + 1)
        char, p = format_list(blob, p)
        obj = None
        if kind == 1:  # embedded object: uid, directory offset (from the blob start), width, height
            obj = struct.unpack_from('<IIII', blob, p)
            p += 16
        runs.append((length, char, obj))
    if p != len(blob):
        raise ValueError('%d bytes left in formatting' % (len(blob) - p))
    return paras, runs


def show_text(b):
    return b.decode('cp1252').replace('\x06', '¶').replace('\x0e', '▣')


if __name__ == '__main__':
    for path in sys.argv[1:]:
        table, cols, rows = records(path)
        print('== %s: table %s, %d columns, %d records' % (path, table, len(cols), len(rows)))
        for row in rows:
            for name, value in row.items():
                kind = dict(cols)[name]
                if kind == LONGBINARY:
                    paras, runs = read_formatting(value)
                    objects = sum(1 for r in runs if r[2])
                    print('   %s: formatting, %d paragraphs, %d runs, %d objects' % (name, len(paras), len(runs), objects))
                elif kind in (LONGTEXT8,):
                    print('   %s: %s' % (name, show_text(value)[:100]))
                else:
                    print('   %s: %r' % (name, value))
            print('   --')
