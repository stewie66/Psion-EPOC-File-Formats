# EPOC16 Agenda file format: Series 3a, 3c, 3mx and Siena (`.AGN`)

Covers the Agenda application of the **Series 3a, 3c, 3mx and Siena**. The original
Series 3 uses a different layout: [agenda-series3.md](agenda-series3.md). The EPOC32
Agenda is unrelated: [../epoc32/agenda.md](../epoc32/agenda.md). The record framing is
described in [container.md](container.md).

## How far to trust this

| Mark | Meaning |
| --- | --- |
| **V** | Verified: matched bytes written by Agenda, or Agenda displayed script-written bytes correctly, on an emulator |
| **P** | Published: from Psion's format notes, not exercised here |
| **O** | Open: unknown or untested |

Emulated machines: Series 3a (ROM 3.40f) for nearly everything, Series 3c (ROM 5.20f)
for compatibility, and Series 3mx (ROM 6.16f) for a native blank file and script-written
files using every entry type and option. **Nothing has been tested on real hardware. The
Siena was not tested.** The published description (AGENDA3A.FMT) calls itself incomplete.

All integers are little-endian. `byte` is 8 bits, `word` 16, `long` 32. A **qstr** is
a length byte followed by that many characters. A **cstr** ends with a zero byte.

## 1. Identifying the file

| First 16 bytes | Format |
| --- | --- |
| `AgendaFileType*` + `00` | This document **V** |
| `OPLDatabaseFile` + `00` | Original Series 3 Agenda, **or any ordinary database file** |

Files normally live in an `\AGN\` folder with the extension `.AGN`. Test the content,
not the name.

## 2. Container

| Offset | Type | Content | Observed |
| --- | --- | --- | --- |
| 0 | 16 bytes | Signature | |
| 16 | word | Creating version | `100F` **V** |
| 18 | word | Header size N | 32 **V** |
| 20 | word | Earliest version able to read (top 4 bits checked) | 0 **V** |
| 22 to N-1 | | Extended header | zeros **V** |

Records follow from offset N to the end of the file. Each is a word, then data:

```
word = type << 12 | length        length 0..4094
```

Type 0 is a **deleted** record: skip its data. **V**

Agenda does not edit records in place when their length changes: it marks the old one
deleted and appends a new one, so record order means nothing except as noted for repeats.
*Save as* writes a compacted copy. **V** On Flash cards, unwritten space reads `FF`; the
reader stops at a type/length word of `FFFF`.

### Record types

| Type | Content | Count | Mark |
| --- | --- | --- | --- |
| 0 | Deleted | any | V |
| 1 | Timed day entry | any | V |
| 2 | Untimed day entry | any | V |
| 3 | Anniversary | any | V |
| 4 | To-do | any | V |
| 5 | Repeat information | one per repeating entry | V |
| 6 | Anonymous data | | P |
| 7 | Reserved | | P |
| 8 | Entry codes (3c, 3mx, Siena) | 0 or 1 | V |
| 9 | To-do list definition | one per list | V |
| 10 | Memo styles | present once memos have been edited on the machine | V |
| 11 | To-do list order | 1 | V |
| 12 | View settings | 1 | P |
| 13 | Preferences | 1 | V (partly) |
| 14 | Print settings | 0 or 1 | P |
| 15 | Incomplete | | P |

A new blank file holds only types 9, 11, 12 and 13 (227 bytes on the 3a). A 3mx blank file
also holds a type 8 record with the built-in entry codes, and is 322 bytes. **V**

## 3. Values shared by entries

**Day number**: days since 1 January 1970. `FFFF` means none. Agenda's range is 1980 to
2049. Example: 8585 = 4 July 1993. **V**

**Time**: minutes after midnight, local. No time zones. **V**

**Attributes** (byte). Note that several bits are "negative": **V**

| Bit | 0 means | 1 means |
| --- | --- | --- |
| 0 | repeating | single |
| 1 | crossed out | pending |
| 2 | not in Year view | shown in Year view |
| 3 | alarm data follows | no alarm |
| 4 | memo data follows | no memo |

An ordinary new entry is `1B`. Bits 5 to 7 are zero.

**Symbol** (byte): the "entry code", a character such as the Year view symbol. A 3a
writes `D` for day entries, `A` for anniversaries and `T` for to-dos by default. **V**
When a 3c opened and saved such a file it changed those defaults to `00`, left a
custom `M` unchanged, and added an empty type 8 record. The 3a then opened that file
normally. **V** A 3mx blank file also has `00` as its default symbols. **V**

**Crossed out with an alarm:** a 3mx keeps the alarm block when an entry with an alarm is
crossed out, but no longer shows the bell. **V** The Series 5mx is different: it cancels the
alarm, and won't open a file that has both.

**Style** (byte): bit 0 bold, bit 1 underline, bit 5 italic. **V** (Memo styles use a
different bit order; see section 8.)

**Text**: qstr, one line, code page 850. Accented letters, `£`, `½`, `°` and `ß` were
checked. **V** Replace characters outside the code page (the euro sign is not in 850).
The longest title the 3a lets you type is **254** characters; a 255-character title
written by script did not appear in Day or Week view. **V**

## 4. Entry records

Every entry is: fixed fields, style byte, qstr text, then the optional **alarm** block
(attribute bit 3 clear), then the optional **memo** block (bit 4 clear).

### Type 1: timed **V**

| Offset | Type | Field |
| --- | --- | --- |
| 0 | word | Day (first occurrence if repeating) |
| 2 | word | Start time |
| 4 | byte | Attributes |
| 5 | byte | Symbol |
| 6 | word | Duration in minutes (the event ends the same day) |
| 8 | byte | Style |
| 9 | qstr | Text |

Example: `89 21 | 94 02 | 1B | 44 | 3C 00 | 00 | 03 65 76 31` is a single, pending entry
"ev1" on 4 July 1993, 11:00, 60 minutes, symbol `D`, no alarm or memo.

### Type 2: untimed **V**

| Offset | Type | Field |
| --- | --- | --- |
| 0 | word | Day |
| 2 | word | Display time: where Day view places it, not an event time |
| 4 | byte, byte | Attributes, symbol |
| 6 | byte | Style |
| 7 | qstr | Text |

The published default for the display time is `FFFF`; the 3a stored the time slot the
entry was typed in. Import it as an all-day event.

### Type 3: anniversary **V**

| Offset | Type | Field |
| --- | --- | --- |
| 0 | word | Day: the month and day **in 1980** |
| 2 | word | Display time, normally `FFFF` |
| 4 | byte, byte | Attributes (repeating), symbol |
| 6 | signed word | Start year (e.g. 1950); 0 = none. Range -30000 to 2049 **P** |
| 8 | byte | Bit 0 show the start year, bit 1 show the number of years |
| 9 | byte | Style |
| 10 | qstr | Text |

Each anniversary also has a type 5 yearly repeat record. The year in the day field is
not meaningful. The flags can be set with no start year.

### Type 4: to-do **V**

| Offset | Type | Field |
| --- | --- | --- |
| 0 | word | Pending: date to **start showing** it. Crossed out: date crossed out. `FFFF` = undated pending |
| 2 | word | Display time, normally `FFFF` |
| 4 | byte, byte | Attributes, symbol |
| 6 | word | Due day, `FFFF` = undated |
| 8 | byte | List code (section 7) |
| 9 | byte | Bits 0-3 priority minus 1 (so 1..9); bits 4-7 date display: 0 auto, 1 date, 2 days to go, 3 hidden |
| 10 | long | Manual order position; `FFFFFFFF` seen on entries never positioned **V**; gaps allowed **P** |
| 14 | byte | Style |
| 15 | qstr | Text |

The "days warning" shown in Agenda's dialog is not stored: it is due day minus the
start-showing day. To-dos do not repeat.

## 5. Alarm block (11 bytes) **V**

| Offset | Type | Field |
| --- | --- | --- |
| 0 | word | Minutes **before 23:59** of the event day (to-do: the due day). 0 to 46079 **P** |
| 2 | 9 bytes | Sound: qstr padded with zeros |

```
alarm = event_day 23:59 - value minutes
value = days_before * 1440 + 1439 - time_of_day
```

Example: event 4 July, alarm 2 July 09:45 gives 3734. The offset applies to every
occurrence of a repeating entry.

Sound: either a 1-byte string holding 1 (rings), 2 (chimes) or 16 (silent), or a file name
such as `SYS$AL01` Fanfare, `SYS$AL02` Soft bells, `SYS$AL03` Church bell. Value 2 and the
name `SYS$AL02` were seen in files made in Agenda **V**; value 16 is in the script-written
sample but its behaviour was not checked; value 1 and the other names are **P**.

## 6. Repeat records (type 5) **V**

| Offset | Type | Field |
| --- | --- | --- |
| 0 | byte | Bits 0-2 type; bit 3 "show next occurrence only" |
| 1 | byte | Interval **minus 1** |
| 2 | word | Last day, inclusive; `FFFF` = forever |
| 4 | byte | Type of the entry (1, 2 or 3) |

then fields depending on type, then the **position**, then exceptions:

| Type | Meaning | Fields from offset 5 |
| --- | --- | --- |
| 0 | Daily | long position |
| 1 | Weekly | byte weekday mask (bit 0 Monday); byte first day of week (0 Monday); long position |
| 2 | Monthly by date | long date mask (bit 0 = 1st); long position |
| 3 | Monthly by day | 5 bytes: weekday masks for 1st, 2nd, 3rd, 4th, last; long position |
| 4 | Yearly | long position |

The rest of the record is a list of words: day numbers on which the repeat is
**suppressed**.

### The position field

It is the file offset of the **type/length word of the entry record** this repeat
belongs to. It is the only link between them. Consequences:

* Any program that moves records (compaction) must rewrite every position.
* Appending records and marking records deleted keeps all links valid.
* The repeat record need not follow its entry. After editing, Agenda appends a new
  repeat record pointing back to the old entry. **V**

### Single occurrences **V**

* Delete one occurrence: the day is added to the exception list.
* Change or cross out "just this one": the day is added to the exception list **and** a
  new non-repeating entry is appended. Nothing links the two. Import them as an
  exception plus an independent event.

### Occurrence rules

| Rule | Behaviour on the 3a | Mark |
| --- | --- | --- |
| Daily | every N days from the entry's day | V |
| Weekly | weeks start on the stored first day; every Nth week counted from the week of the entry's day; no dates before the entry's day | V (first day Monday); other first days P |
| Monthly by date, date not in month | **moves to the last day** of the month: the 31st appears on 30 April and 28 or 29 February | V |
| Monthly by day | nth weekday of the month; "last" is a separate choice | V |
| Yearly, 29 February | appears on **28 February** in other years | V |
| Last day | inclusive | V |
| Intervals above 1 for monthly and yearly | every Nth month or year from the start | P |
| "Next only" | display option; the series is unchanged | P |

When several dates clamp onto the same last day it is one occurrence in the reference
code; Agenda's behaviour was not checked. **O**

## 7. To-do lists

### Type 9: list definition, 42 bytes

| Offset | Type | Field | Mark |
| --- | --- | --- | --- |
| 0 | byte | `FF` | V |
| 1 | byte | List code, referenced by to-dos | V |
| 2 | 17 bytes | Name, cstr, at most 16 characters. Bytes after the zero may be leftovers | V |
| 19 | byte | Copy of the list code | V |
| 20 | byte | Bits 0-3 highest priority shown in other views; bits 4-5 sort: 0 date, 1 priority, 2 manual; bit 6 show crossed out in To-do view; bit 7 in other views | Bits 4 to 6 V on the 3mx, the rest P (a new list holds `E1`) |
| 21 | byte | Bit 0 number the entries by position (`1.`) instead of showing priorities (`[1]`) (V on the 3mx); bit 1 show in other views; bit 2 dated by default; bit 3 always set | P |
| 22 | word | Day view position | P |
| 24 | byte | Days of warning | P |
| 25 | byte | Default symbol | V |
| 26 | byte | Alarm on | P |
| 27 | byte | Alarm days ahead | P |
| 28 | word | Alarm time | P |
| 30 | 10 bytes | Alarm sound | P |
| 40 | byte, byte | Style, zero | P |

The class setting (open, restricted, private) of the 3c and 3mx belongs to the entry code,
not the list or the entry: see [type 8](#type-8-entry-codes-v).

A 3mx list sorted by date showed undated to-dos first, then the others by date (by the date
they are shown from, when that is earlier than the due date), then crossed-out ones. **V**

### Type 11: list order **V**

`6C`, byte count (1 to 99), then that many list codes in display order. To add a list,
append a type 9 record, mark the old type 11 deleted and append a new one. A list
added this way by script displayed correctly.

## 8. Memos

The Series 3 Agenda has **no embedded Word, Sheet, drawing or sound objects**. The only
attachment is a memo: a small word-processor document stored inside the entry.

### Memo block **V**

| Offset | Type | Field |
| --- | --- | --- |
| 0 | word | L: bytes that follow (maximum 3600 **P**) |
| 2 | word | Bits 0-11: size of parts A to C. Bits 12-15: 4 plain, 12 password protected |
| 4 | word | Size of part D |
| 6 | 10 bytes | A: editor settings. A 3a wrote `00 00 19 22 00 00 08 01 02 00` |
| 16 | 18 bytes | B: password check data, only if protected |
| then | | C: text |
| then | | D: style runs |

`L = 4 + size(A to C) + size(D)`.

**Text (C)**: code page 850. Byte `00` ends a paragraph (there is none after the last).
7 non-breaking hyphen, 14 soft hyphen, 15 non-breaking space (last three **P**).

**Style runs (D)**: 6-byte blocks: word character count, 2-character style code,
2-character emphasis code. Runs do not cross paragraphs, and the counts total **text
length + 1**. Plain text uses one `BT` `NN` run per paragraph, counting the `00`.

**Password protected** memos: B is a 9-byte check value, its first 7 bytes again and
two zero bytes. Each text byte has a key byte added modulo 256, from a 16-byte
sequence made of a 9-byte key and its first 7 bytes. **V** (structure) The key comes from
the password through a system routine whose algorithm is not published. **This project
does not decrypt memos.** Show them as protected and, if re-exporting, copy the block
byte for byte.

### Type 10: memo styles **V**

word S, word E, then S bytes of 80-byte style definitions and E bytes of 28-byte
emphasis definitions. Both begin:

| Offset | Type | Field |
| --- | --- | --- |
| 0 | 2 chars | Code used by memo runs (`BT`, `HA`, `NN`, `BB`, ...) |
| 2 | 16 bytes | Name, cstr |
| 22 | byte | Bit 0 underline, 1 bold, 2 italic, 3 superscript, 4 subscript |
| 24 | word | Font size, twentieths of a point |

The remaining style fields (indents, alignment, spacing, tabs) are listed in Psion's
WORD.FMT notes. The built-in emphases are `NN` normal, `UU` underline, `BB` bold,
`II` italic, `EE` superscript, `SS` subscript. A memo displayed correctly in a file with
no type 10 record. **V**

### Viewing, printing and PDF

Decode the text, split at paragraph ends, and apply each run's emphasis bits (and, if
wanted, the style's font size and weight). Render that natively in the calendar app;
printing and "save as PDF" then come from the platform. `tools/epoc16/psion3_agenda.py memos` shows
the idea by writing an HTML page. This does not reproduce Psion page layout.

## 9. Other descriptive records

Types 12, 13 and 14 hold **subrecords**, framed exactly like records
(`type << 12 | length`). Type 8 has its own layout, below.
An importer can ignore all of this; an exporter should keep it unchanged.

### Type 13: preferences

| Subrecord | Length seen | Content |
| --- | --- | --- |
| 4 | 6 | Order of the view cycle key (published length 7) |
| 5 | 38 | Day entry defaults: word untimed display time @0, word timed start @2, word length @4, byte new entry type @6, byte symbol @7, sounds at @12 and @26, advance @24 |
| 6 | 20 | Anniversary defaults: word display time @0, byte @2, byte symbol @3, sound @8 |
| 7 | 2 | General: second byte is the time separator |
| 8 to 11, 14 | 2 or 26 | Per-view display settings |
| 12, 13, 15 | | To-do, anniversary and busy view settings |

The reference writer reads only the symbols and default display times.

### Type 8: entry codes **V**

A version byte (0), then the codes one after another **without** subrecord framing: byte
symbol, byte (bits 0-3 description length, bits 4-7 class: 0 default, 1 open, 2 restricted,
3 private), then the description. A 3c wrote only the version byte. An English 3mx's blank
file holds:

| Symbol | Description | Class |
| --- | --- | --- |
| B | Birthday | private |
| C | Phone call | open |
| H | Holiday | restricted |
| L | Leisure | private |
| M | Meeting | open |
| P | Public Holiday | open |
| T | Travel | open |

An entry uses a code by holding its symbol, so this is where an entry's class comes from.

### Type 12 (view state) and type 14 (printing) **P**

Type 14 subrecords 0-3 are page setup for the agenda and 6-9 for memos, matching Word
record types 2 to 5. Not needed for calendar data.

## 10. Writing a file

1. **Start from a blank agenda made on the target machine** (or
   [`samples/epoc16/agenda/S3A_BLANK.AGN`](../../samples/README.md#epoc16-agenda)). Keep its records.
2. Append entry records. For a repeating entry append the entry, then a type 5 record
   containing the entry's offset.
3. Add lists as in section 7 before using their codes.
4. To delete: set the top four bits of the record's word to 0, for the entry **and** its
   repeat record.
5. To change: delete and append. Keep fields you do not understand.
6. Do not write past the limits: title 254, memo block 3600, list name 16, record data 4094.

Verified on the emulated 3a: script-written entries of every type, all five repeat types,
alarm, memo, styles, a new list, deletions; and *Save as* kept every entry identical.

## 11. Mapping to a calendar application

| Agenda | Calendar | Notes |
| --- | --- | --- |
| Timed entry | Event with start and duration | Duration 0 is allowed |
| Untimed entry | All-day event | Keep the display time for re-export |
| Anniversary | Yearly all-day event | Take month and day; keep start year; start the series at that year if you have one |
| To-do | Task | Priority 1 is highest; keep list name |
| Crossed out | Completed | |
| Alarm | Reminder relative to each occurrence | |
| Memo | Notes | Keep the raw block if you cannot keep styles |
| Symbol, Year view flag, entry style | Private properties | Needed for a faithful re-export |

iCalendar equivalents where plain rules differ from the Psion:

| Psion rule | RRULE |
| --- | --- |
| Monthly on day 29, 30 or 31 only | `FREQ=MONTHLY;BYMONTHDAY=28,...,D;BYSETPOS=-1` |
| Yearly on 29 February | `FREQ=YEARLY;BYMONTH=2;BYMONTHDAY=-1` |
| Several month dates including late ones | Expand them with the reference rules, or use one rule per date |

Exporting rules that the Psion cannot express (for example "second-to-last day" or
yearly "third Monday of May") need individual entries or a warning to the user. Events
crossing midnight must be split.

## 12. Open questions

Real hardware; Siena; how an entry-code class affects printing or synchronising; view, busy-view and print
settings; type 15; manual to-do ordering; weeks starting on days other than Monday;
alarm sound bytes 1 and 16; memo outline levels, custom styles and very long memos; very large
files.
