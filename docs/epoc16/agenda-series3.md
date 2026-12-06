# EPOC16 Agenda file format: original Series 3

The first Series 3 Agenda stores everything in a standard Psion database (DBF) file.
It shares nothing with the [Series 3a layout](agenda.md) except the record framing
([container.md](container.md)).

**V** = verified on an emulated Series 3 (ROM 1.91f English). **P** = from Psion's
published notes only. **O** = open. Nothing was tested on real hardware.

## Container

| Offset | Type | Content | Observed |
| --- | --- | --- | --- |
| 0 | 16 bytes | `OPLDatabaseFile` + `00` | V |
| 16 | word | Creating version | `100F` V |
| 18 | word | Header size | 22 V |
| 20 | word | Earliest reading version | `100F` V |

Records: word `type << 12 | length`, then data. Little-endian throughout.

| Type | Content |
| --- | --- |
| 0 | Deleted V |
| 1 | Data: one entry per record V |
| 2 | Field information; `00 00 00 00 03` (four words and a string) V |
| 3 | Descriptive record, holds the settings V |

Ordinary database files have the same signature. Recognise an agenda by **subrecord
type 15** inside the type 3 record.

### Settings subrecord (type 15, 12 bytes) V

| Offset | Type | Field | New file |
| --- | --- | --- | --- |
| 0 | word | First time slot shown, minutes | 420 |
| 2 | word | Default length | 60 |
| 4 | word | Alarms on by default | 1 |
| 6 | word | Default alarm advance | 15 |
| 8 | word | Default alarm time for day notes | 540 |
| 10 | byte | Time separator | `.` |
| 11 | byte | Unused | |

A new file is 45 bytes: header and records 2 and 3.

## Entry records

Four words, then one string (length byte plus text, code page 850).

| Kind | Word 0 | Word 1 | Word 2 | Word 3 |
| --- | --- | --- | --- | --- |
| Appointment | day | duration × 2, **plus 1 if no alarm** | start, minutes | alarm |
| Day note | day | 0 alarm, 1 none | `8000` + position | alarm |
| Repeating (either) | `FFFE` | as above | as above | alarm |
| To-do | `FFFF` | position | priority 1-9 | unused |

All **V**.

* **Day**: days since **1 January 1900** (33482 = 3 September 1991). Valid 29219 to
  54786 (1980 to 2049).
* **Alarm**: minutes before 23:59 of the event day, `FFFF` = none. Day note one day
  ahead at 09:00 gives 2339.
* **Appointments** end on the day they start.
* There are no untimed appointments, anniversaries, memos, styles or multiple to-do lists.
  A **day note** is the untimed item; use a yearly repeating note for an anniversary.
* **To-do position** orders items within a priority. The notes say 0, 2, 4...; a single
  item was also seen at 1. Treat it as a sort key. The unused word holds leftover bytes;
  write 0.
* The to-do list is reached on the machine with the Tab key.

### Repeat block V

For word 0 = `FFFE`, the **last 6 bytes of the string** are not text:

| Offset | Type | Field |
| --- | --- | --- |
| 0 | byte | 0 yearly, 1 monthly by date, 2 monthly by day, 3 weekly, 4 daily, 5 workdays |
| 1 | byte | Interval (stored as is, 1 = every) |
| 2 | word | First day |
| 4 | word | Last day, inclusive; 0 = forever |

Example: `77 6B | 03 | 02 | CA 82 | 04 83` is "wk", weekly, every 2 weeks, 3 September to
31 October 1991.

There is **no list of excluded dates**.

### Occurrence rules

| Rule | Behaviour | Mark |
| --- | --- | --- |
| Daily | every N days; last day inclusive | V |
| Weekly | same weekday every N weeks | N = 1 V; others P |
| Workdays | Monday to Friday; every Nth working day. A weekend start date shows nothing that day | V for N = 2 from a Monday; weekend start with N above 1 O |
| Monthly by date | that date only; **months without it are skipped** (31st not shown on 30 September, 29th not in February 1991) | V |
| Monthly by day | if the first date is in the **last 7 days** of its month the rule is "last weekday"; otherwise "nth weekday" | V |
| Yearly on 29 February | appears on 28 February in other years | V |

These differ from the Series 3a, which moves monthly dates to the end of short months
and stores "last" explicitly.

## Editing

Agenda marks the old record deleted and appends the replacement. **V** An exporter should
start from a blank file made on the target machine, append records, and delete by
clearing the top four bits of the record's word.

The reference writer allows 255 bytes of string (249 plus the block when repeating),
which is the container's limit. The longest text the Series 3 itself accepts and
displays was **not tested**. **O** Keep titles short.

## Mapping to a calendar application

| Agenda | Calendar |
| --- | --- |
| Appointment | Timed event with reminder |
| Day note | All-day event |
| To-do | Task; priority 1 highest; no dates, no completed state in the file |
| Monthly by date | `FREQ=MONTHLY;BYMONTHDAY=D` |
| Monthly by day | `BYDAY=nTH` or `BYDAY=-1TH` by the rule above |
| Workdays | `FREQ=DAILY` limited to Monday-Friday; with an interval, expand the dates |
| Yearly on 29 February | `FREQ=YEARLY;BYMONTH=2;BYMONTHDAY=-1` |

Exporting an event with excluded dates needs separate entries or several shorter series.

## Not tested

Real hardware, opening a Series 3 file on a 3a, long text, large files, and
alarms actually sounding.
