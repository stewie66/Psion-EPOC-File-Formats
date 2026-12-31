# Testing log

What was tested, on which machine, and with what result. Methods are described in
[approach.md](approach.md); the devices and ROMs in [devices.md](devices.md). Dates are 2026.

**Real hardware:** Data files made on a real Series 5, and Word files opened on a real
netBook. Everything else was tested on emulators.

## EPOC32

### Agenda

Emulated Series 7 (browser emulator, 29 November) and Series 5 ROM 1.01(145) (command-line
build, 30 November).

| Test | Result |
| --- | --- |
| Decode files created and saved in Agenda (Series 5 and Series 7) | Every entry read with no code changes: timed appointments and day notes with alarms, repeats with removed dates, to-dos, anniversaries, multi-day events, a long entry in an external text stream |
| Open a rewritten, compact copy of a file | Opened; checked entries matched |
| Open script-written files | Entries, repeats, accents (é £ ü), tentative, crossed out, symbols, events, anniversaries and to-dos displayed correctly |
| Alarm dialogs (timed appointment and day note) | Showed the written date and time |
| Weekly exception, monthly 31st, last Friday | Displayed correctly |
| Inline text of 128 characters | Displayed |
| Inline text of 200 characters | **Agenda crashed** (E32USER-CBase 46); text over 128 bytes must go in its own stream |
| External text of 250 and 600 characters | Opened; the 600-character entry was crossed out and saved with its text intact |
| Euro sign | Displayed on the Series 7, **not** on the Series 5 |
| Repeat rules made in Agenda (daily, weekly, monthly by dates and by days, yearly by day) | Decoded as entered (`S5_NATIVE_REPEATS`) |
| Weekly first-day byte 1, 2, 4, 32, 64 | Opened |
| Weekly first-day 0, 3, 6, 7, 128; empty weekly days; empty monthly date mask | **Corrupt** message: the whole file is rejected |
| Short months, 29 February, intervals, start dates not matching the rule | See "Occurrence rules" in [epoc32/agenda.md](epoc32/agenda.md#occurrence-rules) |
| To-do view: zoom, wrap, toolbar, list order, sort orders, manual insert, list delete | Stream changes recorded in [epoc32/agenda.md](epoc32/agenda.md#to-do-view-and-notes) |
| Embedded Word, Sheet, Sketch and Record objects and a day sketch made in Agenda | Decoded; contents matched what was typed (`S5_OBJECTS`) |

Real Series 5 diary (68 KB, model 01015400, not included) and emulated Series 5mx (web
emulator driven with Playwright), 3 and 9 December 2026, for Agendex.

| Test | Result |
| --- | --- |
| Real diary, 239 live and 50 deleted entries | Every cluster read exactly once deleted entries were read without a text section |
| 69 embedded Word memos in the real diary | All decoded |
| Bold word typed in an entry on the 5mx (Ctrl+B in the entry dialog) | Stored inline with the markup flag set, in the Word formatting layout; read exactly (`S5MX_FORMATTED`) |
| Entry deleted on the 5mx, file saved | Removed from the file, no deleted record left |
| New entries on the 5mx | Carry extended data (attribute 0x1000) |

Emulated Series 5mx ROM 1.05(260), 31 December 2026, files written by `psion_agenda_write.py`.

| Test | Result |
| --- | --- |
| Nine files, 351 entries: every entry type, repeat type, option and alarm sound, inline formatting, text of 127 to 1,500 characters | Read back exactly, and all open in Agenda; the main dates and views were checked |
| Every mix of repeat, crossed out, year view, alarm, symbol and tentative, for each entry type | Opens, except crossed out with an alarm |
| Crossed out **and** alarm on one entry | Agenda does **not open** the file. Crossing out an entry with an alarm in Agenda warns that the alarm will be cancelled |
| Alarms ringing | Not tested |
| Entry text with two paragraphs (0x06), inline and in its own stream | Week view shows it; Day view **crashes** (E32USER-CBase 21). With a line break (0x07) instead, both work |
| Exception dates in date order, low-byte order and descending order | Only low-byte order excludes every date; seven dates removed in Agenda were stored in that order |

### Data

Emulated Series 5mx ROM 1.05(260) and a real Series 5, 2 to 6 December.

| Test | Result |
| --- | --- |
| Real-device files: value types, accented characters, two Yes/No fields, long text, deletion | Decoded; rules confirmed (`samples/epoc32/data/real-device/`) |
| 22-column emulator file (the "dt3 anomaly") | Resolved by the interleaved-bitmap rule; every sample decodes |
| Written files: empty, books, contacts, memos, edited, 40 entries in three clusters | All open in Data with every entry ([screenshots](images/epoc32/)) |
| Data adds an entry to a written file and saves | Saved; reads back with the new entry and the old ones (`data-resaved/BOOKS-saved-by-data`) |
| Memo threshold | Data keeps 200 characters inline and stores 408 out of line; written inline memos of 255 bytes and out-of-line memos of 300 and 600 characters open |
| Blank number, float and date | Data fills new entries with −100 and today's date; these are values, not blank markers |

### Word

Emulated Series 5mx (web emulator, 5 December) and a real netBook.

| Test | Result |
| --- | --- |
| Written file with one character run per paragraph | **Corrupt** on a real netBook, and on the emulated 5mx |
| The same document with shared paragraph types | Opens with its headings and styles |
| Word file saved on a netBook | Opens on the emulated 5mx |
| Third-party netBook documents rewritten with 1, 2 and 53 objects copied back | Open, Sketches showing |
| Psion's example Report and CV rewritten with unchanged headers and footers | Open; saving again gives the same bytes |
| Reading 358 sample documents | 357 decode; the other is password protected |

### Sheet

Emulated Series 5mx (web emulator, December).

| Test | Result |
| --- | --- |
| 22 genuine worksheets (11 netBook examples, 11 third-party) | Every formula decodes and re-encodes to the same bytes; recalculation gives the stored results (apart from NOW and TODAY) |
| Written new worksheet; edited worksheets with a changed value, inserted row, new text, bold cells, new formulas | Open in Sheet |
| Formula list out of sorted order; names in ascending order | **Corrupt** |
| Formula typed in Sheet and saved | Same file as a writer following the rules, apart from cursor and scroll state |
| A 475-cell test workbook using every format and most functions | Opens; Sheet's recalculated values match an independent recalculation |
| Dates entered in Sheet | Day 0 is 30 December 1899 (psiconv's 31 December is a day out) |
| Graphs of each type made in Sheet | Decoded (`samples/epoc32/sheet/Fruit_*`) |

### Sketch, Record and embedded objects

| Test | Result |
| --- | --- |
| Sketches | 43 of 43 standalone and 312 embedded in Word files decode |
| Recordings | 522 of 523 decode (one unrecognised layout); the emulator recording was silent, so playback was not checked by ear |
| Colour palettes | Not compared with a colour machine |

## EPOC16

### Agenda

Command-line builds of the emulator cores, 30 November.

| Machine | Test | Result |
| --- | --- | --- |
| Series 3a ROM 3.40f | Create every entry type, alarm, memo, password memo, styles, all repeat types, deleted and crossed-out occurrences, a second to-do list | Every record decoded as entered |
| Series 3a | Blank agenda | 227 bytes: record types 9, 11, 12, 13 |
| Series 3a | Open a script-written file (`S3A_SCRIPT.AGN`) | Entries, accents, styles, alarm, memo and lists displayed as written |
| Series 3a | Monthly 31st in short months; 29 February in other years | Last day of the month; 28 February |
| Series 3a | *Save as* of the script file | All entries identical; repeat positions rewritten |
| Series 3a | Titles | 254 characters typed and displayed; a 255-character scripted title did not display |
| Series 3c ROM 5.20f | Open `S3A_SCRIPT.AGN`, add an entry, save | Opened; saved as `S3C_SAVED.AGN` with default symbols changed to 0 and an entry-code record added. The 3a then opened it |
| Series 3mx ROM 6.16f (31 December 2026) | Blank agenda | 322 bytes; a type 8 record holds seven entry codes |
| Series 3mx | Eight script-written files, 232 entries: every mix of repeat, crossed out, year view, alarm and memo, styles, styled memos, seven lists | Read back exactly, and all open in Agenda; the main dates and views were checked |
| Series 3mx | Cross out an entry with an alarm, save | The alarm block is kept, the bell is not shown |
| Series 3 ROM 1.91f | Create appointments, day notes, to-dos and all six repeat types; blank file; script-written files | Decoded as entered; 45-byte blank file; script-written entries displayed |
| Reference code | 60,000 randomly corrupted files | No unexpected exceptions |

### Data

Emulated Series 3a (web emulator, 6 December).

| Test | Result |
| --- | --- |
| A file made in Data with three entries (`S3DATA.DBF`) | Decoded; written back unchanged, byte for byte the same |
| A written entry added to that file; EPOC32 book list and contacts converted | All open in Data with every entry counted ([screenshots](images/epoc16/)) |

### Word

Emulated Series 3a (web emulator, December).

| Test | Result |
| --- | --- |
| Basic and outline samples made in Word | Decoded ([screenshots](images/epoc16/)) |
| The outline sample written back; EPOC32 documents converted | Open with their styles, bold, italic, underline and indents |
| 21 genuine third-party files | All read |

### Sheet

Emulated Series 3a (web emulator, December).

| Test | Result |
| --- | --- |
| Worksheets typed in Sheet: operators, functions, alignment | Every token identified (`samples/epoc16/sheet/`) |
| 72 genuine worksheets | All read; unchanged files write back byte for byte |
| Formulas translated from EPOC32 and written | Recalculated in Sheet to the same results, with the exceptions listed in [epoc16/sheet.md](epoc16/sheet.md#writing) |

## Not tested anywhere

- ER3 and ER4 machines, Revo, MC218, netPad, Geofox One, Osaris.
- Series 3mx, Siena and Workabout.
- Alarms actually sounding.
- Very large or heavily edited files.
- Everything marked **Open** or **O** in the format documents.
