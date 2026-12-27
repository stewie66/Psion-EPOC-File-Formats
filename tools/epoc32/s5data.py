#!/usr/bin/env python3
"""Reference reader for Psion Series 5/5mx/7 Data files (docs/epoc32/data.md).
Usage: s5data.py file [file...]   - prints the labels and every entry.

Rules (all verified on samples/epoc32/data/, and by files written to these
rules opening in Data on an emulated Series 5mx):
- Record bitmap bytes are interleaved with the values: byte k is read where the first bit
  at or after bit 8k is needed; bytes past the end of the record read as zero.
- Bit (Yes/No) columns take two bits (present, value). Long columns (LongText8/16,
  LongBinary) take one bit when absent and two when present (present, inline). Inline:
  u8 length + bytes; out of line: u32 stream id + u32 length.
- Memo text ends with 06 (EPOC paragraph end); 06 inside separates paragraphs.
- Clusters chain through their first u32 (next cluster stream, 0 = last).
Not decoded: embedded objects (present ColB values), Text16 columns."""
import struct, sys, datetime, os
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import storecore as sc

T_BIT, T_TEXT8, T_TEXT16, T_LONGTEXT8, T_LONGTEXT16, T_LONGBIN = 0, 11, 12, 14, 15, 16
LONG = (T_LONGTEXT8, T_LONGTEXT16, T_LONGBIN)
NAMES = {0:'Bit',1:'Int8',2:'Uint8',3:'Int16',4:'Uint16',5:'Int32',6:'Uint32',7:'Int64',8:'Real32',
         9:'Real64',10:'DateTime',11:'Text8',12:'Text16',13:'Binary',14:'LongText8',15:'LongText16',16:'LongBinary'}
INTS = {1:('<b',1),2:('<B',1),3:('<h',2),4:('<H',2),5:('<i',4),6:('<I',4),7:('<q',8)}
SYMBIAN_TO_UNIX = 62168256000   # seconds from 1 Jan year 0 (Symbian calendar) to 1970
UID_LABELS = 0x1000012E

def parse_schema(b):
    r = sc.R(b); r.raw(10)                                    # 69000010 00 01000000 02
    r.desc()                                                  # table name
    cols = []
    for _ in range(r.card()):
        name = r.desc(); typ = r.u8(); attr = r.u8()
        maxlen = r.u8() if typ in (11, 12, 13) else None
        cols.append(dict(name=name, type=typ, attr=attr, maxlen=maxlen))
    clustering = r.card(); manager = r.u32()
    return cols, clustering, manager

def parse_labels(b):
    """Label stream: u32 schema stream, u32 n + n column ids, u8 sorted, u32 n + n sort columns
    (u32 column number, u8 open), 02, table name, u32 last column number, cardinality count, then per label: name, u8 type,
    u32 column number, i32 max length (-1 unless Text), 16 bytes of settings."""
    r = sc.R(b)
    schema = r.u32(); [r.u32() for _ in range(r.u32())]
    r.u8(); sort = [(r.u32(), r.u8()) for _ in range(r.u32())]
    r.u8(); r.desc(); r.u32()
    labels = []
    for _ in range(r.card()):
        labels.append(dict(name=r.desc(), type=r.u8(), column=r.u32(),
                           maxlen=struct.unpack('<i', r.raw(4))[0], settings=r.raw(16)))
    assert r.end(), 'bytes left after the labels'
    return schema, labels, sort

def memo(b):
    if b.endswith(b'\x06'): b = b[:-1]
    return b.replace(b'\x06', b'\n').replace(b'\x07', b'\n').decode('cp1252', 'replace')

def decode_record(cols, body, long_stream):
    p = 0; bm = []
    def bit(i):
        nonlocal p
        while len(bm) <= i // 8:
            if p < len(body): bm.append(body[p]); p += 1
            else: bm.append(0)
        return (bm[i // 8] >> (i % 8)) & 1
    n = 0; vals = []
    for c in cols:
        t = c['type']
        if t == T_BIT:
            fl, v = bit(n), bit(n + 1); n += 2
            vals.append(bool(v) if fl else None); continue
        present = bit(n); n += 1
        if not present: vals.append(None); continue
        if t in LONG:
            inline = bit(n); n += 1
            if inline:
                ln = body[p]; raw = body[p + 1:p + 1 + ln]; p += 1 + ln
            else:
                sid, ln = struct.unpack_from('<II', body, p); p += 8
                raw = long_stream(sid)[:ln]
            vals.append(('object', raw) if t == T_LONGBIN else memo(raw)); continue
        if t == T_TEXT8:
            ln = body[p]; vals.append(body[p + 1:p + 1 + ln].decode('cp1252')); p += 1 + ln
        elif t in INTS:
            fmt, size = INTS[t]; vals.append(struct.unpack_from(fmt, body, p)[0]); p += size
        elif t == 8: vals.append(struct.unpack_from('<f', body, p)[0]); p += 4
        elif t == 9: vals.append(struct.unpack_from('<d', body, p)[0]); p += 8
        elif t == 10:
            us = struct.unpack_from('<q', body, p)[0]; p += 8
            vals.append(datetime.datetime(1970, 1, 1) + datetime.timedelta(microseconds=us - SYMBIAN_TO_UNIX * 10**6))
        else: raise ValueError('unsupported column type %d' % t)
    if p != len(body): raise ValueError('record not fully consumed (%d of %d): %s' % (p, len(body), body.hex()))
    return vals

def read(path):
    """Returns (labels, entries): each entry a dict of label name -> value."""
    s = sc.Store(path)
    r = sc.R(s.stream(s.root))
    root = dict((r.u32(), r.u32()) for _ in range(r.card()))
    schema_id, labels, sort = parse_labels(s.stream(root[UID_LABELS]))
    cols, clustering, manager = parse_schema(s.stream(schema_id))
    m = sc.R(s.stream(manager)); cluster = m.u32(); m.u32(); count = m.card()
    index = {c['name'].lower(): i for i, c in enumerate(cols)}
    entries = []
    while cluster:
        x = s.stream(cluster)
        nxt, mask = struct.unpack_from('<IH', x, 0)
        r = sc.R(x[6:]); lens = [r.card() for i in range(16) if mask >> i & 1]
        for ln in lens:
            vals = decode_record(cols, r.raw(ln), s.stream)
            entry = {}
            for lb in labels:
                i = index.get('cola%d' % lb['column'])
                if i is not None and vals[i] is not None: entry[lb['name']] = vals[i]
            entries.append(entry)
        cluster = nxt
    assert len(entries) == count, 'record manager lists %d entries, found %d' % (count, len(entries))
    return labels, entries

if __name__ == '__main__':
    for f in sys.argv[1:]:
        labels, entries = read(f)
        print('==', f)
        print('  labels:', ', '.join('%s:%s' % (l['name'], NAMES.get(l['type'])) for l in labels))
        for i, e in enumerate(entries): print('  entry', i + 1, e)
