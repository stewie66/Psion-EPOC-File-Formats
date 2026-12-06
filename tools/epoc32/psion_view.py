#!/usr/bin/env python3
"""View, print or save as PDF the objects embedded in a Series 5 Agenda file.
Also accepts a standalone Word, Sheet, Sketch or Record file.

    python3 psion_view.py INPUT [-o OUTDIR] [--pdf]

Writes one HTML page per document (print it from any browser), a .wav for each
recording, and with --pdf a PDF as well (needs: pip install weasyprint).
Anything that cannot be decoded is reported on stderr and shown in the page.
"""
import argparse, base64, datetime as dt, html, io, os, struct, sys, zlib
import psion_objects as po

TW = 20.0  # twips per point
BAND_WIDTH, ROW_HEAD = 440, 24  # points
SCREEN_FONTS = {0: "sans-serif", 1: "sans-serif", 2: "monospace", 3: "serif"}
ALIGN = {0: "left", 1: "center", 2: "right", 3: "justify"}


def warn(msg):
    print("warning:", msg, file=sys.stderr)


# ---------------------------------------------------------------- media

def png(bitmap):
    def chunk(tag, data):
        return struct.pack(">I", len(data)) + tag + data + struct.pack(">I", zlib.crc32(tag + data))
    raw = b"".join(b"\0" + row for row in bitmap["rgb_rows"])
    return (b"\x89PNG\r\n\x1a\n" +
            chunk(b"IHDR", struct.pack(">IIBBBBB", bitmap["width"], bitmap["height"], 8, 2, 0, 0, 0)) +
            chunk(b"IDAT", zlib.compress(raw, 9)) + chunk(b"IEND", b""))


def alaw(byte):
    """G.711 A-law byte -> signed 16-bit sample."""
    byte ^= 0x55
    exponent, mantissa = byte >> 4 & 7, byte & 15
    value = (mantissa << 4) + 8
    if exponent:
        value = (value + 0x100) << (exponent - 1)
    return value if byte & 0x80 else -value


ALAW = [struct.pack("<h", alaw(i)) for i in range(256)]


def wav(rec):
    if rec["compressor"]:
        raise po.FormatError("compressed sound (0x%08X) is not decoded" % rec["compressor"])
    pcm = b"".join(map(ALAW.__getitem__, rec["data"]))
    rate = rec["rate"]
    return (b"RIFF" + struct.pack("<I", 36 + len(pcm)) + b"WAVEfmt " +
            struct.pack("<IHHIIHH", 16, 1, 1, rate, rate * 2, 2, 16) +
            b"data" + struct.pack("<I", len(pcm)) + pcm)


def data_uri(mime, data):
    return "data:%s;base64,%s" % (mime, base64.b64encode(data).decode())


# ---------------------------------------------------------------- text

def css_char(c):
    out = []
    font = c.get("font")
    if font:
        name = "".join(ch for ch in font["name"] if ch.isalnum() or ch in " -")
        out.append("font-family:'%s',%s" % (name, SCREEN_FONTS.get(font["screen"], "serif")))
    if c.get("size"):
        out.append("font-size:%gpt" % (c["size"] / TW))
    if c.get("bold"):
        out.append("font-weight:bold")
    if c.get("italic"):
        out.append("font-style:italic")
    deco = [d for k, d in (("underline", "underline"), ("strike", "line-through")) if c.get(k)]
    if deco:
        out.append("text-decoration:" + " ".join(deco))
    if c.get("colour"):
        out.append("color:" + c["colour"])
    if c.get("script"):
        out.append("vertical-align:%s;font-size:smaller" % ("super" if c["script"] == 1 else "sub"))
    return ";".join(out)


def css_para(p):
    out = []
    left = p.get("indent_left", 0)
    for key, prop in (("indent_left", "margin-left"), ("indent_right", "margin-right"),
                      ("indent_first", "text-indent"), ("space_before", "margin-top"),
                      ("space_after", "margin-bottom")):
        if key in p:
            out.append("%s:%gpt" % (prop, p[key] / TW))
    if p.get("bullet") and p["bullet"]["hanging"] and p.get("indent_first", 0) < 0:
        out.append("margin-left:%gpt" % (left / TW))
    if p.get("align") in ALIGN:
        out.append("text-align:" + ALIGN[p["align"]])
    if p.get("new_page"):
        out.append("break-before:page")
    if p.get("keep_together"):
        out.append("break-inside:avoid")
    if p.get("keep_with_next"):
        out.append("break-after:avoid")
    if p.get("background", "#ffffff") != "#ffffff":
        out.append("background:" + p["background"])
    for side in ("top", "bottom", "left", "right"):
        b = p.get("border_" + side)
        if b and b["style"]:
            kind = {1: "solid", 2: "double", 3: "dotted"}.get(b["style"], "dashed")
            out.append("border-%s:%gpt %s %s" % (side, max(b["width"] / TW, 0.5), kind, b["colour"]))
    return ";".join(out)


def text_html(s):
    out = html.escape(s.replace("\x0e", ""))
    for code, rep in (("\x07", "<br>"), ("\x08", '<span style="break-after:page"></span>'),
                      ("\x09", "\t"), ("\x0a", "\t"), ("\x0b", "‑"), ("\x0c", "­"),
                      ("\x0f", " "), ("\x10", " "), ("\x06", "")):
        out = out.replace(code, rep)
    return "".join(ch for ch in out if ch >= " " or ch == "\t")


class Renderer:
    def __init__(self, outdir, stem):
        self.outdir, self.stem, self.sounds = outdir, stem, 0

    def paragraphs(self, paragraphs, styles=None, base=None):
        out = []
        for p in paragraphs:
            para, char = {}, {}
            for layer in ((styles or {}).get(0), (styles or {}).get(p.get("style")), base):
                if layer:
                    para.update(layer.get("para", {}))
                    char.update(layer.get("char", {}))
            para.update(p["para"])
            parts = []
            bullet = para.get("bullet")
            if bullet:
                mark = bytes([bullet["char"]]).decode("cp1252", "replace")
                parts.append('<span class="bullet">%s </span>' % html.escape("•" if mark < " " else mark))
            for r in p["runs"]:
                css = css_char(dict(char, **r["char"]))
                if r.get("object"):
                    parts.append(self.embedded(r["object"]))
                elif r["text"]:
                    parts.append('<span style="%s">%s</span>' % (html.escape(css), text_html(r["text"])))
            out.append('<div class="p" style="%s">%s</div>' %
                       (html.escape(css_char(char) + ";" + css_para(para)), "".join(parts) or "<br>"))
        return "".join(out)

    def embedded(self, o):
        title = "Embedded %s object" % (o.get("name") or o.get("kind") or "unknown")
        if "error" in o:
            warn("%s at offset %d: %s" % (title, o["offset"], o["error"]))
            body = '<div class="error">Cannot display: %s</div>' % html.escape(o["error"])
        else:
            body = self.document(o["kind"], o["content"], o)
        return '<div class="object"><div class="caption">%s</div>%s</div>' % (html.escape(title), body)

    def document(self, kind, d, o=None):
        for w in d.get("warnings", []):
            warn(w)
        if kind == "word":
            return self.word(d)
        if kind == "sketch":
            return self.sketch(d, o)
        if kind == "record":
            return self.record(d)
        if kind == "sheet":
            return self.sheet(d)
        return '<div class="error">No viewer for %s</div>' % html.escape(kind)

    def word(self, d):
        page, out = d.get("page"), []
        for key in ("header", "body", "footer"):
            if key == "body":
                out.append(self.paragraphs(d["paragraphs"], d.get("styles")))
            elif page and page.get(key) and page[key]["text"].strip("\x06 \t"):
                part = page[key]
                out.append('<div class="%s">%s</div>' %
                           (key, self.paragraphs(part["paragraphs"], d.get("styles"), part)))
        return "".join(out)

    def sketch(self, d, o):
        bm = d["bitmap"]
        # 12 twips (0.6 pt) per pixel matches the sizes Agenda stored for test objects
        sx, sy = (d.get("scale_x") or 1000) / 1000, (d.get("scale_y") or 1000) / 1000
        if o is None:
            sx = sy = 1
        return ('<img alt="sketch" src="%s" style="width:%gpt;height:%gpt;max-width:100%%;'
                'object-fit:contain;image-rendering:pixelated">' %
                (data_uri("image/png", png(bm)), bm["width"] * 0.6 * sx, bm["height"] * 0.6 * sy))

    def record(self, d):
        seconds = d["samples"] / d["rate"]
        note = "Sound recording, %.1f seconds" % seconds
        try:
            data = wav(d)
        except po.FormatError as e:
            warn(str(e))
            return '<div class="error">%s (%s)</div>' % (note, html.escape(str(e)))
        self.sounds += 1
        name = "%s_sound%d.wav" % (self.stem, self.sounds)
        with open(os.path.join(self.outdir, name), "wb") as f:
            f.write(data)
        return '<div>%s: <a href="%s">%s</a></div><audio controls src="%s"></audio>' % (
            note, html.escape(name), html.escape(name), data_uri("audio/wav", data))

    def sheet(self, d):
        cells = {(c["row"], c["column"]): c for c in d["cells"]}
        used = [k for k, c in cells.items() if c["type"] != "blank"]
        note = ""
        if d["charts"]:
            note = '<div class="error">This sheet has %d chart(s), which are not displayed.</div>' % d["charts"]
            warn("sheet has %d chart(s): not displayed" % d["charts"])
        if not used:
            return note + "<div>(empty sheet)</div>"
        rows = range(max(r for r, _ in used) + 1)
        cols = range(max(c for _, c in used) + 1)
        if len(rows) * len(cols) > 200000:
            raise po.FormatError("sheet too large to draw")
        g = d["grid"]
        widths = [g["column_sizes"].get(c, g["default_column_size"]) / TW for c in cols]
        # print-friendly: split wide sheets into column bands that fit a page
        bands, band, total = [], [], 0
        for c in cols:
            if band and total + widths[c] > BAND_WIDTH:
                bands.append(band)
                band, total = [], 0
            band.append(c)
            total += widths[c]
        bands.append(band)
        return note + "".join(self.table(d, cells, rows, band, widths) for band in bands)

    def table(self, d, cells, rows, cols, widths):
        out = ['<table style="width:%gpt"><colgroup><col style="width:%gpt">' %
               (sum(widths[c] for c in cols) + ROW_HEAD, ROW_HEAD)]
        out += ['<col style="width:%gpt">' % widths[c] for c in cols]
        out.append("</colgroup><thead><tr><th></th>%s</tr></thead>" %
                   "".join("<th>%s</th>" % column_name(c) for c in cols))
        for r in rows:
            out.append("<tr><th>%d</th>" % (r + 1))
            for c in cols:
                cell = cells.get((r, c))
                layout = {"para": {}, "char": {}, "format": 0, "decimals": 2}
                for layer in (d["default"], d["columns"].get(c), d["rows"].get(r),
                              cell and cell.get("layout")):
                    for k, v in (layer or {}).items():
                        layout[k] = dict(layout[k], **v) if isinstance(v, dict) else v
                value, css = "", css_char(layout["char"])
                if cell and cell["type"] != "blank":
                    value = format_value(cell, layout["format"], layout["decimals"], d["show_zeros"])
                    if cell["type"] != "string":
                        css += ";text-align:right"
                    else:
                        # like the Psion, let text run into an empty neighbour
                        right = cells.get((r, c + 1))
                        if not right or right["type"] == "blank":
                            css += ";overflow:visible"
                if layout["para"].get("align") in (1, 2):
                    css += ";text-align:" + ALIGN[layout["para"]["align"]]
                out.append('<td style="%s">%s</td>' % (html.escape(css), html.escape(value)))
            out.append("</tr>")
        out.append("</table>")
        return "".join(out)


def column_name(i):
    name = ""
    i += 1
    while i:
        i, rem = divmod(i - 1, 26)
        name = chr(65 + rem) + name
    return name


DATE_FORMATS = {0x10: "{d}/{m:02}", 0x12: "{m}/{d:02}", 0x14: "{d:02}/{m:02}/{yy}",
                0x16: "{m:02}/{d:02}/{yy}", 0x18: "{yy}/{m:02}/{d:02}", 0x1A: "{d} {mon}",
                0x1C: "{d} {mon} {yy}", 0x1E: "{d:02} {mon} {y}", 0x20: "{mon}", 0x22: "{month}",
                0x24: "{mon} {yy}", 0x26: "{month} {yy}", 0x28: "{month} {d}, {y}",
                0x2A: "{d:02}.{m:02}.{y} {t12}", 0x2C: "{d:02}.{m:02}.{y} {t24}",
                0x2E: "{m:02}.{d:02}.{y} {t12}", 0x30: "{m:02}.{d:02}.{y} {t24}",
                0x32: "{y}.{m:02}.{d:02} {t12}", 0x34: "{y}.{m:02}.{d:02} {t24}",
                0x36: "{t12}", 0x38: "{t12s}", 0x3A: "{t24}", 0x3C: "{t24s}"}


def format_value(cell, fmt, places, show_zeros):
    v = cell["value"]
    if cell["type"] in ("string", "error"):
        return v
    if cell["type"] == "boolean" or fmt == 0x0C:
        return "TRUE" if v else "FALSE"
    if v == 0 and not show_zeros:
        return ""
    places = min(places, 15)
    try:
        if fmt == 0x02:
            return "%.*f" % (places, v)
        if fmt == 0x04:
            return "%.*E" % (places, v)
        if fmt == 0x06:   # the currency symbol is a machine setting, not stored
            return "{:,.{p}f}".format(v, p=places)
        if fmt == 0x08:
            return "%.*f%%" % (places, v * 100)
        if fmt == 0x0A:
            return "{:,.{p}f}".format(v, p=places)
        if fmt in DATE_FORMATS:
            t = dt.datetime(1899, 12, 30) + dt.timedelta(days=v)
            h = t.hour % 12 or 12
            ap = "am" if t.hour < 12 else "pm"
            return DATE_FORMATS[fmt].format(
                d=t.day, m=t.month, y=t.year, yy="%02d" % (t.year % 100), mon=t.strftime("%b"),
                month=t.strftime("%B"), t12="%d:%02d %s" % (h, t.minute, ap),
                t12s="%d:%02d:%02d %s" % (h, t.minute, t.second, ap),
                t24=t.strftime("%H:%M"), t24s=t.strftime("%H:%M:%S"))
        return "%.11g" % v
    except (OverflowError, ValueError):
        return str(v)


# ---------------------------------------------------------------- pages

CSS = """body{font-family:serif;font-size:10pt}
.p{white-space:pre-wrap;tab-size:6;margin:0;overflow-wrap:break-word}
.object{border:0.5pt solid #999;padding:4pt;margin:4pt 0;white-space:normal;text-indent:0}
.caption{font:8pt sans-serif;color:#666}
.header{border-bottom:0.5pt solid #999;margin-bottom:8pt}.footer{border-top:0.5pt solid #999;margin-top:8pt}
.error{font:9pt sans-serif;color:#900}
table{border-collapse:collapse;table-layout:fixed;font-family:sans-serif;margin-bottom:12pt}
td,th{border:0.5pt solid #bbb;padding:1pt 3pt;overflow:hidden;white-space:pre}
th{background:#eee;font-weight:normal;font-size:8pt}
@media print{audio{display:none}}"""


def page_html(title, body, page=None):
    rule = "@page{size:A4;margin:18mm}"
    if page and page.get("width"):
        rule = "@page{size:%gpt %gpt;margin:%gpt %gpt %gpt %gpt}" % tuple(
            page[k] / TW for k in ("width", "height", "top", "right", "bottom", "left"))
        if page.get("landscape"):
            rule = rule.replace("size:%gpt %gpt" % (page["width"] / TW, page["height"] / TW),
                                "size:%gpt %gpt" % (max(page["width"], page["height"]) / TW,
                                                    min(page["width"], page["height"]) / TW))
    return ('<!DOCTYPE html><html><head><meta charset="utf-8"><title>%s</title><style>%s%s</style>'
            "</head><body>%s</body></html>" % (html.escape(title), rule, CSS, body))


def save(outdir, stem, text, pdf):
    path = os.path.join(outdir, stem + ".html")
    with open(path, "w", encoding="utf-8") as f:
        f.write(text)
    print(path)
    if pdf:
        from weasyprint import HTML
        HTML(string=text, base_url=outdir).write_pdf(path[:-5] + ".pdf")
        print(path[:-5] + ".pdf")


def agenda_entries(path):
    import psion_agenda as pa
    store, data = pa.load(path)
    for message in data["problems"]:
        print("warning: " + message, file=sys.stderr)
    for cluster in data["clusters"]:
        for e in cluster[2]:
            if "textStream" in e:
                yield e, store.stream(e["textStream"])


def main():
    ap = argparse.ArgumentParser(description=__doc__.split("\n")[0])
    ap.add_argument("input")
    ap.add_argument("-o", "--out", default="psion_out")
    ap.add_argument("--pdf", action="store_true", help="also write PDF (needs weasyprint)")
    a = ap.parse_args()
    if a.pdf:
        try:
            import weasyprint  # noqa: F401
        except ImportError:
            sys.exit("--pdf needs weasyprint: pip install weasyprint")
    os.makedirs(a.out, exist_ok=True)
    with open(a.input, "rb") as f:
        raw = f.read()
    failed = 0
    if raw[:4] == struct.pack("<I", po.UID_DIRECT):
        stem = os.path.splitext(os.path.basename(a.input))[0]
        try:
            kind, store = po.load_file(raw)
            d = po.parse_document(kind, store)
            body = Renderer(a.out, stem).document(kind, d)
        except (po.FormatError, struct.error, IndexError) as ex:
            sys.exit("cannot display %s: %s" % (a.input, ex))
        failed += sum("error" in o for o in po.walk_objects(d.get("paragraphs", [])))
        save(a.out, stem, page_html(stem, body, d.get("page")), a.pdf)
    else:
        found = 0
        for e, stream in agenda_entries(a.input):
            stem = "entry_%d" % e["uid"]
            try:
                rich = po.agenda_rich_text(stream)
                objects = list(po.walk_objects(rich["paragraphs"]))
                if not objects:
                    continue
                found += 1
                when = e.get("start") or e.get("due") or ""
                if isinstance(when, tuple):
                    when = "%s %s" % when
                body = "<h3>%s</h3>%s" % (html.escape(str(when)),
                                          Renderer(a.out, stem).paragraphs(rich["paragraphs"]))
                save(a.out, stem, page_html(stem, body), a.pdf)
                failed += sum("error" in o for o in objects)
            except (po.FormatError, struct.error, KeyError, ValueError) as ex:
                failed += 1
                warn("entry uid %s: %s" % (e.get("uid"), ex))
        print("%d entries with embedded objects" % found)
    sys.exit(1 if failed else 0)


if __name__ == "__main__":
    main()
