# EPOC32 Agenda file format

Agenda documents from EPOC32 machines (Psion Series 5, 5mx, Revo, Series 7, netBook and
licensees; see [devices.md](../devices.md)), for importing into and exporting from a modern
calendar application. It is not the EPOC16 `.AGN` format ([../epoc16/agenda.md](../epoc16/agenda.md)),
which is unrelated.

Read [container.md](container.md) first: the file is a **permanent file store** with
UID3 `0x10000084`, and this document uses its encodings (cardinality, descriptors, Date,
Time).

## Scope and how far to trust it

No published description of the Agenda record layouts turned up in research. The layouts
here were reverse engineered from first-hand material, and each part carries one of these
labels.

| Label | Meaning |
| --- | --- |
| Verified | Reproduced against Agenda files shipped in Psion's ER5 SDK |
| Code | Read from the disassembly of the SDK's `AGNMODEL.DLL` or `ESTOR.DLL`, not yet exercised on data |
| Header | Taken from the SDK's C++ headers |
| Open | Unknown or inferred; confirm with a real file |

Sources:

- [psion\_cpp\_sdk\_linux](https://github.com/static-void/psion_cpp_sdk_linux): the ER5 C++ SDK in `install/cpp.zip`. Sample files are `Epoc32ex/Docform/AGNTEST` and `EPOC32/Release/WINS/Deb/Z/System/Apps/Agenda/AGNDEFS`. Headers are `EPOC32/Include/AGM*.H`. The SDK has its own licence, so do not commit its files to your project.
- [OpoLua](https://github.com/inseven/opolua): `core/src/database.lua`, `crc.lua` and `init.lua` give an independent implementation of the same file container (MIT licence).
- [psiconv](https://github.com/kianryan/psiconv): format notes for the file header and UID checksum. Its container notes are marked incomplete, and it does not cover Agenda records.

**Do not use** the EPOC Agenda parser in [PsiConnect](https://github.com/dlukinov/psiconnect) (`EpocParser.cpp`) as a reference. It skips a fixed 32 bytes and reads UTF-16 records, which does not match the real files.

## Data model and record layouts

Everything a calendar needs is reached from one stream: the model index. A reader built to these tables consumed every cluster and to-do list stream in the sample files exactly (25 entries, 2 lists, no bytes left over). Field *meanings* carry their own status.

### Root dictionary

| UID | Stream contents |
| --- | --- |
| 0x100000F1 | Model index (start here) |
| 0x10000089 | Application identifier: u32 0x10000084, descriptor `agenda.app` |
| 0x1000010D | Appears to be page setup with header and footer text (Open) |
| 0x10000233 | To-do view settings; see [To-do view and Notes](#to-do-view-and-notes) |
| 0x10000235 | Entry and general preferences; holds the show-toolbar flag, otherwise not decoded (Open) |
| 0x10000230 to 0x10000232, 0x10000234 | Appear to be settings of other views (Open) |

Preserve the streams you do not decode.

### Model index

It is 36 bytes: a 4-byte version, then eight u32 stream ids. The version looks like u8 major, u8 minor, u16 build; samples hold `01 00 52 00` and `01 00 4C 00`.

| # | Stream holds | Status |
| --- | --- | --- |
| 1 | To-do list index: cardinality count, then u32 stream ids, in page order | Verified |
| 2 | Deleted to-do lists (`00` when none) | Code |
| 3 | Entry cluster index: cardinality count, then u32 stream ids (`00` when empty) | Verified |
| 4 | Default paragraph and character formatting | Open |
| 5 | u32: highest unique id assigned so far | Verified |
| 6 | One byte `00` in samples | Open |
| 7 | TTime: last synchronised date | Code |
| 8 | Three u32: most recent cluster of category 2, 0 and 1, in that order (0 if none) | Code, Verified |

### Entry cluster

A cluster holds up to 16 entries of one category. No date index is stored, so read every cluster.

| Field | Type | Meaning |
| --- | --- | --- |
| category | u8 | 0 = to-dos; 1 = other repeating entries; 2 = other non-repeating entries |
| count | u8 | 1 to 16 |
| entries | count × (u8 type, entry) | type: 0 appointment, 1 to-do, 2 event, 3 anniversary |
| extended data | optional | after **all** entries, one block per entry with attribute 0x1000, in order |

The extended blocks can be absent even when the attribute is set. One sample does this, and the ER5 reader tolerates it. Stop when no bytes remain.

An **entry id** is `(slot << 28) | clusterStreamId`, with a slot from 0 to 15 that is unique within the cluster. Slots need not be in order. This held for all 25 sample entries.

All 23 entry ids and unique ids in `S5_SCRIPT` were unchanged in `S5_SCRIPT_SAVED`, saved
on the emulated Series 5 after one entry was crossed out. Whether ids survive other edits,
moves or repeated saves is Open, so do not rely on the entry id as a permanent identity.

### Common entry fields

Every entry starts with these, in this order.

| Field | Type | Present when |
| --- | --- | --- |
| entry id | u32 | always |
| attributes | u16 | always |
| unique id | u32 | always |
| sync status | u8: 0 open, 1 private, 2 restricted | always |
| deleted | u8 | always |
| change count | u8 | always |
| last changed | DateTime | always |
| repeat rule | see Repeat rule | attribute 0x0002 |
| symbol | u16 character | attribute 0x0080 |
| alarm sound | descriptor, may be empty | attribute 0x0010 |
| alarm pre-time | u32, see Alarm time | attribute 0x0010 |
| inline flag | u8, non-zero = text follows here | not deleted |
| style flag | u8: 0 = no style data | inline |
| markup flag | u8: 0 = no markup data | inline |
| markup | formatting block, below | markup flag non-zero |
| text | plain text | inline |
| text stream id | u32 | not inline |

**Deleted entries have no text section.** When the deleted byte is non-zero, the inline flag, the style and markup flags, the text and the text stream id are all absent: the type-specific fields follow the alarm (or the last field present before it) directly. Verified on a real Series 5 diary: all 50 deleted entries (47 appointments, 3 anniversaries, each with extended data) read exactly with this rule, and reading text there had produced "styled inline text" and "bad entry type" failures. Agenda on an emulated Series 5mx removed a deleted entry from the file outright, so deleted entries are probably kept for PC synchronisation (Open).

**Inline formatting** (markup flag non-zero) is a formatting block in the Word formatting layout ([word.md](word.md#formatting)): u16 styled, shared paragraph types, paragraphs, then character runs. The text follows it. Verified on an emulated Series 5mx with one bold word (`samples/epoc32/agenda/S5MX_FORMATTED`): styled 0, no shared types, one paragraph of 10 characters with 3 runs, then runs of 5 (plain), 4 (code 0x1E bold, value 1) and 1 (the paragraph end). A run of kind 1 (an object) has not been seen inline; reject it. Non-zero **style** data in inline text is still not decoded (Open): report such an entry as unreadable and skip the **whole cluster remainder**, because its length is unknown.

### Attribute bits

Bit names are from the headers.

| Bit | Meaning | Bit | Meaning |
| --- | --- | --- | --- |
| 0x0001 | crossed out | 0x0080 | has symbol |
| 0x0002 | repeating | 0x0100 | day note |
| 0x0004 | has exceptions | 0x0200 | default display time |
| 0x0008 | text stored inline | 0x0400 | tentative |
| 0x0010 | has alarm | 0x0800 | sketch |
| 0x0020 | show in year view | 0x1000 | has extended data |
| 0x0040 | changed |  |  |

### Type-specific fields

These follow the common fields.

| Type | Fields in order | Status |
| --- | --- | --- |
| Appointment | start DateTime, end DateTime | Verified |
| Event | start Date, end Date, display Time | Code |
| Anniversary | the three event fields, then base year i16, display-as u8, has-base-year u8 | Verified |
| To-do | see next table | Verified except where noted |

Display-as: 0 none, 1 base year, 2 elapsed years, 3 both.

| To-do field | Type | Notes |
| --- | --- | --- |
| list id | u32 | the id field inside a to-do list stream |
| due date | Date | 0xFFFF = undated |
| crossed-out date | Date | only if attribute 0x0001 |
| duration | u16 days | only if due date is not null; shown as "Days before due date", start = due − duration (Verified for a dated to-do) |
| alarm from | u8 | 0 due date, 1 start date |
| display time | Time | ER5 code writes 0 if attribute 0x0200; a sample holds 06:00, so ignore it then |
| priority | u8 | 1 to 9, 1 first (range from the SDK files; 1, 2 and 3 tested) |
| show due date as | u8 | 0 automatic, 1 date, 2 days, 3 never (1 tested) |

### Repeat rule

| Field | Type | Notes |
| --- | --- | --- |
| type | u8 | 1 daily, 2 weekly, 3 monthly by dates, 4 monthly by days, 5 yearly by date, 6 yearly by day |
| start | Date |  |
| end | Date | 2100-12-31 in sample repeats that never end |
| interval | u16 | every N days, weeks, months or years |
| next only | u8 | show only the next occurrence |
| forever | u8 | non-zero: no end |
| type extra | below |  |
| has exceptions | u8 |  |
| exceptions | cardinality count, then Date each, in the order below | only if flag non-zero |

| Type | Extra fields | Bit meaning |
| --- | --- | --- |
| 1, 5 | none |  |
| 2 weekly | u8 days, u8 first day of week | days: bit 0 Monday to bit 6 Sunday, at least one. First day: **exactly one** such bit, Monday = 1 to Sunday = 64 (Verified) |
| 3 monthly by dates | u32 mask | bit 0 = 1st through bit 30 = 31st, at least one (Verified) |
| 4 monthly by days | 5 × u8 | weeks first, second, third, fourth, last; bit 0 Monday (Verified) |
| 6 yearly by day | u8 week, u8 weekday | week 0 to 4 (4 = last); weekday 0 = Monday, a number and not a mask; month comes from start date (Verified) |

All six layouts are Verified on the emulated Series 5. `samples/epoc32/agenda/S5_NATIVE_REPEATS`
holds daily, weekly, monthly by dates, monthly by days and yearly by day repeats made
in Agenda; `S5_TYPED` holds weekly and yearly by date.

**Invalid values make Agenda reject the whole file** with the message *Corrupt*. Seen
for a weekly first-day byte of 0, 3, 6, 7 or 128, a weekly days byte of 0, and a
monthly date mask of 0. Values 1, 2, 4, 32 and 64 were accepted as the first day.

**Order of the exception dates:** by the **low byte** of the day number, then the high byte, not by date. Agenda on the emulated 5mx writes them in this order (dates removed there in 2027 were stored as 0x4400, 0x4415, 0x442A, 0x4335, 0x4351, 0x43E4, 0x43EB) and relies on it when looking them up. In plain date order some excluded dates still appear once the list crosses a multiple of 256 days, such as 30 August 2027. The same file with the dates in low-byte order excluded every one. Readers should accept any order.

### Occurrence rules

All Verified on the emulated Series 5 with script-written entries.

| Rule | What Agenda shows |
| --- | --- |
| Monthly by dates, date not in the month | **moves to the last day**: the 29th, 30th and 31st appear on 28 February 2027, the 31st on 30 April |
| Two dates moving to the same day (30th and 31st) | one occurrence |
| Yearly by date on 29 February (also an anniversary) | 28 February in other years |
| Daily with interval, end date and exception | counted from the start; end date included; excluded date empty |
| Weekly, interval above 1 | weeks are counted from the week holding the start date, and weeks begin on the first-day byte. Monday and Sunday starts give different dates for the same rule |
| Weekly or monthly rule that the start date does not match | no occurrence on the start date |
| Yearly by day that the start date does not match | an occurrence **did** show on the start date, as well as on the rule's date |
| Yearly by day, "fourth" or "last" in a month with five | fourth and fifth respectively |

For a monthly or yearly interval above 1 the behaviour is Open.

### Alarm time

The stored number is **not** simply minutes before the start. Let `base` be a timed
appointment's start in minutes after midnight, or 65535 for date-only entries: events,
anniversaries, to-dos and **day notes** (appointments with attribute 0x0100, even though
their stored start time is 00:00).

```python
# decode
days, rem  = divmod(pre - base, 1440)
alarm_date = origin_date - timedelta(days)
alarm_min  = (1440 - rem) % 1440

# encode
t   = alarm_min or 1440
pre = days * 1440 + base + (1440 - t)
```

`origin_date` is the start date, or for a to-do the due or start date chosen by *alarm from*. In a repeat, it is the instance date. A sample appointment at 01:00 on 1997-11-03 stores 3765, which decodes to 10:15 on 1997-11-01. The timed-appointment and day-note cases are confirmed on emulators: Agenda showed the expected alarm date and time. Events, anniversaries and to-dos are still Code.

### Notes stored outside the entry

ER5 Agenda stores text inline when it has no rich content and is at most 128 characters. Otherwise the text stream id points to a small embedded store.

| Position in that stream | Content |
| --- | --- |
| 0 | u32 offset `R` of the root, counted from the stream start |
| R | u32 0x1000005C |
| R + 4 | pairs of u32 uid, u32 offset, for uids 0x10000063, 0x10000065, 0x10000066 |
| after the pairs | u32 0x10000064, then the text as plain text |

This is Verified on the one sample note. To import, read the text and ignore the other sections.

### To-do list stream

| Field | Type |
| --- | --- |
| entry order | cardinality count, then u32 entry ids: the manual order |
| list id | u32 |
| unique id | u32 |
| name | descriptor, at most 50 characters |
| sort order | u8: 0 manual, 1 date then priority, 2 priority then date |
| show crossed out | u8 |
| other-view settings | u32: bits 0–15 time, 16–23 priority, bit 24 show, bit 25 show crossed out |
| default: dated | u8 |
| default: days warning | u16 |
| default: show due date as | u8 |
| default: symbol | u16 |
| default: has alarm | u8 |
| default: alarm days, alarm time | u16, u16 |
| default: alarm sound | descriptor |
| default: sync status | u8 |
| default: has symbol | u8 |
| replication data | u8 status, u8 deleted, u8 count, DateTime changed |

### To-do view and Notes

**Notes has no format of its own.** A new file holds two ordinary to-do lists, and the To-do view shows each list as a page, two pages at a time. A note is a to-do entry (type 1). The View menu offers no separate Notes view.

| Setting in a new English file | To-do list | Notes |
| --- | --- | --- |
| Page | 1 | 2 |
| Sort order | 2, priority then date | 0, manual |
| Shown in other views | yes, standard position 06:00 | no |
| Default entry symbol | space | `T` |

No field marks a list as "Notes". Users can rename, delete, add and reorder lists, and the default names come from a localised blank file. Import every list the same way, under its own name. If your application separates notes from tasks, let the user choose which lists are notes; manual sort with display in other views off is only a hint.

Verified on the emulated Series 5:

- **Pages:** the page number is the list's position in the to-do list index. Moving a list changes only that order, not a field in the list.
- **Membership:** each entry names its list in *list id*, and the list's order array holds the same entries, crossed-out ones included. The two agreed in every file checked. In those files the list id also equalled the list's stream id.
- **Manual order:** a manual list is displayed in the order of the array, with position numbers. A new entry typed with an existing one selected was stored before it.
- **Sorted lists:** changing the sort order left the array unchanged. The sorting is done on screen, so the array is **not** the displayed order of a sorted list.
- **Priority then date** (observed): ascending priority; within priority 1, the dated entry, then the open undated one, then the crossed-out one.
- **Date then priority** (observed): the dated entry, then open undated entries by priority, then the crossed-out one. On an emulated 5mx a new script-written list showed the **undated** entry first, then the dated ones by start date (due − duration), then the crossed-out one. Every dated entry there was still in the future, so undated entries may sort as if due today (Open).
- **Ties:** two undated entries of equal priority were not shown in array order. The tie rule, and the order among several dates, are Open.
- **Other views:** undated to-dos of a list shown in other views appeared on the current day in Week view. Those of Notes did not.
- **Deleting a list** with entries removed it from the index and removed its entries from the clusters. The deleted-lists stream (model index 2) stayed `00`.

**To-do view settings** (root dictionary UID 0x10000233, 9 bytes):

| Field | Type | Notes |
| --- | --- | --- |
| wrap to screen | u8 | 1 on, 0 off (Verified) |
| zoom | u32 | 1125 in a new file, 1600 after one *Zoom in* (Verified; unit assumed per mille) |
| display flags | u32 | 0x1B0 in every file checked (Open) |

*View preferences* is greyed out in this view; everything else is set per list. The page last shown did not change the file, and the view reopened at page 1. The file reopened in Week view even when closed from To-do view. These settings do not affect imported data; keep the stream from the template when exporting.

Entry text works as for other entries, so long text goes in an external stream. A to-do holding an embedded object has not been tested.

### Extended data block

| Field | Type |
| --- | --- |
| marker | u32 0x110000F1 |
| global id | u32 length, bytes |
| location (likely) | u32 length, bytes; length 0 if none |
| attendee count | u32, then attendee records (not decoded) |
| creation date (likely) | Date |
| reserved | u8 0 |

This block is Code only. It looks intended for synchronisation data.

A day sketch made with the Sketch button on an emulated Series 5 had attribute 0, not 0x0800. Find drawings and other objects from the text (see [objects.md](objects.md)).

## Import and export

Build and trust the importer first. Agenda on an emulated Series 5 and Series 7 has opened files written this way (see Emulator test results). No real hardware has, so run the acceptance tests on a copy of your data first.

### Import steps

1. Check the three UIDs, the UID checksum and the header CRC. Reject a file with a non-zero `handle`, and warn on a dirty one.
2. De-frame the file, choose the TOC reference and read the TOC.
3. Read the root dictionary, then the model index (UID 0x100000F1).
4. Read each to-do list stream named by the to-do list index.
5. Read each cluster named by the cluster index. Resolve external text streams. Entries come before the extended data blocks, so a failure there must not lose them.
6. Skip entries whose deleted byte is non-zero; they have no text section (see Common entry fields). Report them.
7. Report anything unreadable by cluster and offset. Never drop data silently.

### Calendar field mapping

This mapping is a design recommendation, not part of the format.

| Agenda | Calendar application | Watch for |
| --- | --- | --- |
| Appointment | timed event | floating local time; ask the user for a time zone. Allow an end equal to the start: an earlier study of a private diary reported two such appointments (not checked here) |
| Day note (appointment, attribute 0x0100) | all-day or multi-day event | one-day notes in the samples store the same start and end date, both 00:00; multi-day notes are Open |
| Event | all-day event | end date appears inclusive; many calendars want exclusive |
| Anniversary | yearly all-day event | keep base year to show age or elapsed years |
| To-do | task or reminder | undated to-dos; start = due − duration |
| To-do list (including Notes) | task list or category | keep page order, entry order and sort mode |
| Entry text | title, and notes | first line as title, the full text as notes |
| Alarm | reminder at an absolute time or offset | decode with the Alarm time formula |
| Crossed out | completed task; for events, a flag | to-dos carry the completion date |
| Tentative | tentative status |  |
| Sync status private or restricted | private or confidential class |  |
| Last changed | modification date |  |
| Symbol | tag or prefix | no standard equivalent |

Store each entry's original id, unique id, attributes and unmapped fields with the imported item. That makes re-export faithful. Do not use the unique id alone as a key, because one sample file repeats four of them.

### Recurrence mapping (iCalendar RRULE)

| Agenda type | RRULE |
| --- | --- |
| daily | `FREQ=DAILY` |
| weekly | `FREQ=WEEKLY;BYDAY=…;WKST=…` (WKST from the first-day byte) |
| monthly by dates | `FREQ=MONTHLY;BYMONTHDAY=…` |
| monthly by days | `FREQ=MONTHLY;BYDAY=1MO,3WE,-1SU` |
| yearly by date | `FREQ=YEARLY` |
| yearly by day | `FREQ=YEARLY;BYMONTH=m;BYDAY=nXX` (week 4 maps to −1) |

Plain rules differ from the Psion in short months. For a single date D of 29 to 31 use
`FREQ=MONTHLY;BYMONTHDAY=28,…,D;BYSETPOS=-1`; for 29 February use
`FREQ=YEARLY;BYMONTH=2;BYMONTHDAY=-1`. Several dates including late ones need separate
rules or expanded entries.

Add `INTERVAL`, add `UNTIL` unless *forever* is set, and turn exception dates into `EXDATE`. A moved instance is likely a separate entry, so import it as an ordinary one. *Next only* has no RRULE equivalent. Rules a calendar cannot express in Agenda terms, such as `COUNT` or `BYSETPOS`, need converting to an end date or expanding into single entries.

### Apple Calendar (EventKit)

The rules above are written as iCalendar text. EventKit cannot hold all of them. These
limits come from Apple's headers and documentation; none of the constructions here has
been tested with saved events.

| Limit | Effect |
| --- | --- |
| The week start (`firstDayOfTheWeek`) is read-only | `WKST` cannot be set. Where it changes the dates (weekly, interval above 1), use one series per weekday, each starting on its own first Psion date |
| One recurrence rule per event or reminder | Separate rules need separate series |
| Days of the month apply to monthly rules only | The yearly 29 February rule above cannot be used. Try a monthly rule with interval 12 × N, day -1, starting in February |
| Months of the year apply to yearly rules only | A monthly rule cannot be limited to certain months |

For several dates that include 29 to 31, check that separate series never give the same
date twice, including in leap years and with intervals above 1. Where that cannot be
expressed, expand into single events over a finite range. Save each construction, read the
events back and compare them with [Occurrence rules](#occurrence-rules).

To export again, record which series belong to one Psion entry, how many there are, and the
original start date.

### Export strategy

Start from a template: a blank Agenda file created on the target Psion. It supplies the settings streams, formatting layers, default to-do lists and the right version number. [`samples/epoc32/agenda/S5_BLANK`](../../samples/README.md#epoc32-agenda) is one from an English ROM 1.01(145).

Do not use a file that already holds data as a template unless every old cluster, to-do list entry and text stream is removed. Replacing only the indexes leaves the old entries inside the file.

**Write one paragraph per entry.** Divide lines with a line break (0x07), and use the paragraph mark (0x06) only at the end. Text holding a second paragraph, inline or in its own stream, shows in Week view, but opening its day in Day view closed Agenda on the emulated 5mx (E32USER-CBase 21).

**Never write an alarm on a crossed-out entry.** Agenda on the 5mx did not open a file with both attributes 0x0001 and 0x0010 on one entry, though every field was valid. When you cross out an entry with an alarm it says "Crossed out entries cannot have alarms. The alarm will be cancelled". Every other mix of repeat, crossed out, year view, alarm, symbol and tentative opened, for every entry type.

For repeats, write exactly one first-day bit (use Monday = 1 if the source has none), never an empty days or date mask, and set the start date to the first date the rule matches.

1. Load every template stream, keyed by TOC index.
2. Allocate new indexes for clusters and any extra to-do lists, with generation 0. Use a new list's stream id as its list id.
3. Group entries by category and split into clusters of at most 16.
4. Give each entry id `(slot << 28) | clusterStreamId`, and a new unique id.
5. Add to-do ids to their list's order array.
6. Rewrite the cluster index, to-do list index, highest unique id and the three recent-cluster ids.
7. Write a fresh, compact store ([container.md](container.md#writing-a-permanent-store)).

Keep stream ids below 0x10000000 so they fit the entry id. Write text inline with both flags 0 when it is 128 bytes or fewer. Never write longer text inline: a 200-character inline title crashed Agenda (E32USER-CBase 46). Put longer text in its own stream instead: clear attribute 0x0008, write inline flag 0 followed by the u32 stream id, and fill the stream with u32 4, u32 0x1000005C, the pairs (0x10000063, 0), (0x10000065, 0), (0x10000066, 0), then u32 0x10000064 and the text as a counted descriptor, ending in 0x06. This opened correctly on the Series 7 emulator at 250 and 600 characters. Omit extended data and leave attribute 0x1000 clear. Set 0x0008 for inline text; set 0x0002, 0x0010 and 0x0080 exactly when those fields are written. Set 0x0004 when a repeat has exceptions.

End every text with 0x06. Encode as Windows-1252 and replace unsupported characters visibly. Reject dates outside 1980-01-01 to 2100-12-31.

### Writing the store

See [Writing a permanent store](container.md#writing-a-permanent-store).

## Verification and open questions

The reader has been checked on SDK sample files from the ER5 release and on files saved by Agenda on an emulated Series 7 and an emulated Series 5 (ROM 1.01(145)). Nothing has been tested on real hardware.

### Reference code

These are in [`tools/epoc32/`](../../tools/epoc32).

| File | Purpose |
| --- | --- |
| `psion_agenda.py` | reads the container, to-do lists, clusters, entries, external notes and alarms |
| `psion_agenda_rewrite.py` | rebuilds the container and checks that it reads back identically |
| `psion_agenda_write.py` | writes new entries and to-do lists of every type into a blank file |
| `psion_objects.py`, `psion_sheet.py`, `psion_view.py` | embedded objects: read, view, print, PDF ([objects.md](objects.md)) |

### What has been checked

| Check | Result |
| --- | --- |
| Entries in `AGNTEST` | 25 read: appointments, to-dos and anniversaries; no events |
| Bytes left over in clusters and to-do lists | none |
| List order arrays against each to-do's list id | agree in `AGNTEST` and the emulated Series 5 files |
| Entry id and cluster category rules | hold for all 25 entries |
| Empty `AGNDEFS` files (9 copies) | read; two to-do lists each |
| Store round trip | all sample files read back identically after rewriting |
| Files written for or by a real device | emulated Series 5 and Series 7, see below; real hardware not tested |

### Emulator test results

Run on 29 November 2026 with the Series 7 (EPOC Release 5) emulator at joehaines.com/psion.

| Test | Result |
| --- | --- |
| Open a rewritten, compact copy of an SDK sample | Opened. The entries, to-do lists, anniversaries and an embedded Word object that were checked matched the reader |
| Decode a file created in Agenda | Timed appointment with alarm, day note, fortnightly repeat, to-do and anniversary all decoded as entered. Model version 01 01 90 00 |
| Open a script-written file | Accented characters (é £ € ü), tentative, crossed out, symbol, one-day and two-day events, anniversary and to-dos displayed correctly |
| Alarm on a timed appointment | Dialog showed the written date and time |
| Weekly repeat on two days with an exception | Shown on the right days; the excluded date was empty |
| Monthly by dates and by days | The 13th appeared (the 31st was not viewed). A last-Friday rule showed Last, Friday in the repeat dialog |
| Inline text of 128 characters | Displayed in full |
| Inline text of 200 characters | Agenda crashed; moving that entry to another date stopped the crash on the original week |
| External text of 250 and 600 characters | Opened. The 600-character entry was crossed out and saved on the Psion with all its text intact |
| Add an entry on the Psion to a script-written file | Saved; decoded with the new entry and the earlier ones |

**Series 5 results**, 30 November 2026: ROM 1.01(145), English, run in the command-line build of the same emulator. Agenda saved a new file (model version 01 01 54 00) that the reader decoded with no code changes: timed appointment and day note with alarms, fortnightly repeat with one date removed, to-do with due date and priority, anniversary, three-day event and a long entry. Agenda stored the long entry (200 characters typed; the entry dialog took no more) in an external text stream. These entries carried no extended data (attribute 0x1000 clear). A native day note alarm used base 0xFFFF, as this spec describes.

A rewritten copy and a script-written file also opened. The checked items displayed correctly, including both alarm dialogs, the weekly exception, the monthly 31st, last Friday, and external text of 250 and 600 characters. After the 600-character entry was crossed out and saved, all its text was intact. **The euro sign did not display** (é £ ü did). ROM 1.00(113) showed a blank screen in this emulator, so it was not run; its stored blank Agenda file is identical in all 22 data streams to the one in ROM 1.01(145).

**Repeat tests**, 30 November 2026, same emulated Series 5: five repeat types created
in Agenda decoded as entered, and script-written rules gave the results under
[Occurrence rules](#occurrence-rules).

### Sample file to create

Make one new Agenda file on the Psion. Use the date as part of each title so results are easy to match, and note down what you entered.

1. A timed appointment, one spanning two days, and a day note.
2. A one-day event and a multi-day event.
3. An anniversary with a base year, showing both base year and elapsed years.
4. To-dos: undated, dated with a duration, crossed out, and priorities 1 and 3, across two lists you name.
5. One of each repeat type, including a weekly rule on two days, a monthly rule on the 1st and 31st, and a "last Friday" rule.
6. A repeat with one deleted instance, one moved instance and an end date.
7. Alarms on a timed appointment, a day note, an event and a to-do, with a non-default sound.
8. Notes of exactly 128 and 129 characters, one with bold text, and one containing `é £ €`.
9. A tentative entry, a crossed-out appointment and an entry with a symbol.

Also keep a copy of a completely empty Agenda file from the same machine.

### Acceptance tests for the coding agent

- The importer reads the sample file with no bytes left over and matches your notes.
- Import, export and import again gives the same calendar data.
- The exported file opens in Agenda on the device or an emulator, on a **copy** of your data.
- On the device, add and edit an entry in the exported file, save, reopen and import it again.
- Corrupt, truncated and non-Agenda input fails with a clear message.

### Open questions

| Question | How to settle it |
| --- | --- |
| Does a Series 5 on real hardware, or on other ROM versions, use the same layouts? | yes on the emulated ROM 1.01(145); read a sample from a real machine |
| Character set | é £ ü display on both emulators; € displayed on the Series 7 but not the Series 5, so replace it (for example with EUR) when exporting to a Series 5 |
| Inline style data (style flag non-zero) | an entry with a paragraph style. Inline markup is decoded: it is the Word formatting layout, as the earlier lead suggested |
| Day note dates, times and alarm base | confirmed on the emulated Series 5: day note alarm base 0xFFFF, dialog showed the written time |
| Monthly and yearly intervals above 1; weekly first-day bits 8 and 16; an empty monthly-by-days mask | exception cases |
| How a moved repeat instance is stored | exception sample |
| When Agenda keeps a deleted entry, and the change count | a file synchronised with PsiWin, before and after deleting; the deleted layout itself is verified |
| Frame word when no stream crosses; pending TOC deltas | large or recently edited files |
| Whether Agenda accepts a rewritten, compact store | yes on the Series 5 and Series 7 emulators; check on real hardware |

