#!/usr/bin/env python3
"""Reference reader and writer for the original Psion Series 3 Agenda file.

    psion3_original.py dump FILE
    psion3_original.py occurrences FILE FROM TO
    psion3_original.py add TEMPLATE ENTRIES.json OUT
    psion3_original.py delete FILE OFFSET OUT

Specification: docs/epoc16/agenda-series3.md. Python 3 standard library only.
"""
import datetime as dt
import json
import struct
import sys

from sibo_dbf import AGENDA_3, Dbf, FormatError, subrecords

ENCODING = "cp850"
EPOCH = dt.date(1900, 1, 1)
FIRST_DATE, LAST_DATE = dt.date(1980, 1, 1), dt.date(2049, 12, 31)
TODO_MARK, REPEAT_MARK, NOTE_POSITION, NO_ALARM = 0xFFFF, 0xFFFE, 0x8000, 0xFFFF
REPEAT_TYPES = ["yearly", "monthly-by-date", "monthly-by-day", "weekly", "daily", "workdays"]


def day_to_date(day):
    date = EPOCH + dt.timedelta(days=day)
    if not FIRST_DATE <= date <= LAST_DATE:
        raise FormatError(f"day number {day} is outside 1980-2049")
    return date


def date_to_day(text_or_date):
    date = dt.date.fromisoformat(text_or_date) if isinstance(text_or_date, str) else text_or_date
    if not FIRST_DATE <= date <= LAST_DATE:
        raise ValueError(f"{date} is outside 1980-2049")
    return (date - EPOCH).days


def hhmm(minutes):
    return f"{minutes // 60:02d}:{minutes % 60:02d}"


def minutes_of(text):
    h, m = (int(x) for x in text.split(":"))
    if not (0 <= h < 24 and 0 <= m < 60):
        raise ValueError(f"bad time {text!r}")
    return h * 60 + m


def decode_record(rec):
    d = rec.data
    if len(d) < 9 or len(d) != 9 + d[8]:
        raise FormatError("record length does not match four words and a string")
    w0, w1, w2, w3 = struct.unpack_from("<4H", d)
    text = d[9:]
    e = {"offset": rec.offset}
    if w0 == TODO_MARK:
        e.update(type="todo", priority=w2, position=w1, text=text.decode(ENCODING))
        return e
    repeat = None
    if w0 == REPEAT_MARK:
        if len(text) < 6:
            raise FormatError("repeating entry has no 6-byte repeat block")
        kind, interval, first, last = struct.unpack("<BBHH", text[-6:])
        if kind >= len(REPEAT_TYPES) or not interval:
            raise FormatError(f"unknown repeat type {kind} or zero interval")
        text = text[:-6]
        date = day_to_date(first)
        repeat = {"frequency": REPEAT_TYPES[kind], "interval": interval,
                  "until": day_to_date(last).isoformat() if last else None}
    else:
        date = day_to_date(w0)
    if w2 >= NOTE_POSITION:
        e.update(type="note", date=date.isoformat(), position=w2 - NOTE_POSITION, has_alarm_flag=not w1 & 1)
    else:
        e.update(type="timed", date=date.isoformat(), start=hhmm(w2), duration_minutes=w1 >> 1)
    e.update(text=text.decode(ENCODING), repeat=repeat, alarm=None)
    if w3 != NO_ALARM:
        at = dt.datetime.combine(date, dt.time(23, 59)) - dt.timedelta(minutes=w3)
        e["alarm"] = {"minutes_before_2359": w3, "days_before": w3 // 1440,
                      "time": hhmm(1439 - w3 % 1440), "at": at.isoformat(timespec="minutes")}
    return e


def read(raw):
    dbf = Dbf(raw)
    if dbf.signature != AGENDA_3:
        raise FormatError("not an original Series 3 file; use psion3_agenda.py")
    out = {"format": "series3-agenda", "settings": None, "entries": [], "warnings": list(dbf.warnings)}
    for rec in dbf.records:
        try:
            if rec.type == 1:
                out["entries"].append(decode_record(rec))
            elif rec.type == 3:
                for stype, v in subrecords(rec.data):
                    if stype == 15 and len(v) >= 11:
                        a = struct.unpack_from("<5HB", v)
                        out["settings"] = {"first_slot": hhmm(a[0]), "default_duration": a[1],
                                           "alarms_on": bool(a[2]), "default_advance": a[3],
                                           "untimed_alarm_time": hhmm(a[4]), "time_separator": chr(a[5])}
        except (FormatError, UnicodeError, ValueError) as exc:
            out["warnings"].append(f"offset {rec.offset}: {exc}")
    if out["settings"] is None:
        # OPL database files share the signature, so insist on the Agenda settings record.
        raise FormatError("no Agenda settings record: this is some other database file")
    return out


def occurrences(entry, first, last):
    """Dates in [first, last] on which an entry falls (see the rules in the specification)."""
    if entry["type"] == "todo":
        return []
    start = dt.date.fromisoformat(entry["date"])
    rep = entry["repeat"]
    if not rep:
        return [start] if first <= start <= last else []
    n, f = rep["interval"], rep["frequency"]
    end = min(last, LAST_DATE, dt.date.fromisoformat(rep["until"]) if rep["until"] else LAST_DATE)
    out, d, workday = [], start, -1
    while d <= end:
        month_end = (d + dt.timedelta(days=1)).month != d.month
        months = (d.year - start.year) * 12 + d.month - start.month
        short = month_end and start.day > d.day
        if f == "daily":
            hit = (d - start).days % n == 0
        elif f == "weekly":
            hit = (d - start).days % (7 * n) == 0
        elif f == "workdays":
            workday += d.weekday() < 5
            hit = d.weekday() < 5 and workday % n == 0
        elif f == "monthly-by-date":
            # Unlike the Series 3a, months without this date are skipped.
            hit = months % n == 0 and d.day == start.day
        elif f == "monthly-by-day":
            # A start date in the last week of its month means "last <weekday>".
            if (start + dt.timedelta(days=7)).month != start.month:
                same = (d + dt.timedelta(days=7)).month != d.month
            else:
                same = (d.day - 1) // 7 == (start.day - 1) // 7
            hit = months % n == 0 and d.weekday() == start.weekday() and same
        else:
            hit = (d.year - start.year) % n == 0 and d.month == start.month and (d.day == start.day or short)
        if hit and d >= first:
            out.append(d)
        d += dt.timedelta(days=1)
    return out


def add_entry(dbf, e):
    """Append one entry. Returns its offset."""
    text = e.get("text", "").encode(ENCODING, "replace")
    rep = e.get("repeat")
    if any(b < 32 for b in text) or len(text) + (6 if rep else 0) > 255:
        raise ValueError("entry text must be one line, at most 255 bytes (249 if repeating)")
    if e["type"] == "todo":
        priority = e.get("priority", 1)
        if not 1 <= priority <= 9 or rep:
            raise ValueError("to-do priority must be 1-9 and to-dos cannot repeat")
        words = (TODO_MARK, e.get("position", 0), priority, 0)
    else:
        day = date_to_day(e["date"])
        date = day_to_date(day)
        alarm, before = e.get("alarm"), NO_ALARM
        if alarm:
            if alarm.get("at"):
                at = dt.datetime.fromisoformat(alarm["at"])
                before = int((dt.datetime.combine(date, dt.time(23, 59)) - at).total_seconds() // 60)
            elif "minutes_before_2359" in alarm:
                before = alarm["minutes_before_2359"]
            else:
                before = alarm.get("days_before", 0) * 1440 + 1439 - minutes_of(alarm["time"])
            if not 0 <= before < NO_ALARM:
                raise ValueError("alarm must be before the end of the event day")
        silent = 0 if alarm else 1
        if e["type"] == "note":
            flags, position = silent, NOTE_POSITION + e.get("position", 0)
        elif e["type"] == "timed":
            position = minutes_of(e["start"])
            duration = e.get("duration_minutes", 0)
            if not 0 <= duration <= 1440 - position:
                raise ValueError("an event must end on the day it starts")
            flags = duration * 2 + silent
        else:
            raise ValueError(f"unknown entry type {e['type']!r}")
        words = (REPEAT_MARK if rep else day, flags, position, before)
        if rep:
            interval = rep.get("interval", 1)
            if not 1 <= interval <= 255:
                raise ValueError("interval must be 1-255")
            last = date_to_day(rep["until"]) if rep.get("until") else 0
            text += struct.pack("<BBHH", REPEAT_TYPES.index(rep["frequency"]), interval, day, last)
    return dbf.append(1, struct.pack("<4HB", *words, len(text)) + text)


def main(argv):
    if len(argv) < 3:
        print(__doc__)
        return 2
    cmd = argv[1]
    with open(argv[2], "rb") as fh:
        raw = fh.read()
    if cmd == "dump":
        print(json.dumps(read(raw), indent=1, ensure_ascii=False))
    elif cmd == "occurrences" and len(argv) == 5:
        first, last = (dt.date.fromisoformat(a) for a in argv[3:5])
        rows = [(d, e.get("start") or "", e["type"], e["text"])
                for e in read(raw)["entries"] for d in occurrences(e, first, last)]
        for d, start, kind, text in sorted(rows):
            print(d, start.ljust(5), kind.ljust(6), text)
    elif cmd in ("add", "delete") and len(argv) == 5:
        read(raw)  # refuse files that are not Agenda files
        dbf = Dbf(raw)
        if cmd == "add":
            with open(argv[3], encoding="utf-8") as fh:
                for e in json.load(fh)["entries"]:
                    add_entry(dbf, e)
        else:
            offset = int(argv[3])
            if not any(r.offset == offset and r.type == 1 for r in dbf.records):
                raise FormatError(f"no live entry at offset {offset}")
            dbf.delete(offset)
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
