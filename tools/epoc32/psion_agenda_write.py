"""Writes entries into an EPOC32 (Series 5, 5mx, 7) Agenda file, which is usually a blank one.

The layouts are described in docs/epoc32/agenda.md. Use it from Python:

    agenda = Agenda("samples/epoc32/agenda/S5_BLANK")
    agenda.add(type="timed", date=date(2027, 2, 1), start="09:00", end="10:00", text="Meeting")
    open("New agenda", "wb").write(agenda.to_bytes())
"""
import datetime as dt
import struct

from psion_agenda import R, Store, idlist
from psion_agenda_rewrite import build

TYPES = {"timed": 0, "day note": 0, "to-do": 1, "event": 2, "anniversary": 3}
FOREVER = dt.date(2100, 12, 31)
CROSSED, REPEATS, EXCEPTIONS, INLINE, ALARM, YEAR = 1, 2, 4, 8, 0x10, 0x20
SYMBOL, DAY_NOTE, DEFAULT_TIME, TENTATIVE = 0x80, 0x100, 0x200, 0x400
SHARING = {"open": 0, "private": 1, "restricted": 2}
FORMATS = {"italic": 0x1D, "bold": 0x1E, "underline": 0x20, "strike": 0x21}


def card(n):
    if n < 0x80:
        return bytes([n << 1])
    if n < 0x4000:
        return struct.pack("<H", n * 4 + 1)
    return struct.pack("<I", n * 8 + 3)


def desc(text):
    b = text.encode("cp1252")
    return card(len(b) * 2 + 1) + b


def plain(b):
    return card(len(b)) + b


def day(d):
    if d is None:
        return 0xFFFF
    if not dt.date(1980, 1, 1) <= d <= FOREVER:
        raise ValueError(f"{d} is outside 1980-2100")
    return (d - dt.date(1980, 1, 1)).days


def minutes(text):
    h, m = map(int, text.split(":"))
    return h * 60 + m


def mask(days):
    return sum(1 << d for d in set(days))


def repeat(r, start):
    """r: type, plus every, until, except, next_only and what the type needs. Weekdays: 0 = Monday."""
    kinds = ["daily", "weekly", "monthly dates", "monthly days", "yearly", "yearly day"]
    kind = kinds.index(r["type"]) + 1
    until = r.get("until")
    out = struct.pack("<BHHHBB", kind, day(start), day(until or FOREVER), r.get("every", 1),
                      int(r.get("next_only", False)), int(until is None))
    # Agenda calls the whole file corrupt if any of these is empty.
    if kind == 2:
        assert r["days"], "a weekly repeat needs a day"
        out += bytes([mask(r["days"]), 1 << r.get("week_starts", 0)])
    elif kind == 3:
        assert r["dates"], "a monthly repeat needs a date"
        out += struct.pack("<I", sum(1 << d - 1 for d in set(r["dates"])))
    elif kind == 4:
        assert r["days"], "a monthly repeat needs a day"
        out += bytes(mask(d for w, d in r["days"] if w == week) for week in range(5))
    elif kind == 6:
        out += bytes([r["week"], r["day"]])
    # Agenda finds excluded dates by the low byte of the day number first, so it misses some of them
    # in any other order.
    skipped = sorted(r.get("except", []), key=lambda d: (day(d) & 0xFF, day(d)))
    out += bytes([bool(skipped)])
    if skipped:
        out += card(len(skipped)) + b"".join(struct.pack("<H", day(d)) for d in skipped)
    return out


def markup(paragraphs):
    """Formatting for text kept inline. Paragraphs are lists of (text, formats)."""
    def chars(formats):
        b = b"".join(bytes([FORMATS[f], 1]) for f in formats)
        return struct.pack("<I", len(b)) + b
    shared, records, runs = [], b"", []
    for pieces in paragraphs:
        pieces = [(len(t), tuple(f)) for t, f in pieces if t]
        length = sum(n for n, _ in pieces) + 1
        if len({f for _, f in pieces}) <= 1:  # One format has to be a shared type.
            f = pieces[0][1] if pieces else ()
            if f not in shared:
                shared.append(f)
            records += struct.pack("<IB", length, shared.index(f) + 1)
        else:
            pieces.append((1, ()))
            records += struct.pack("<IBII", length, 0, 0, len(pieces))
            runs += pieces
    out = struct.pack("<HB", 0, len(shared))
    for i, f in enumerate(shared, 1):
        out += struct.pack("<II", i, 0) + chars(f)
    out += struct.pack("<I", len(paragraphs)) + records + struct.pack("<I", len(runs))
    return out + b"".join(struct.pack("<BI", 0, n) + chars(f) for n, f in runs)


class Agenda:
    """Entries are dicts: type, text, and the options read by `_entry`.

    Instead of text, `formatted` can hold lines, each a list of (text, formats)."""

    def __init__(self, template, changed=dt.datetime(2027, 1, 1, 12, 0)):
        self.store = s = Store(template)
        self.toc, self.streams = [], {}
        for i, (gen, ref) in enumerate(s.toc, 1):
            free = ref & 0x80000000 or (ref == 0 and gen & 0x80)
            self.toc.append((gen, ref if free else None))
            if not free:
                self.streams[i] = s.stream(gen << 24 | i)
        root = R(s.stream(s.root))
        index = {}
        for _ in range(root.card()):
            key = root.u32()
            index[key] = root.u32()
        model = R(s.stream(index[0x100000F1]))
        model.raw(4)
        self.model = [model.u32() for _ in range(8)]
        self.lists = idlist(s.stream(self.model[0]))
        if any(idlist(s.stream(n)) for n in self.lists):
            raise ValueError("the template already has to-dos")
        self.clusters = idlist(s.stream(self.model[2]))  # Other entries are kept.
        self.uid = R(s.stream(self.model[4])).u32()
        self.changed = struct.pack("<HH", day(changed.date()), changed.hour * 60 + changed.minute)
        self.entries = []
        self.list_specs = {}

    def _add_stream(self, data):
        self.toc.append((0, None))
        self.streams[len(self.toc)] = data
        return len(self.toc)

    def _next_uid(self):
        self.uid += 1
        return self.uid

    def add_list(self, name, sort=2, show_done=True, elsewhere=True, time="06:00", priority=0,
                 dated=False, warning=0, due_as=0, symbol=None, alarm=None, sharing="open"):
        """sort: 0 by hand, 1 date then priority, 2 priority then date. alarm: (days, time, sound)."""
        number = self._add_stream(b"")
        shown = minutes(time) | priority << 16 | elsewhere << 24 | show_done << 25
        days, at, sound = alarm or (0, "08:45", "Chimes")
        self.list_specs[number] = (
            struct.pack("<II", number, self._next_uid()) + desc(name) + bytes([sort, show_done])
            + struct.pack("<IBHBHBHH", shown, dated, warning, due_as, ord(symbol or " "),
                          alarm is not None, days, minutes(at))
            + desc(sound) + bytes([SHARING[sharing], symbol is not None, 0, 0, 0]) + self.changed)
        self.lists.append(number)
        return number

    def add(self, **entry):
        self.entries.append(entry)

    def _entry(self, e, entry_id):
        kind = TYPES[e["type"]]
        timed = e["type"] == "timed"
        first = e.get("date")
        attributes = 0
        for name, bit in (("crossed_out", CROSSED), ("year", YEAR), ("tentative", TENTATIVE)):
            if e.get(name):
                attributes |= bit
        if e["type"] == "day note":
            attributes |= DAY_NOTE
        if not timed and "time" not in e:
            attributes |= DEFAULT_TIME
        rule = e.get("repeat") or ({"type": "yearly"} if kind == 3 else None)
        body = b""
        if rule:
            attributes |= REPEATS | (EXCEPTIONS if rule.get("except") else 0)
            body += repeat(rule, first)
        if e.get("symbol"):
            attributes |= SYMBOL
            body += struct.pack("<H", ord(e["symbol"]))
        if e.get("alarm"):
            if e.get("crossed_out"):
                raise ValueError("Agenda can't open a file with an alarm on a crossed-out entry")
            # (days before, time of day, sound)
            attributes |= ALARM
            days, at, sound = e["alarm"]
            base = minutes(e["start"]) if timed else 0xFFFF
            before = days * 1440 + base + 1440 - (minutes(at) or 1440)
            if before < 0:
                raise ValueError("alarm is too long after the start")
            body += desc(sound) + struct.pack("<I", before)

        # Lines are divided by line breaks. A second paragraph crashes Agenda's Day view.
        pieces = [piece for line in e.get("formatted", ()) for piece in (("\n", ()), *line)][1:]
        text = "".join(t for t, _ in pieces) if pieces else e["text"]
        raw = text.encode("cp1252").replace(b"\n", b"\x07") + b"\x06"
        if len(raw) <= 129:
            attributes |= INLINE
            body += b"\1\0" + (b"\1" + markup([pieces]) if pieces else b"\0") + plain(raw)
        else:
            # Agenda crashes if long text is kept inline.
            assert not pieces, "long text can't be formatted"
            parts = struct.pack("<II6I", 4, 0x1000005C, 0x10000063, 0, 0x10000065, 0, 0x10000066, 0)
            body += b"\0" + struct.pack(
                "<I", self._add_stream(parts + struct.pack("<I", 0x10000064) + plain(raw)))

        shown = minutes(e["time"]) if "time" in e else 0
        if timed:
            last = e.get("end_date", first)
            body += struct.pack("<4H", day(first), minutes(e["start"]), day(last), minutes(e["end"]))
        elif kind == 0:
            body += struct.pack("<4H", day(first), 0, day(first), 0)
        elif kind == 1:
            due = e.get("due")
            body += struct.pack("<IH", e.get("list") or self.lists[0], day(due))
            if e.get("crossed_out"):
                body += struct.pack("<H", day(e["crossed_out"]))
            if due is not None:
                body += struct.pack("<H", e.get("warning", 0))
            body += struct.pack("<BHBB", int(e.get("alarm_from_start", False)), shown,
                                e.get("priority", 1), e.get("due_as", 0))
        else:
            body += struct.pack("<3H", day(first), day(e.get("end_date", first)), shown)
            if kind == 3:
                year = e.get("start_year")
                body += struct.pack("<hBB", year if year is not None else first.year,
                                    e.get("show", 0), year is not None)
        return (struct.pack("<BIHIBBB", kind, entry_id, attributes, self._next_uid(),
                            SHARING[e.get("sharing", "open")], 0, 0) + self.changed + body)

    def to_bytes(self):
        clusters, recent, orders = list(self.clusters), {}, {n: [] for n in self.lists}
        for category in (0, 1, 2):
            chosen = [e for e in self.entries if category == (
                0 if e["type"] == "to-do" else 1 if e.get("repeat") or e["type"] == "anniversary" else 2)]
            for at in range(0, len(chosen), 16):
                part = chosen[at:at + 16]
                number = self._add_stream(b"")
                data = bytes([category, len(part)])
                for slot, e in enumerate(part):
                    data += self._entry(e, slot << 28 | number)
                    if category == 0:
                        orders[e.get("list") or self.lists[0]].append(slot << 28 | number)
                self.streams[number] = data
                clusters.append(number)
                recent[category] = number
        ids = lambda numbers: card(len(numbers)) + b"".join(struct.pack("<I", n) for n in numbers)
        for number, order in orders.items():
            rest = self.list_specs.get(number, self.streams[number][1:])
            self.streams[number] = ids(order) + rest  # Agenda sorts them itself
        self.streams[self.model[0]] = ids(self.lists)
        self.streams[self.model[2]] = ids(clusters)
        self.streams[self.model[4]] = struct.pack("<I", self.uid)
        self.streams[self.model[7]] = struct.pack("<3I", *(recent.get(c, 0) for c in (2, 0, 1)))
        streams = dict(self.streams)
        for _ in range(40):
            try:
                return build((0x10000050, 0x1000006D, 0x10000084), self.store.root, self.store.free,
                             self.toc, streams)
            except ValueError:
                # Something would cross a frame where it can't. Another order moves it.
                first = next(iter(streams))
                streams[first] = streams.pop(first)
        raise ValueError("no order of the streams fits")
