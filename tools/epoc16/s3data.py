#!/usr/bin/env python3
"""Reference reader for Psion Series 3/3a/3c/3mx/Siena Data files (docs/epoc16/data.md).
Usage: s3data.py file.DBF [...]   - prints the labels and every entry.
Header: 'OPLDatabaseFile\\0', u16 version, u16 header size, u16 version needed. Records:
u16 word (low 12 bits length, high 4 type): 1 entry, 2 field types (0 word, 1 long,
2 real, 3 string), 3 descriptive (subrecord 4 = labels as length-prefixed strings).
An empty label continues the label above onto another line (Data's Address)."""
import struct, sys

def records(b):
    o = struct.unpack_from('<H', b, 18)[0]
    while o + 2 <= len(b):
        w = struct.unpack_from('<H', b, o)[0]
        n = w & 0x0FFF
        if w == 0xFFFF and not b[o:].strip(b'\xff'): return   # unwritten Flash
        if w == 0xFFFF or o + 2 + n > len(b): break
        yield w >> 12, b[o + 2:o + 2 + n]; o += 2 + n
    if o < len(b): print('warning: damaged from byte %d; anything after it was not read' % o, file=sys.stderr)

def labels(desc):
    o = 0
    while o + 2 <= len(desc):
        w = struct.unpack_from('<H', desc, o)[0]; n = w & 0x0FFF; body = desc[o + 2:o + 2 + n]; o += 2 + n
        if w >> 12 == 4:
            out, p = [], 0
            while p < len(body): out.append(body[p + 1:p + 1 + body[p]]); p += 1 + body[p]
            return out
    return None

def text(b): return b.replace(b'\x05', b' ').decode('cp850').strip()

def read(path):
    b = open(path, 'rb').read()
    assert b[:16] == b'OPLDatabaseFile\x00', 'not a Series 3 database'
    types, names, rows = [], None, []
    for t, body in records(b):
        if t == 1: rows.append(body)
        elif t == 2: types = list(body)
        elif t == 3: names = labels(body)
    names = [text(n) for n in names] if names else ['Field %d' % (i + 1) for i in range(len(types))]
    entries = []
    for row in rows:
        p, vals = 0, []
        while p < len(row):
            t = types[len(vals)] if len(vals) < len(types) else 3
            if t == 3: vals.append(row[p + 1:p + 1 + row[p]].decode('cp850')); p += 1 + row[p]
            elif t == 0: vals.append(struct.unpack_from('<h', row, p)[0]); p += 2
            elif t == 1: vals.append(struct.unpack_from('<i', row, p)[0]); p += 4
            else: vals.append(struct.unpack_from('<d', row, p)[0]); p += 8
        entry, last = {}, None
        for i, v in enumerate(vals):
            name = names[i] if i < len(names) else 'Field %d' % (i + 1)
            if name: last = name
            if v in ('', None): continue
            key = name or last
            entry[key] = entry[key] + '\n' + str(v) if key in entry and not name else v
        entries.append(entry)
    return [n for n in names if n], entries

if __name__ == '__main__':
    for f in sys.argv[1:]:
        names, entries = read(f)
        print('==', f); print('  labels:', ', '.join(names))
        for i, e in enumerate(entries): print('  entry', i + 1, e)
