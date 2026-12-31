# EPOC versions and devices

Psion's operating system was called EPOC, and it came in two generations that share nothing
at the file level. This repository is organised by that split:

| Generation | Also called | Processor | Documents | Formats in this repository |
| --- | --- | --- | --- | --- |
| **EPOC16** | SIBO (the name EPOC16 was given afterwards) | 16-bit NEC V30 (8086 class) | [docs/epoc16/](epoc16/README.md) | Agenda, Data, Word, Sheet |
| **EPOC32** | EPOC Release 1 to 5 (ER1 to ER5); renamed Symbian OS from v6 | 32-bit ARM | [docs/epoc32/](epoc32/README.md) | Agenda, Data, Word, Sheet, Sketch, Record, embedded objects |

A format document applies to every device of its generation **that has the application**,
unless it says otherwise. How far each device has actually been checked is in the last
column of each table.

## EPOC16 devices

EPOC16 has no numbered releases; each machine has its own ROM versions.

| Device | Year | Format notes | Checked here |
| --- | --- | --- | --- |
| Psion Series 3 | 1991 | Agenda uses the **original Series 3 layout** ([agenda-series3.md](epoc16/agenda-series3.md)); Data and Word as the 3a (assumed). Sheet was not built in | Emulated, ROM 1.91f (Agenda) |
| Psion Series 3a | 1993 | All four formats | Emulated, ROM 3.40f (Agenda, Data, Word, Sheet) |
| Psion Series 3c | 1996 | As the 3a; Agenda adds an entry-code record | Emulated, ROM 5.20f (Agenda) |
| Psion Siena | 1996 | As the 3a | Not checked |
| Psion Series 3mx | 1998 | As the 3a; Agenda blank files hold built-in entry codes | Emulated, ROM 6.16f (Agenda) |
| Psion Workabout | 1995 | Uses the same file formats where it has the applications (assumed) | Not checked |
| Psion MC series laptops, HC industrial range | 1989 to 1991 | EPOC16 machines with different built-in applications | Not covered |

## EPOC32 devices

| Release | Devices | Year | Format notes | Checked here |
| --- | --- | --- | --- | --- |
| ER1 | Psion Series 5 (ROM 1.0) | 1997 | Same layouts as ER5 in every sample compared | Emulated Series 5, ROM 1.01(145); Data files from a real Series 5 |
| ER2 | none (never published) | | | |
| ER3 | Psion Series 5 (ROM 1.1); Geofox One (some sources say ER4) | 1997 to 1998 | Assumed as ER5 | Not checked separately |
| ER4 | Oregon Scientific Osaris (the only ER4 device) | 1999 | Assumed as ER5 | Not checked |
| ER5 | Psion Series 5mx and 5mx Pro, Ericsson MC218 (a rebadged 5mx), Psion Revo and Revo Plus (Diamond Mako in the US), Psion Series 7, Psion netBook, Psion netPad | 1999 to 2001 | The reference release: the SDK used for this work is ER5 | Emulated Series 5mx (ROM 1.05(260)) and Series 7; Word files from a real netBook |
| ER5u | Ericsson R380 | 2000 | Unicode build: text is stored as UTF-16 (Text16), so the 8-bit text rules here do not apply | Not covered |
| Symbian OS 6 and later | Nokia 9210 and later phones | 2001 onwards | Different applications | Not covered |

Points to note:

- The Agenda model version inside the file is not the EPOC release: files from the
  emulated Series 5 store model version 1.1.84, and files from the Series 7 1.1.144. Both
  read with the same rules. See [epoc32/agenda.md](epoc32/agenda.md).
- The **euro sign** did not display in Agenda on the emulated Series 5, but did on the
  Series 7. Replace it when writing for an early Series 5.
- The EPOC32 Word format is the same on every ER5 machine: the emulated 5mx gave the same
  verdict as a real netBook on the files tested.
- Nothing has been tested on an ER3 or ER4 machine, a Revo, an MC218, a netPad or a Geofox
  One. Reports from owners are welcome.

## Choosing a format document

| You have | Look at the first 16 bytes | Read |
| --- | --- | --- |
| `.AGN` from a Series 3a, 3c, 3mx or Siena | `AgendaFileType*` | [epoc16/agenda.md](epoc16/agenda.md) |
| `.AGN` from an original Series 3 | `OPLDatabaseFile`, with an Agenda settings subrecord | [epoc16/agenda-series3.md](epoc16/agenda-series3.md) |
| `.DBF` (Data) | `OPLDatabaseFile` | [epoc16/data.md](epoc16/data.md) |
| `.WRD` | `PSIONWPDATAFILE` | [epoc16/word.md](epoc16/word.md) |
| `.SPR` | `SPREADSHEET` | [epoc16/sheet.md](epoc16/sheet.md) |
| An EPOC32 file (usually no extension) | UID1 `0x10000050` or `0x10000037` | [epoc32/container.md](epoc32/container.md), then the application by UID3 |

The EPOC release history above follows public sources, chiefly the Wikipedia article on
EPOC and Symbian's own release naming; ROM-to-release details for the early Series 5 are
not certain.
