#!/usr/bin/env python3
"""Reference reader and writer for Psion Series 3a / 3c / 3mx / Siena Agenda files.

    psion3_agenda.py dump FILE                        print the file as JSON
    psion3_agenda.py records FILE                     print the raw records
    psion3_agenda.py occurrences FILE FROM TO         list events between two dates
    psion3_agenda.py memos FILE OUT.html              memos as a printable web page
    psion3_agenda.py add TEMPLATE ENTRIES.json OUT    append entries to a copy of TEMPLATE
    psion3_agenda.py delete FILE OFFSET OUT           delete one entry (offset from dump)

Specification: docs/epoc16/agenda.md. Python 3 standard library only.
"""
import datetime as dt
import html
import json
import struct
import sys

from sibo_dbf import AGENDA_3A, Dbf, FormatError, subrecords

ENCODING = "cp850"
EPOCH = dt.date(1970, 1, 1)
FIRST_DATE, LAST_DATE = dt.date(1980, 1, 1), dt.date(2049, 12, 31)
NONE_WORD = 0xFFFF
NO_POSITION = 0xFFFFFFFF

TIMED, UNTIMED, ANNIVERSARY, TODO, REPEAT = 1, 2, 3, 4, 5
ENTRY_CODES_REC, TODO_LIST, MEMO_STYLES, TODO_ORDER, VIEWS, PREFS, PRINTING = 8, 9, 10, 11, 12, 13, 14
KIND = {TIMED: "timed", UNTIMED: "untimed", ANNIVERSARY: "anniversary", TODO: "todo"}

SINGLE, PENDING, YEAR_VIEW, NO_ALARM, NO_MEMO = 1, 2, 4, 8, 16
BOLD, UNDERLINE, ITALIC = 0x01, 0x02, 0x20
SOUNDS = {1: "rings", 2: "chimes", 16: "silent"}
REPEAT_TYPES = ["daily", "weekly", "monthly-by-date", "monthly-by-day", "yearly"]
DATE_DISPLAY = ["auto", "date", "days-to-go", "none"]
WEEKDAYS = ["mon", "tue", "wed", "thu", "fri", "sat", "sun"]
ORDINALS = ["first", "second", "third", "fourth", "last"]

MAX_TEXT = 254  # the longest a Series 3a lets you type; 255 does not display
MEMO_SETTINGS = bytes.fromhex("00001922000008010200")  # as written by a Series 3a


def day_to_date(day):
    return None if day == NONE_WORD else EPOCH + dt.timedelta(days=day)


def date_to_day(date):
    if date is None:
        return NONE_WORD
    if not FIRST_DATE <= date <= LAST_DATE:
        raise ValueError(f"{date} is outside 1980-2049")
    return (date - EPOCH).days


def iso(date):
    return None if date is None else date.isoformat()


def hhmm(minutes):
    return None if minutes == NONE_WORD else f"{minutes // 60:02d}:{minutes % 60:02d}"


def minutes_of(text):
    h, m = (int(x) for x in text.split(":"))
    if not (0 <= h < 24 and 0 <= m < 60):
        raise ValueError(f"bad time {text!r}")
    return h * 60 + m


class Reader:
    """Bounds-checked cursor over one record."""

    def __init__(self, data):
        self.d, self.p = data, 0

    def take(self, n):
        if self.p + n > len(self.d):
            raise FormatError(f"record too short: wanted {n} bytes at {self.p} of {len(self.d)}")
        out = self.d[self.p:self.p + n]
        self.p += n
        return out

    def byte(self):
        return self.take(1)[0]

    def word(self):
        return struct.unpack("<H", self.take(2))[0]

    def sword(self):
        return struct.unpack("<h", self.take(2))[0]

    def long(self):
        return struct.unpack("<I", self.take(4))[0]

    def qstr(self):
        return self.take(self.byte())

    def rest(self):
        return self.take(len(self.d) - self.p)


# ---------------------------------------------------------------- reading

def decode_sound(field):
    n = field[0]
    name = field[1:1 + n]
    if n == 1 and name[0] in SOUNDS:
        return SOUNDS[name[0]]
    return name.decode(ENCODING)


def decode_alarm(r, event_date):
    before = r.word()
    sound = decode_sound(r.take(9))
    at = None
    if event_date is not None:
        at = dt.datetime.combine(event_date, dt.time(23, 59)) - dt.timedelta(minutes=before)
        at = at.isoformat(timespec="minutes")
    return {"minutes_before_2359": before, "days_before": before // 1440,
            "time": hhmm(1439 - before % 1440), "at": at, "sound": sound}


def decode_memo(r):
    length = r.word()
    body = r.take(length)
    m = Reader(body)
    w, size_d = m.word(), m.word()
    size_abc, kind = w & 0x0FFF, w >> 12
    if kind not in (4, 12) or 4 + size_abc + size_d != length:
        raise FormatError(f"unrecognised memo header (type {kind}, sizes {size_abc}+{size_d}, length {length})")
    encrypted = kind == 12
    m.take(10)  # Word settings
    if encrypted:
        m.take(18)  # password check value
    text = m.take(size_abc - 10 - (18 if encrypted else 0))
    runs, d = [], m.take(size_d)
    if len(d) % 6:
        raise FormatError("memo style data is not a multiple of 6 bytes")
    for i in range(0, len(d), 6):
        n = struct.unpack_from("<H", d, i)[0]
        runs.append({"length": n, "style": d[i + 2:i + 4].decode("latin-1"),
                     "emphasis": d[i + 4:i + 6].decode("latin-1")})
    memo = {"encrypted": encrypted, "text": None, "runs": runs, "raw": body.hex()}
    if not encrypted:
        memo["text"] = word_to_text(text)
    return memo


def word_to_text(raw):
    """Psion Word text to ordinary text: 0 ends a paragraph, plus three special characters."""
    table = {0: "\n", 7: "‑", 14: "­", 15: " "}
    return "".join(table.get(b) or bytes([b]).decode(ENCODING) for b in raw)


def text_to_word(text):
    special = {"\n": 0, "‑": 7, "­": 14, " ": 15}
    text = text.replace("\r\n", "\n")
    return b"".join(bytes([special[c]]) if c in special else c.encode(ENCODING, "replace") for c in text)


def decode_entry(rec):
    r = Reader(rec.data)
    kind = KIND[rec.type]
    day, time = r.word(), r.word()
    attr, code = r.byte(), r.byte()
    e = {"offset": rec.offset, "type": kind}
    if rec.type == TIMED:
        e.update(date=iso(day_to_date(day)), start=hhmm(time), duration_minutes=r.word())
    elif rec.type == UNTIMED:
        e.update(date=iso(day_to_date(day)), display_time=hhmm(time))
    elif rec.type == ANNIVERSARY:
        year, flags = r.sword(), r.byte()
        e.update(date=iso(day_to_date(day)), display_time=hhmm(time), start_year=year or None,
                 show_start_year=bool(flags & 1), show_years=bool(flags & 2))
    else:
        due, list_code, b, position = r.word(), r.byte(), r.byte(), r.long()
        pending = bool(attr & PENDING)
        e.update(due=iso(day_to_date(due)), display_time=hhmm(time), list=list_code,
                 priority=(b & 15) + 1, date_display=DATE_DISPLAY[b >> 4] if b >> 4 < 4 else b >> 4,
                 position=None if position == NO_POSITION else position)
        e["show_from" if pending else "crossed_out_on"] = iso(day_to_date(day))
    style = r.byte()
    e.update(text=r.qstr().decode(ENCODING), crossed_out=not attr & PENDING,
             year_view=bool(attr & YEAR_VIEW), symbol=bytes([code]).decode(ENCODING) if code else None,
             style={"bold": bool(style & BOLD), "italic": bool(style & ITALIC),
                    "underline": bool(style & UNDERLINE)},
             attributes=attr, style_byte=style, repeating=not attr & SINGLE)
    # An anniversary's stored date is in 1980, so it has no single alarm date.
    event = {TODO: lambda: day_to_date(due), ANNIVERSARY: lambda: None}.get(
        rec.type, lambda: day_to_date(day))()
    e["alarm"] = None if attr & NO_ALARM else decode_alarm(r, event)
    e["memo"] = None if attr & NO_MEMO else decode_memo(r)
    if r.p != len(rec.data):
        e["unknown_trailing"] = r.rest().hex()
    return e


def mask_bits(mask, count):
    return [i for i in range(count) if mask >> i & 1]


def decode_repeat(rec):
    r = Reader(rec.data)
    b0, b1, end, etype = r.byte(), r.byte(), r.word(), r.byte()
    kind = b0 & 7
    if kind >= len(REPEAT_TYPES):
        raise FormatError(f"unknown repeat type {kind}")
    rep = {"frequency": REPEAT_TYPES[kind], "interval": b1 + 1, "until": iso(day_to_date(end)),
           "next_only": bool(b0 & 8), "entry_type": etype}
    if kind == 1:
        days, first = r.byte(), r.byte()
        rep.update(weekdays=[WEEKDAYS[i] for i in mask_bits(days, 7)], week_starts=WEEKDAYS[first % 7])
    elif kind == 2:
        rep["month_days"] = [i + 1 for i in mask_bits(r.long(), 31)]
    elif kind == 3:
        masks = r.take(5)
        rep["month_weekdays"] = [[ORDINALS[n], WEEKDAYS[i]] for n, m in enumerate(masks)
                                 for i in mask_bits(m, 7)]
    position = r.long()
    exceptions = []
    while r.p + 2 <= len(rec.data):
        exceptions.append(iso(day_to_date(r.word())))
    if r.p != len(rec.data):
        raise FormatError("odd byte at end of repeat record")
    rep["exceptions"] = [x for x in exceptions if x]
    return position, rep


def decode_todo_list(rec):
    d = rec.data
    if len(d) < 42 or d[0] != 0xFF:
        raise FormatError("bad to-do list definition")
    flags, options = d[20], d[21]
    return {"offset": rec.offset, "code": d[1], "name": d[2:19].split(b"\0")[0].decode(ENCODING),
            "sort": {0: "date", 1: "priority", 2: "manual"}.get(flags >> 4 & 3, "unknown"),
            "max_priority_elsewhere": flags & 15, "show_crossed_out": bool(flags & 0x40),
            "numbered_priorities": bool(options & 1), "show_in_other_views": bool(options & 2),
            "dated_by_default": bool(options & 4), "default_symbol": chr(d[25]),
            "raw": d.hex()}


def decode_entry_codes(rec):
    """Entry codes: a version byte, then symbol, class and description, with no subrecord framing."""
    r = Reader(rec.data)
    if r.byte() != 0:
        raise FormatError("unknown entry code version")
    out = []
    while r.p < len(rec.data):
        symbol, b = r.byte(), r.byte()
        out.append({"symbol": bytes([symbol]).decode(ENCODING),
                    "class": {0: "default", 1: "open", 2: "restricted", 3: "private"}.get(b >> 4, b >> 4),
                    "description": r.take(b & 15).decode(ENCODING)})
    return out


def decode_memo_styles(rec):
    """The memo style record: Word style (80-byte) and emphasis (28-byte) definitions."""
    r = Reader(rec.data)
    sizes = r.word(), r.word()
    out = {}
    for group, total, width in (("styles", sizes[0], 80), ("emphases", sizes[1], 28)):
        block = r.take(total)
        if total % width:
            raise FormatError(f"{group} block is not a multiple of {width} bytes")
        items = {}
        for i in range(0, total, width):
            d = block[i:i + width]
            bits = d[22]
            items[d[:2].decode("latin-1")] = {
                "name": d[2:18].split(b"\0")[0].decode(ENCODING),
                "underline": bool(bits & 1), "bold": bool(bits & 2), "italic": bool(bits & 4),
                "superscript": bool(bits & 8), "subscript": bool(bits & 16),
                "size_points": struct.unpack_from("<H", d, 24)[0] / 20}
        out[group] = items
    return out


def memos_to_html(doc):
    """All unencrypted memos as one printable HTML page (print it, or save it as PDF)."""
    styles = doc.get("memo_styles") or {"styles": {}, "emphases": {}}
    parts = ["<!DOCTYPE html><meta charset='utf-8'><title>Agenda memos</title>",
             "<style>body{font-family:serif;max-width:42em;margin:2em auto}"
             "article{break-inside:avoid;margin-bottom:2em}"
             "p{margin:0;min-height:1.2em;white-space:pre-wrap}</style>"]
    for e in doc["entries"]:
        memo = e.get("memo")
        if not memo:
            continue
        when = e.get("date") or e.get("due") or "undated"
        parts.append(f"<article><h2>{html.escape(e['text'])}</h2><small>{when}</small>")
        if memo["encrypted"]:
            parts.append("<p><em>This memo is password protected.</em></p></article>")
            continue
        text, pos, para = memo["text"], 0, []
        runs = memo["runs"] or [{"length": len(text) + 1, "emphasis": "NN"}]
        for run in runs:
            chunk = text[pos:pos + run["length"]]
            pos += run["length"]
            emphasis = styles["emphases"].get(run.get("emphasis"), {})
            tags = [t for flag, t in (("bold", "b"), ("italic", "i"), ("underline", "u"),
                                      ("superscript", "sup"), ("subscript", "sub")) if emphasis.get(flag)]
            for n, piece in enumerate(chunk.split("\n")):
                if n:
                    parts.append("<p>" + "".join(para) + "</p>")
                    para = []
                open_tags = "".join(f"<{t}>" for t in tags)
                close_tags = "".join(f"</{t}>" for t in reversed(tags))
                para.append(open_tags + html.escape(piece) + close_tags)
        parts.append("<p>" + "".join(para) + "</p></article>")
    return "\n".join(parts) + "\n"


def read(raw):
    """Decode a whole Series 3a-family Agenda file. Problems are listed in `warnings`."""
    dbf = Dbf(raw)
    if dbf.signature != AGENDA_3A:
        raise FormatError("original Series 3 file; use psion3_original.py")
    out = {"format": "series3a-agenda", "created_version": f"0x{dbf.created_version:04x}",
           "lists": [], "list_order": [], "memo_styles": None, "entry_symbols": [], "entries": [], "other_records": [],
           "warnings": list(dbf.warnings)}
    repeats = {}
    for rec in dbf.records:
        if rec.type == 0:
            continue
        try:
            if rec.type in KIND:
                out["entries"].append(decode_entry(rec))
            elif rec.type == REPEAT:
                position, rep = decode_repeat(rec)
                if position in repeats:
                    out["warnings"].append(f"two repeat records point to offset {position}; using the later")
                rep["offset"] = rec.offset
                repeats[position] = rep
            elif rec.type == TODO_LIST:
                out["lists"].append(decode_todo_list(rec))
            elif rec.type == TODO_ORDER:
                if len(rec.data) < 2 or rec.data[0] != 0x6C:
                    raise FormatError("bad to-do list order record")
                out["list_order"] = list(rec.data[2:2 + rec.data[1]])
            else:
                if rec.type == MEMO_STYLES:
                    out["memo_styles"] = decode_memo_styles(rec)
                if rec.type == ENTRY_CODES_REC:
                    out["entry_symbols"] = decode_entry_codes(rec)
                out["other_records"].append({"offset": rec.offset, "type": rec.type, "raw": rec.data.hex()})
        except (FormatError, UnicodeError, IndexError) as exc:
            out["warnings"].append(f"offset {rec.offset} type {rec.type}: {exc}")
            out["other_records"].append({"offset": rec.offset, "type": rec.type, "raw": rec.data.hex()})
    for e in out["entries"]:
        rep = repeats.pop(e["offset"], None)
        e["repeat"] = rep
        if bool(rep) != e["repeating"]:
            out["warnings"].append(f"entry at {e['offset']}: repeat flag and repeat record disagree")
    for position in repeats:
        out["warnings"].append(f"repeat record points to offset {position}, which is not a readable entry")
    return out


# ---------------------------------------------------------------- recurrence

def occurrences(entry, first, last):
    """Dates in [first, last] on which a day entry or anniversary falls."""
    if entry["type"] == "todo" or entry["date"] is None:
        return []
    start = dt.date.fromisoformat(entry["date"])
    rep = entry.get("repeat")
    if entry["type"] == "anniversary":
        last = min(last, LAST_DATE)
    if not rep:
        return [start] if first <= start <= last else []
    n = rep["interval"]
    end = min(last, LAST_DATE)
    if rep["until"]:
        end = min(end, dt.date.fromisoformat(rep["until"]))
    skip = set(rep["exceptions"])
    out = []
    d = max(start, first)
    while d <= end:
        month_end = (d + dt.timedelta(days=1)).month != d.month
        months = (d.year - start.year) * 12 + d.month - start.month
        f = rep["frequency"]
        if f == "daily":
            hit = (d - start).days % n == 0
        elif f == "weekly":
            base = WEEKDAYS.index(rep["week_starts"])

            def week(x):
                return x - dt.timedelta(days=(x.weekday() - base) % 7)
            hit = WEEKDAYS[d.weekday()] in rep["weekdays"] and (week(d) - week(start)).days // 7 % n == 0
        elif f == "monthly-by-date":
            # A date that the month does not have falls on its last day.
            hit = months % n == 0 and (d.day in rep["month_days"] or
                                       month_end and any(x > d.day for x in rep["month_days"]))
        elif f == "monthly-by-day":
            names = [ORDINALS[(d.day - 1) // 7]] if d.day <= 28 else []
            if (d + dt.timedelta(days=7)).month != d.month:
                names.append("last")
            hit = months % n == 0 and any([o, WEEKDAYS[d.weekday()]] in rep["month_weekdays"] for o in names)
        else:
            # 29 February falls on 28 February in other years.
            hit = (d.year - start.year) % n == 0 and d.month == start.month and \
                (d.day == start.day or month_end and start.day > d.day)
        if hit and d.isoformat() not in skip:
            out.append(d)
        d += dt.timedelta(days=1)
    return out


# ---------------------------------------------------------------- writing

def defaults(dbf):
    """Default sounds and symbols that Agenda stored in this file."""
    d = {"day_symbol": ord("D"), "anniversary_symbol": ord("A"), "untimed_time": NONE_WORD,
         "anniversary_time": NONE_WORD, "list_symbols": {}}
    for rec in dbf.records:
        if rec.type == PREFS:
            for stype, v in subrecords(rec.data):
                if stype == 5 and len(v) >= 8:
                    d["untimed_time"] = struct.unpack_from("<H", v)[0]
                    d["day_symbol"] = v[7]
                elif stype == 6 and len(v) >= 4:
                    d["anniversary_time"] = struct.unpack_from("<H", v)[0]
                    d["anniversary_symbol"] = v[3]
        elif rec.type == TODO_LIST and len(rec.data) >= 42:
            d["list_symbols"][rec.data[1]] = rec.data[25]
    # A Series 3c adds an entry-code record and stores 0 for "no particular symbol".
    if any(r.type == ENTRY_CODES_REC for r in dbf.records):
        d.update(day_symbol=0, anniversary_symbol=0, list_symbols=dict.fromkeys(d["list_symbols"], 0))
    return d


def encode_sound(name):
    for value, label in SOUNDS.items():
        if name == label:
            body = bytes([value])
            break
    else:
        body = name.encode(ENCODING)
        if len(body) > 8:
            raise ValueError("alarm sound names are at most 8 characters")
    return (bytes([len(body)]) + body).ljust(9, b"\0")


def encode_alarm(alarm, event_date):
    if "at" in alarm and alarm["at"]:
        if event_date is None:
            raise ValueError("an alarm needs a date")
        at = dt.datetime.fromisoformat(alarm["at"])
        before = int((dt.datetime.combine(event_date, dt.time(23, 59)) - at).total_seconds() // 60)
    elif "minutes_before_2359" in alarm:
        before = alarm["minutes_before_2359"]
    else:
        before = alarm.get("days_before", 0) * 1440 + 1439 - minutes_of(alarm["time"])
    if not 0 <= before <= 46079:
        raise ValueError("alarm must be on the event day or up to 31 days before it")
    return struct.pack("<H", before) + encode_sound(alarm.get("sound", "rings"))


def encode_memo(memo):
    if memo.get("raw") and (memo.get("encrypted") or "text" not in memo):
        body = bytes.fromhex(memo["raw"])  # preserve exactly, including encrypted memos
    else:
        text = text_to_word(memo["text"])
        runs = b"".join(struct.pack("<H", len(p) + 1) + b"BTNN" for p in text.split(b"\0"))
        abc = MEMO_SETTINGS + text
        if len(abc) > 0x0FFF:
            raise ValueError("memo is too long")
        body = struct.pack("<HH", 0x4000 | len(abc), len(runs)) + abc + runs
    if len(body) > 3600:
        raise ValueError("memo is longer than the 3600-byte limit")
    return struct.pack("<H", len(body)) + body


def encode_repeat(rep, position, etype):
    kind = REPEAT_TYPES.index(rep["frequency"])
    interval = rep.get("interval", 1)
    if not 1 <= interval <= 256:
        raise ValueError("interval must be 1-256")
    until = dt.date.fromisoformat(rep["until"]) if rep.get("until") else None
    out = struct.pack("<BBHB", kind | (8 if rep.get("next_only") else 0), interval - 1,
                      date_to_day(until), etype)
    if kind == 1:
        mask = sum(1 << WEEKDAYS.index(w) for w in set(rep["weekdays"]))
        if not mask:
            raise ValueError("weekly repeat needs at least one weekday")
        out += bytes([mask, WEEKDAYS.index(rep.get("week_starts", "mon"))])
    elif kind == 2:
        mask = sum(1 << (d - 1) for d in set(rep["month_days"]))
        if not mask:
            raise ValueError("monthly repeat needs at least one date")
        out += struct.pack("<I", mask)
    elif kind == 3:
        masks = [0] * 5
        for ordinal, weekday in rep["month_weekdays"]:
            masks[ORDINALS.index(ordinal)] |= 1 << WEEKDAYS.index(weekday)
        if not any(masks):
            raise ValueError("monthly repeat needs at least one day")
        out += bytes(masks)
    out += struct.pack("<I", position)
    for x in sorted(rep.get("exceptions", [])):
        out += struct.pack("<H", date_to_day(dt.date.fromisoformat(x)))
    return out


def add_entry(dbf, e):
    """Append one entry (same field names as `read` returns). Returns its offset."""
    dflt = defaults(dbf)
    etype = {v: k for k, v in KIND.items()}[e["type"]]
    text = e.get("text", "").encode(ENCODING, "replace")
    if len(text) > MAX_TEXT or any(b < 32 for b in text):
        raise ValueError(f"entry text must be one line of at most {MAX_TEXT} characters; use the memo")
    date = dt.date.fromisoformat(e["date"]) if e.get("date") else None
    rep = e.get("repeat")
    if etype == TODO and rep:
        raise ValueError("to-dos cannot repeat")
    if etype == ANNIVERSARY:
        if date is None:
            raise ValueError("anniversary needs a date")
        date = date.replace(year=1980)  # Agenda stores the month and day in 1980
        rep = rep or {"frequency": "yearly"}
    elif etype != TODO and date is None:
        raise ValueError("day entry needs a date")

    attr = PENDING | SINGLE | NO_ALARM | NO_MEMO
    if e.get("crossed_out"):
        attr &= ~PENDING
    if rep:
        attr &= ~SINGLE
    if e.get("year_view"):
        attr |= YEAR_VIEW
    alarm, memo = e.get("alarm"), e.get("memo")
    if alarm:
        attr &= ~NO_ALARM
    if memo:
        attr &= ~NO_MEMO
    s = e.get("style") or {}
    style = (BOLD if s.get("bold") else 0) | (ITALIC if s.get("italic") else 0) | \
            (UNDERLINE if s.get("underline") else 0)

    due = None
    if etype == TIMED:
        start, duration = minutes_of(e["start"]), e.get("duration_minutes", 0)
        if not 0 <= duration <= 1440 - start:
            raise ValueError("an event must end on the day it starts")
        day, time, extra, symbol = date_to_day(date), start, struct.pack("<H", duration), dflt["day_symbol"]
    elif etype == UNTIMED:
        time = minutes_of(e["display_time"]) if e.get("display_time") else dflt["untimed_time"]
        day, extra, symbol = date_to_day(date), b"", dflt["day_symbol"]
    elif etype == ANNIVERSARY:
        time = minutes_of(e["display_time"]) if e.get("display_time") else NONE_WORD
        year = e.get("start_year") or 0
        flags = (1 if e.get("show_start_year") else 0) | (2 if e.get("show_years") else 0)
        day, extra, symbol = date_to_day(date), struct.pack("<hB", year, flags), dflt["anniversary_symbol"]
    else:
        due = dt.date.fromisoformat(e["due"]) if e.get("due") else None
        key = "crossed_out_on" if e.get("crossed_out") else "show_from"
        shown = dt.date.fromisoformat(e[key]) if e.get(key) else due
        list_code = e.get("list", 0)
        if dflt["list_symbols"] and list_code not in dflt["list_symbols"]:
            raise ValueError(f"to-do list {list_code} does not exist in this file")
        priority = e.get("priority", 5)
        if not 1 <= priority <= 9:
            raise ValueError("priority must be 1-9")
        display = DATE_DISPLAY.index(e.get("date_display", "auto"))
        position = e.get("position")
        day = date_to_day(shown)
        time = minutes_of(e["display_time"]) if e.get("display_time") else NONE_WORD
        extra = struct.pack("<HBBI", date_to_day(due), list_code, (priority - 1) | display << 4,
                            NO_POSITION if position is None else position)
        symbol = dflt["list_symbols"].get(list_code, ord("T"))
    if e.get("symbol"):
        symbol = e["symbol"].encode(ENCODING)[0]

    data = struct.pack("<HHBB", day, time, attr, symbol) + extra + bytes([style, len(text)]) + text
    if alarm:
        data += encode_alarm(alarm, due if etype == TODO else date)
    if memo:
        data += encode_memo(memo)
    # Build the repeat record first so that invalid input leaves the file untouched.
    if rep:
        encode_repeat(rep, 0, etype)
    offset = dbf.append(etype, data)
    if rep:
        dbf.append(REPEAT, encode_repeat(rep, offset, etype))
    return offset


def delete_entry(dbf, offset):
    """Mark an entry and any repeat record that points to it as deleted."""
    if not any(r.offset == offset and r.type in KIND for r in dbf.records):
        raise FormatError(f"no live entry at offset {offset}")
    for r in dbf.records:
        if r.type == REPEAT and decode_repeat(r)[0] == offset:
            dbf.delete(r.offset)
    dbf.delete(offset)


def add_list(dbf, name):
    """Create a to-do list by copying the first list's settings. Returns its code."""
    lists = [r for r in dbf.records if r.type == TODO_LIST]
    orders = [r for r in dbf.records if r.type == TODO_ORDER]
    if not lists or len(orders) != 1:
        raise FormatError("template lacks to-do list records")
    encoded = name.encode(ENCODING, "replace")
    if not 1 <= len(encoded) <= 16:
        raise ValueError("list names are 1-16 characters")
    used = {r.data[1] for r in lists}
    order = orders[0].data
    if order[1] >= 99:
        raise ValueError("too many to-do lists")
    code = next(c for c in range(255) if c not in used)
    d = bytearray(lists[0].data)
    d[1] = d[19] = code
    d[2:19] = encoded.ljust(17, b"\0")
    new_order = bytes([0x6C, order[1] + 1]) + order[2:2 + order[1]] + bytes([code])
    dbf.append(TODO_LIST, bytes(d))
    dbf.delete(orders[0].offset)
    dbf.append(TODO_ORDER, new_order)
    return code


# ---------------------------------------------------------------- command line

def main(argv):
    if len(argv) < 3:
        print(__doc__)
        return 2
    cmd = argv[1]
    with open(argv[2], "rb") as fh:
        raw = fh.read()
    if cmd == "dump":
        print(json.dumps(read(raw), indent=1, ensure_ascii=False))
    elif cmd == "records":
        dbf = Dbf(raw)
        for r in dbf.records:
            print(f"@{r.offset:6} type {r.type:2} len {len(r.data):4}  {r.data.hex(' ') if r.type else '(deleted)'}")
        for w in dbf.warnings:
            print("warning:", w)
    elif cmd == "memos" and len(argv) == 4:
        with open(argv[3], "w", encoding="utf-8") as fh:
            fh.write(memos_to_html(read(raw)))
    elif cmd == "occurrences" and len(argv) == 5:
        first, last = (dt.date.fromisoformat(a) for a in argv[3:5])
        rows = [(d, e.get("start") or "", e["type"], e["text"])
                for e in read(raw)["entries"] for d in occurrences(e, first, last)]
        for d, start, kind, text in sorted(rows):
            print(d, start.ljust(5), kind.ljust(11), text)
    elif cmd == "add" and len(argv) == 5:
        dbf = Dbf(raw)
        if dbf.signature != AGENDA_3A:
            raise FormatError("template must be a Series 3a-family Agenda file")
        with open(argv[3], encoding="utf-8") as fh:
            spec = json.load(fh)
        codes = {d.data[2:19].split(b"\0")[0].decode(ENCODING): d.data[1]
                 for d in dbf.records if d.type == TODO_LIST}
        for name in spec.get("new_lists", []):
            codes[name] = add_list(dbf, name)
        for e in spec["entries"]:
            if isinstance(e.get("list"), str):
                e["list"] = codes[e["list"]]
            add_entry(dbf, e)
        with open(argv[4], "wb") as fh:
            fh.write(dbf.to_bytes())
    elif cmd == "delete" and len(argv) == 5:
        dbf = Dbf(raw)
        delete_entry(dbf, int(argv[3]))
        with open(argv[4], "wb") as fh:
            fh.write(dbf.to_bytes())
    else:
        print(__doc__)
        return 2
    return 0


if __name__ == "__main__":
    try:
        sys.exit(main(sys.argv))
    except (FormatError, ValueError, KeyError, OSError) as exc:
        sys.exit(f"error: {exc}")
