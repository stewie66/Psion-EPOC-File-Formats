"""Writes entries of each type into a blank EPOC32 Agenda file and reads them back."""
import datetime as dt
import pathlib
import sys
import tempfile

ROOT = pathlib.Path(__file__).resolve().parent.parent
sys.path[:0] = [str(ROOT / "tools/epoc32"), str(ROOT / "tools/epoc16")]
import psion3_agenda
import psion_agenda
from psion_agenda_write import Agenda
from sibo_dbf import Record

day = dt.date(2027, 2, 1)
EXCEPT = [day, dt.date(2027, 8, 2), dt.date(2027, 8, 30)]
agenda = Agenda(ROOT / "samples/epoc32/agenda/S5_BLANK")
work = agenda.add_list("Work", sort=1)
agenda.add(type="timed", date=day, start="09:00", end="10:00", text="Timed", alarm=(1, "18:00", "Chimes"))
agenda.add(type="day note", date=day, text="Long " * 60, symbol="N", tentative=True)
agenda.add(type="event", date=day, end_date=dt.date(2027, 2, 3), text="Event", sharing="private")
agenda.add(type="anniversary", date=day, start_year=1987, show=3, text="Anniversary")
agenda.add(type="to-do", due=day, list=work, priority=3, text="To-do", crossed_out=day)
agenda.add(type="timed", date=day, start="11:00", end="12:00", text="",
           formatted=[[("One ", ()), ("bold", ("bold",)), (" word", ())], [("Line two", ())]],
           repeat={"type": "weekly", "days": [0, 6], "week_starts": 6, "every": 2, "except": EXCEPT})
with tempfile.TemporaryDirectory() as folder:
    path = pathlib.Path(folder) / "Written"
    path.write_bytes(agenda.to_bytes())
    _, out = psion_agenda.load(str(path))
assert not out["problems"], out["problems"]
assert not any(left for *_, left in out["clusters"])
entries = {e["text"].rstrip("\x06"): e for _, _, es, _ in out["clusters"] for e in es}
assert len(entries) == 6
assert entries["Timed"]["alarm"]["at"] == (dt.date(2027, 1, 31), "18:00")
assert entries["Long " * 60]["symbol"] == "N"
assert entries["Event"]["end"] == dt.date(2027, 2, 3)
assert entries["Anniversary"]["baseYear"] == 1987
assert entries["To-do"]["list"] == work and entries["To-do"]["priority"] == 3
# One paragraph, and exceptions by the low byte of the day number: 0x4400 comes before 0x432E.
assert entries["One bold word\x07Line two"]["repeat"]["exceptions"] == [EXCEPT[2], EXCEPT[0], EXCEPT[1]]

agenda.add(type="timed", date=day, start="09:00", end="10:00", text="", crossed_out=True, alarm=(0, "09:00", "Rings"))
try:
    agenda.to_bytes()
except ValueError:
    pass
else:
    raise AssertionError("an alarm on a crossed-out entry was written")

# Entry codes as a Series 3mx writes them.
codes = psion3_agenda.decode_entry_codes(Record(0, 8, b"\0B\x38BirthdayH\x27Holiday"))
assert [(c["symbol"], c["class"], c["description"]) for c in codes] == [
    ("B", "private", "Birthday"), ("H", "restricted", "Holiday")]
print("Agenda writing ok")
