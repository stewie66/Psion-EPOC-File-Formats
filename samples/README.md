# Samples

Every file here was made for this project: in Psion applications on an emulator, on the
owner's real Psion Series 5, or written by script and then opened in the Psion application.
They contain the default settings that Psion software puts in a new file. No Psion ROM, SDK
file or third-party document is included. Treat every file as binary.

Run `sh tests/run_all.sh` to decode them all.

## EPOC32 Agenda

`samples/epoc32/agenda/`. Files with no extension, as they were on the emulated Series 5
memory card. Format: [docs/epoc32/agenda.md](../docs/epoc32/agenda.md).

| File | Origin | Entries |
| --- | --- | --- |
| `S5MX_FORMATTED` | Made on an emulated Series 5mx from `S5_BLANK`: a plain entry, an entry with a bold word, and a deleted entry | 2 |
| `S5_BLANK` | New file created on the emulated Series 5 (English, ROM 1.01(145)): template for export | 0 |
| `S5_NATIVE_REPEATS` | Five repeats created in Agenda | 5 |
| `S5_TYPED` | Created and saved by Agenda | 7 |
| `S5_OBJECTS` | One entry with Word, Sheet, Sketch and Record objects, and one day sketch | 2 |
| `S5_TODO` | Three to-do lists in changed page order, manual order, priorities, a dated and a crossed-out to-do | 8 |
| `S5_SCRIPT` | `S5_TYPED` plus 16 script-written test entries; opened in Agenda | 23 |
| `S5_SCRIPT_SAVED` | `S5_SCRIPT` after crossing out the 600-character entry and saving in Agenda | 23 |

### Expected contents of `S5MX_FORMATTED`

Made on 9 December 2026 in the web emulator's Series 5mx, from `S5_BLANK`.

| Entry | Date | Details |
| --- | --- | --- |
| `Plain entry` | 8 Dec 2026, 09:00 to 10:00 | plain inline text |
| `Bold word` | 9 Dec 2026, 09:00 to 10:00 | "word" bold, stored as inline formatting |
| (deleted) | 13 Dec 2026 | typed `Delete me`, deleted on the 5mx; not in the file |

### Expected contents of `S5_NATIVE_REPEATS`

All are 09:00 appointments repeating every 1, forever.

| Entry | Start | Rule |
| --- | --- | --- |
| `wk` | 5 Jul 2027 | weekly on Monday, week starts Monday |
| `md` | 6 Jul 2027 | monthly on the 6th |
| `mw` | 7 Jul 2027 | monthly, first Wednesday |
| `yd` | 8 Jul 2027 | yearly, second Thursday of July |
| `da` | 14 Jul 2027 | daily |

### Expected contents of `S5_OBJECTS`

| Object | Contents |
| --- | --- |
| Word (shown as an icon) | "hello **bold**", "*ital* und" (und underlined), "right" |
| Sheet | A1 `item` (bold), B1 `qty`, C1 15; `tea` 125; `milk` 3; B4 `=SUM(B2:B3)` showing 128 |
| Sketch | the word "sketch" |
| Record | about 21.6 seconds of silence |
| Day sketch, 1 Dec 2026 | the word "day" |

### Expected contents of `S5_TODO`

All to-dos were made on 30 November 2026. To-do view wrap is off and zoom is 1600.

| Page | List | Sort | Entries in stored order |
| --- | --- | --- | --- |
| 1 | To-do list | date then priority | `t1` (crossed out), `m1`, `t2`, `p3` (priority 3), `p2` (priority 2), `d1` (due 30 Nov, 5 days, shown as date) |
| 2 | c | priority then date | none |
| 3 | Notes | manual | `n2`, `n1` |

On screen page 1 showed `d1`, `t2`, `m1`, `p2`, `p3`, `t1`.

### Expected contents of `S5_TYPED`

| Entry | Date | Details |
| --- | --- | --- |
| `timed` | 29 Nov 2026, 09:00 to 10:00 | alarm 28 Nov at 17:45 |
| `daynote` | 28 Nov 2026 | alarm 27 Nov at 07:30 |
| `repeat` | from 27 Nov 2026, 09:00 to 10:00 | every second Friday, no end; 11 Dec removed |
| `todo` | due 20 Dec 2026 | priority 3 |
| `anniv` | 20 Dec | base year 2026 |
| `event` | 20 to 22 Dec 2026 | symbol E |
| `long abc...` | 14 Dec 2026, 09:00 to 10:00 | 200 characters, external text stream |

The script-written entries are mostly dated March 1998. They include a euro sign,
which the Series 5 did not display.

## EPOC32 Data

`samples/epoc32/data/`. Format: [docs/epoc32/data.md](../docs/epoc32/data.md); expected
values are checked by `tests/check_samples.py`.

| Folder | Origin |
| --- | --- |
| `real-device/` | Made on a real Series 5: value types (`types.dat`), accented text (`unicode.dat`), Yes/No position (`yn_first.dat`, `yn_last.dat`, `two_yn.dat`), a deleted entry (`deleted.dat`), a 408-character memo (`longtext.dat`) |
| `emulator/` | Made in Data on the emulated Series 5mx while the format was decoded; see [data-notes.md](../docs/epoc32/data-notes.md) |
| `writer-generated/` | Written by script to the specification, then opened in Data on the emulated 5mx: `EMPTY`, `BOOKS`, `CONTACTS`, `MEMOS`, `EDITED`, `MANY` (40 entries, three clusters) |
| `data-resaved/` | Written files after Data added an entry (`BOOKS-saved-by-data`) or saved memos (`MEMOS-saved-by-data`) |

## EPOC32 Sheet

`samples/epoc32/sheet/`. Graphs made in Sheet on the emulated Series 5mx from the same four
rows of data (Fruit, Qty, Cost): `Fruit_graph` (column), `Fruit_pie`, `Fruit_line`. Format:
[docs/epoc32/sheet.md](../docs/epoc32/sheet.md#graphs).

EPOC32 Word, Sheet, Sketch and Record objects are also inside `epoc32/agenda/S5_OBJECTS`.

## EPOC16 Agenda

`samples/epoc16/agenda/`. Formats: [agenda.md](../docs/epoc16/agenda.md) (3a family) and
[agenda-series3.md](../docs/epoc16/agenda-series3.md) (original Series 3).

| File | Machine | Contents |
| --- | --- | --- |
| `S3A_BLANK.AGN` | 3a | New agenda created on the machine: template for export |
| `S3A_TYPED.AGN` | 3a | Entries typed in Agenda, including edits, deletions and a password memo (test text) |
| `entries.json` | | Input used to make the next file |
| `S3A_SCRIPT.AGN` | 3a | Written by the reference code and opened on the machine |
| `S3C_SAVED.AGN` | 3c | `S3A_SCRIPT.AGN` after the 3c added an entry and saved it |
| `S3_BLANK.AGN` | Series 3 | New agenda created on the machine: template for export |
| `S3_TYPED.AGN` | Series 3 | Entries typed in Agenda (some titles do not match their repeat type) |
| `entries-series3.json` | | Input used to make the next file |
| `S3_SCRIPT.AGN` | Series 3 | Written by the reference code and opened on the machine |

## EPOC16 Data

`samples/epoc16/data/`, emulated Series 3a. Format: [docs/epoc16/data.md](../docs/epoc16/data.md).

| File | Contents |
| --- | --- |
| `S3DATA.DBF` | Three entries typed into Data's default labels |
| `S3EDIT.DBF` | `S3DATA.DBF` with a fourth entry written by script; opened in Data. Its note text was changed afterwards, keeping its length |
| `S3BOOKS.DBF`, `S3CONT.DBF` | EPOC32 Data samples converted by script; opened in Data |

## EPOC16 Word

`samples/epoc16/word/`, made in Word on the emulated Series 3a with
`tools/emulator/make-series3-samples.js`. Format: [docs/epoc16/word.md](../docs/epoc16/word.md).

| File | Contents |
| --- | --- |
| `S3BASIC.WRD` | Heading A title, Heading B, body text, a bulleted paragraph, bold and italic emphases, a tab |
| `S3OUTLN.WRD` | Styles Level1 and Level2 with outline levels 1 and 2 |

## EPOC16 Sheet

`samples/epoc16/sheet/`, typed into Sheet on the emulated Series 3a with
`tools/emulator/make-series3-sheet.js`. Format: [docs/epoc16/sheet.md](../docs/epoc16/sheet.md).

| File | Contents |
| --- | --- |
| `S3TRY.SPR` | A small table with a sum |
| `S3OPS.SPR` | Every operator |
| `S3FUNCS.SPR` | The functions |
| `S3ALIGN.SPR`, `S3NUMALN.SPR` | Text and number alignment |
