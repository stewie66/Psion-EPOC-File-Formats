#!/usr/bin/env python3
"""Read Psion (EPOC) Word, Sheet, Sketch and Record data, standalone or embedded
in a Series 5 Agenda entry.  Read-only.  Standard library only.

Format description: docs/epoc32/objects.md, word.md and sheet.md.  Every parser raises FormatError (with the
absolute offset) on anything it does not understand; callers keep the raw bytes
and report it, rather than guessing.
"""
import struct

UID_DIRECT = 0x10000037
UID_APPDLL = 0x1000006D
KIND = {0x1000007F: "word", 0x10000085: "texted", 0x10000088: "sheet",
        0x1000007D: "sketch", 0x1000007E: "record"}

S_APPID = 0x10000089
S_SECURITY = 0x100000CD
S_STYLES = 0x10000104
S_PAGE = 0x10000105
S_TEXT = 0x10000106
S_LAYOUT = 0x10000143
S_WORDSTATUS = 0x10000243
S_SKETCH = 0x1000007D
S_SOUND = 0x10000052
S_SHEET = 0x1000011D
S_SHEETUI = 0x1000011F
S_CHART = 0x10000121

U_RICHTEXT = 0x1000005C
U_RT_FIELDS = 0x10000063
U_RT_OTHER = 0x10000065
U_RT_MARKUP = 0x10000066
U_RT_TEXT = 0x10000064
U_PICTURE = 0x10000051          # "an object sits here" marker in a layout
U_OBJ_DISPLAY = 0x10000146
U_OBJ_ICON = 0x1000012A
U_OBJ_STORE = 0x10000144
OBJECT_CHAR = "\x0e"


class FormatError(ValueError):
    pass


class Cursor:
    def __init__(self, data, pos):
        self.d, self.p = data, pos

    def take(self, n):
        if n < 0 or self.p < 0 or self.p + n > len(self.d):
            raise FormatError("read of %d bytes past end at offset %d" % (n, self.p))
        b = self.d[self.p:self.p + n]
        self.p += n
        return b

    def u8(self):
        return self.take(1)[0]

    def u16(self):
        return struct.unpack("<H", self.take(2))[0]

    def u32(self):
        return struct.unpack("<I", self.take(4))[0]

    def i32(self):
        return struct.unpack("<i", self.take(4))[0]

    def real(self):
        return struct.unpack("<d", self.take(8))[0]

    def card(self):
        """TCardinality: 1, 2 or 4 bytes, low bits give the size."""
        b = self.u8()
        if not b & 1:
            return b >> 1
        if b & 3 == 1:
            return (b | self.u8() << 8) >> 2
        if b & 7 == 3:
            rest = self.take(3)
            return (b | int.from_bytes(rest, "little") << 8) >> 3
        raise FormatError("bad cardinality at offset %d" % (self.p - 1))

    def desc_bytes(self):
        """8-bit descriptor (string): cardinality (length*4+2), then bytes."""
        n = self.card()
        if n & 1 == 0:
            raise FormatError("not an 8-bit string at offset %d" % self.p)
        return self.take(n >> 1)

    def desc(self):
        return self.desc_bytes().decode("cp1252", "replace")

    def count(self, n, each=1):
        if n * each > len(self.d) - self.p:
            raise FormatError("impossible count %d at offset %d" % (n, self.p))
        return range(n)

    def expect(self, value):
        got = self.u32()
        if got != value:
            raise FormatError("expected 0x%08X at offset %d, found 0x%08X" % (value, self.p - 4, got))


class Store:
    """A direct store: every stream offset is relative to `base`.
    A document file has base 0; an embedded object has its own base."""

    def __init__(self, data, base, root):
        self.data, self.base = data, base
        c = Cursor(data, base + root)
        self.streams = {}
        for _ in c.count(c.card(), 8):
            uid, off = c.u32(), c.u32()
            self.streams[uid] = off

    def at(self, offset):
        return Cursor(self.data, self.base + offset)

    def stream(self, uid):
        if uid not in self.streams:
            raise FormatError("stream 0x%08X missing" % uid)
        return self.at(self.streams[uid])

    def kind(self):
        c = self.stream(S_APPID)
        return KIND.get(c.u32(), "unknown")


def load_file(data):
    """A standalone .Word/.Sheet/.Sketch/.Record file -> (kind, Store)."""
    c = Cursor(data, 0)
    u1, u2, u3, _check, root = c.u32(), c.u32(), c.u32(), c.u32(), c.u32()
    if u1 != UID_DIRECT or u2 != UID_APPDLL:
        raise FormatError("not an EPOC document file")
    store = Store(data, 0, root)
    return KIND.get(u3, "unknown"), store


# ---------------------------------------------------------------- formatting

def _colour(c):
    return "#%02x%02x%02x" % (c.u8(), c.u8(), c.u8())


def _border(c):
    return {"style": c.u8(), "width": c.u32(), "colour": _colour(c), "extra": c.u8()}


def _font(c):
    n = c.u8()
    name = c.take(max(n - 1, 0)).decode("cp1252", "replace")
    return {"name": name, "screen": c.u8() if n else None}


def para_list(c):
    """u32 byte length, then (code, value) pairs."""
    length = c.u32()
    end = c.p + length
    if end > len(c.d):
        raise FormatError("paragraph format list too long at offset %d" % c.p)
    out = {}
    while c.p < end:
        k = c.u8()
        if k == 0x01:
            out["background"] = _colour(c)
        elif k in (0x02, 0x03, 0x04):
            out[{2: "indent_left", 3: "indent_right", 4: "indent_first"}[k]] = c.i32()
        elif k == 0x05:
            out["align"] = c.u8()
        elif k == 0x06:
            out["valign"] = c.u8()
        elif k in (0x07, 0x09, 0x0A):
            out[{7: "line_spacing", 9: "space_before", 10: "space_after"}[k]] = c.i32()
        elif 0x08 == k or 0x0B <= k <= 0x0F:
            out[{8: "line_spacing_exact", 11: "keep_together", 12: "keep_with_next",
                 13: "new_page", 14: "widow_control", 15: "wrap"}[k]] = c.u8()
        elif k == 0x10:
            out["border_distance"] = c.i32()
        elif 0x11 <= k <= 0x14:
            out[("border_top", "border_bottom", "border_left", "border_right")[k - 0x11]] = _border(c)
        elif k == 0x15:
            n = c.u8()
            stop = c.p + n
            b = {"size": c.u32(), "char": c.u8(), "hanging": c.u8(), "colour": _colour(c)}
            b["font"] = _font(c)
            if c.p != stop:
                raise FormatError("bullet length mismatch at offset %d" % c.p)
            out["bullet"] = b
        elif k == 0x16:
            out["tab_interval"] = c.i32()
        elif k == 0x17:
            out.setdefault("tabs", []).append((c.i32(), c.u8()))
        else:
            # the list length is known: keep what was read, report the rest
            out["unread"] = "code 0x%02X at offset %d" % (k, c.p - 1)
            c.p = end
    if c.p != end:
        raise FormatError("paragraph format list overran at offset %d" % c.p)
    return out


def char_list(c):
    length = c.u32()
    end = c.p + length
    if end > len(c.d):
        raise FormatError("character format list too long at offset %d" % c.p)
    out = {}
    while c.p < end:
        k = c.u8()
        if k in (0x19, 0x1A):
            out["colour" if k == 0x19 else "highlight"] = _colour(c)
        elif k == 0x1C:
            out["size"] = c.i32()
        elif k in (0x1D, 0x1E, 0x1F, 0x20, 0x21):
            out[{0x1D: "italic", 0x1E: "bold", 0x1F: "script", 0x20: "underline",
                 0x21: "strike"}[k]] = c.u8()
        elif k == 0x22:
            out["font"] = _font(c)
        elif k in (0x18, 0x1B, 0x23, 0x24):
            out["unknown_%02x" % k] = c.u8()
        else:
            # the list length is known: keep what was read, report the rest
            out["unread"] = "code 0x%02X at offset %d" % (k, c.p - 1)
            c.p = end
    if c.p != end:
        raise FormatError("character format list overran at offset %d" % c.p)
    return out


def parse_markup(store, offset):
    """Rich-text formatting stream: shared paragraph types, one record per
    paragraph, then the character runs."""
    c = store.at(offset)
    styled = c.u16()
    if styled not in (0, 1):
        raise FormatError("bad markup flag %d at offset %d" % (styled, c.p - 2))
    types = {}
    for _ in c.count(c.u8(), 4):
        number = c.u32()
        t = {"para": para_list(c)}
        if styled:
            t["style"] = c.u8()
        t["char"] = char_list(c)
        types[number] = t
    paragraphs = []
    for _ in c.count(c.u32(), 5):
        p = {"length": c.u32(), "type": c.u8()}
        if p["type"] == 0:
            p["para"] = para_list(c)
            if styled:
                p["style"] = c.u8()
            p["nruns"] = c.u32()
        else:
            if p["type"] not in types:
                raise FormatError("unknown paragraph type %d" % p["type"])
            p.update(types[p["type"]])
            p["nruns"] = 0
        paragraphs.append(p)
    runs = []
    for _ in c.count(c.u32(), 9):
        r = {"object": c.u8(), "length": c.u32(), "char": char_list(c)}
        if r["object"] not in (0, 1):
            raise FormatError("unknown run type %d at offset %d" % (r["object"], c.p))
        if r["object"]:
            c.expect(U_PICTURE)
            r["offset"], r["width"], r["height"] = c.u32(), c.u32(), c.u32()
        runs.append(r)
    it = iter(runs)
    for p in paragraphs:
        try:
            p["runs"] = [next(it) for _ in range(p.pop("nruns"))]
        except StopIteration:
            raise FormatError("fewer character runs than paragraphs need")
    if next(it, None) is not None:
        raise FormatError("unused character runs")
    return paragraphs


def parse_text(c):
    return c.take(c.card()).decode("cp1252", "replace")


def build_paragraphs(text, markup, store, depth):
    """Join text, formatting and embedded objects into a list of paragraphs:
    {"para": {...}, "style": id|None, "runs": [{"text", "char", "object"?}]}"""
    chunks = text.split("\x06")
    if chunks and chunks[-1] == "":
        chunks.pop()
    if markup is None:
        return [{"para": {}, "style": None, "runs": [{"text": s, "char": {}}]} for s in chunks]
    out, pos = [], 0
    for p in markup:
        body = text[pos:pos + p["length"]]
        pos += p["length"]
        if body.endswith("\x06"):
            body = body[:-1]
        runs = []
        if p["runs"]:
            at = 0
            for r in p["runs"]:
                seg = text[pos - p["length"] + at:pos - p["length"] + at + r["length"]].rstrip("\x06")
                at += r["length"]
                item = {"text": seg, "char": dict(p.get("char", {}), **r["char"])}
                if r["object"]:
                    item["object"] = parse_object(store, r["offset"], r["width"], r["height"], depth + 1)
                runs.append(item)
            if at < len(body):
                runs.append({"text": body[at:], "char": p.get("char", {})})
        else:
            runs.append({"text": body, "char": p.get("char", {})})
        out.append({"para": p["para"], "style": p.get("style"), "runs": runs})
    if pos < len(text) - 1:
        out.append({"para": {}, "style": None, "runs": [{"text": text[pos:], "char": {}}]})
    return out


def rich_text(store, offset, depth=0):
    """A rich-text root: UID, (uid, offset) pairs, then the text itself."""
    c = store.at(offset)
    c.expect(U_RICHTEXT)
    parts = {}
    while True:
        uid = c.u32()
        if uid == U_RT_TEXT:
            break
        if uid not in (U_RT_FIELDS, U_RT_OTHER, U_RT_MARKUP):
            raise FormatError("unknown rich text part 0x%08X at offset %d" % (uid, c.p - 4))
        parts[uid] = c.u32()
    text = parse_text(c)
    markup = parse_markup(store, parts[U_RT_MARKUP]) if parts.get(U_RT_MARKUP) else None
    return {"text": text, "paragraphs": build_paragraphs(text, markup, store, depth),
            "has_fields": bool(parts.get(U_RT_FIELDS))}


# ---------------------------------------------------------------- embedding

def parse_object(store, offset, width=None, height=None, depth=1):
    """An embedded object: a three-entry stream dictionary at `offset`.
    Returns a dict; on failure it has "error" instead of "content"."""
    obj = {"offset": store.base + offset, "width": width, "height": height}
    try:
        if depth > 4:
            raise FormatError("objects nested too deeply")
        c = store.at(offset)
        parts = {}
        for _ in c.count(c.card(), 8):
            uid, off = c.u32(), c.u32()
            parts[uid] = off
        if U_OBJ_STORE not in parts:
            raise FormatError("no embedded store at offset %d" % (store.base + offset))
        if U_OBJ_DISPLAY in parts:
            d = store.at(parts[U_OBJ_DISPLAY])
            obj["as_icon"] = d.u8() == 0
            obj["display_width"], obj["display_height"] = d.u32(), d.u32()
        if U_OBJ_ICON in parts:
            d = store.at(parts[U_OBJ_ICON])
            obj["name"] = d.desc()
        base = store.base + parts[U_OBJ_STORE]
        root = Cursor(store.data, base).u32()
        inner = Store(store.data, base, root)
        obj["kind"] = inner.kind()
        obj["content"] = parse_document(obj["kind"], inner, depth)
    except (FormatError, struct.error, IndexError, RecursionError) as e:
        obj["error"] = str(e)
    return obj


def parse_document(kind, store, depth=0):
    if S_SECURITY in store.streams:
        raise FormatError("password protected: contents are encrypted")
    if kind == "word":
        return parse_word(store, depth)
    if kind == "sketch":
        return parse_sketch(store)
    if kind == "record":
        return parse_record(store)
    if kind == "sheet":
        import psion_sheet
        return psion_sheet.parse_sheet(store, depth)
    raise FormatError("no reader for object type %r" % kind)


# ---------------------------------------------------------------- Word

def parse_styles(store):
    c = store.stream(S_STYLES)
    normal = {"name": "Normal", "para": para_list(c), "char": char_list(c)}
    c.u32()  # hotkey
    for _ in c.count(c.u8(), 4):
        c.u32()
    styles = {0: normal}
    for i in c.count(c.u8(), 8):
        name = c.desc()
        c.u32()  # built-in / user style marker
        c.u32()  # outline level
        styles[0xFF - i] = {"name": name, "char": char_list(c), "para": para_list(c)}
    return styles


def parse_page(store):
    c = store.stream(S_PAGE)
    page = {"first_number": c.u32()}
    for key in ("header_distance", "footer_distance", "left", "right", "top", "bottom"):
        page[key] = c.u32()
    for key in ("header", "footer"):
        has, first = c.u8(), c.u8()
        c.take(3)
        if not has:
            page[key] = None
            continue
        para, char = para_list(c), char_list(c)
        part = rich_text(store, c.p - store.base)
        # skip the inline rich-text root that we have just read
        c.expect(U_RICHTEXT)
        while c.u32() != U_RT_TEXT:
            c.u32()
        parse_text(c)
        part.update(para=para, char=char, hide_on_first=bool(first))
        page[key] = part
    c.u32()  # 0x100000FD or 0x1000010E
    page["width"], page["height"] = c.u32(), c.u32()
    page["landscape"] = c.u8()
    return page


def parse_word(store, depth=0):
    text = parse_text(store.stream(S_TEXT))
    markup = parse_markup(store, store.streams[S_LAYOUT]) if S_LAYOUT in store.streams else None
    doc = {"text": text, "paragraphs": build_paragraphs(text, markup, store, depth)}
    for key, fn in (("styles", parse_styles), ("page", parse_page)):
        try:
            doc[key] = fn(store)
        except (FormatError, struct.error) as e:
            doc[key] = None
            doc.setdefault("warnings", []).append("%s not read: %s" % (key, e))
    return doc


# ---------------------------------------------------------------- Sketch

def parse_paint(c):
    """Bitmap in the same layout as one image of an MBM file."""
    start = c.p
    length, data_off, w, h = c.u32(), c.u32(), c.u32(), c.u32()
    c.u32(), c.u32()  # size in twips
    bpp, colour, _palette, packing = c.u32(), c.u32(), c.u32(), c.u32()
    if not (0 < w <= 4096 and 0 < h <= 4096) or bpp not in (1, 2, 4, 8, 12, 16, 24):
        raise FormatError("unsupported bitmap %dx%d, %d bits" % (w, h, bpp))
    c.p = start + data_off
    raw = c.take(length - data_off)
    stride = (w * bpp + 31) // 32 * 4
    need = stride * h
    if packing == 0:
        data = raw
    elif packing in (1, 3, 4):
        unit = {1: 1, 3: 2, 4: 3}[packing]
        data, i = bytearray(), 0
        while i < len(raw) and len(data) < need:
            m = raw[i]
            i += 1
            if m < 128:
                data += raw[i:i + unit] * (m + 1)
                i += unit
            else:
                n = (256 - m) * unit
                data += raw[i:i + n]
                i += n
    elif packing == 2:
        data = bytearray()
        for (word,) in struct.iter_unpack("<H", raw[:len(raw) & ~1]):
            data += struct.pack("<H", word & 0xFFF) * ((word >> 12) + 1)
    else:
        raise FormatError("unknown bitmap compression %d" % packing)
    if len(data) < need:
        raise FormatError("bitmap data short: %d of %d bytes" % (len(data), need))
    rows = []
    for y in range(h):
        line = bytes(data[y * stride:(y + 1) * stride])
        row = bytearray()
        for x in range(w):
            if bpp <= 8:
                v = line[x * bpp // 8] >> (x * bpp % 8) & ((1 << bpp) - 1)
                if not colour or bpp < 4:
                    g = v * 255 // ((1 << bpp) - 1)
                    row += bytes((g, g, g))
                elif bpp == 4:
                    row += bytes.fromhex(PALETTE16[v])
                else:
                    row += PALETTE256[v]
            elif bpp == 12:
                v = line[2 * x] | line[2 * x + 1] << 8
                row += bytes(((v >> 8 & 15) * 17, (v >> 4 & 15) * 17, (v & 15) * 17))
            elif bpp == 16:
                v = line[2 * x] | line[2 * x + 1] << 8
                row += bytes(((v >> 11) * 255 // 31, (v >> 5 & 63) * 255 // 63, (v & 31) * 255 // 31))
            else:
                row += line[3 * x:3 * x + 3][::-1]
        rows.append(bytes(row))
    return {"width": w, "height": h, "bpp": bpp, "colour": bool(colour), "rgb_rows": rows}


# EPOC 4-bit and 8-bit palettes as in OpoLua core/src/mbm.lua, MIT licence,
# Copyright (c) 2021-2026 Jason Morley, Tom Sutcliffe (MIT; notice in NOTICE.md).
# psiconv has 4-bit entries 6 and 7 the other way round.  Neither order has been
# checked on a colour machine.
PALETTE16 = ["000000", "555555", "800000", "808000", "008000", "ff0000", "ffff00", "00ff00",
             "ff00ff", "0000ff", "00ffff", "800080", "000080", "008080", "aaaaaa", "ffffff"]


def _palette256():
    """EPOC 256-colour palette: a 6x6x6 cube split around 40 extra shades."""
    def cube(i):
        return bytes(((i % 6) * 51, (i // 6 % 6) * 51, (i // 36) * 51))
    steps = (0x11, 0x22, 0x44, 0x55, 0x77)
    upper = (0x88, 0xAA, 0xBB, 0xDD, 0xEE)
    extra = ([(v, v, v) for v in steps] + [(v, 0, 0) for v in steps] +
             [(0, v, 0) for v in steps] + [(0, 0, v) for v in steps] +
             [(0, 0, v) for v in upper] + [(0, v, 0) for v in upper] +
             [(v, 0, 0) for v in upper] + [(v, v, v) for v in upper])
    return [cube(i) for i in range(108)] + [bytes(t) for t in extra] + [cube(i) for i in range(108, 216)]


PALETTE256 = _palette256()


def parse_sketch(store):
    c = store.stream(S_SKETCH)
    names = ("width", "height", "picture_x", "picture_y", "crop_x", "crop_y", "crop_width", "crop_height")
    sk = {k: c.u16() for k in names}
    c.u16()
    sk["bitmap"] = parse_paint(c)
    sk["scale_x"], sk["scale_y"] = c.u16(), c.u16()
    sk["cut_left"], sk["cut_right"], sk["cut_top"], sk["cut_bottom"] = c.u32(), c.u32(), c.u32(), c.u32()
    return sk


# ---------------------------------------------------------------- Record

def parse_record(store):
    c = store.stream(S_SOUND)
    rec = {"samples": c.u32(), "compressor": c.u32(), "repeats": c.u16(),
           "volume": c.u16(), "silence_us": c.u32()}
    rec["data"] = c.take(c.u32())
    rec["rate"] = 8000
    return rec


# ---------------------------------------------------------------- Agenda

def agenda_rich_text(stream):
    """The external text stream of an Agenda entry (bytes) -> rich text dict.
    The first u32 is the offset of the rich-text root inside the stream."""
    if len(stream) < 8:
        raise FormatError("text stream too short")
    store = Store.__new__(Store)
    store.data, store.base, store.streams = bytes(stream), 0, {}
    return rich_text(store, struct.unpack_from("<I", stream)[0])


def walk_objects(paragraphs):
    """Yield every embedded object, outermost first."""
    for p in paragraphs:
        for r in p["runs"]:
            o = r.get("object")
            if o:
                yield o
                inner = o.get("content") or {}
                yield from walk_objects(inner.get("paragraphs", []))
