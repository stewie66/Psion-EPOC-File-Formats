# Acknowledgements

## How this work was done

The research, reverse engineering, reference code, tests and documentation in this
repository were produced by **Claude**, an AI model made by Anthropic, working at the
direction of the repository owner, Stewart Dunn. He also made the real-device samples on his
own Psion Series 5 and tested files on a real netBook. The work has not been independently
reviewed; check anything that matters against your own data. See
[docs/approach.md](docs/approach.md).

## Use of other people's work

**This project builds on the work of others.** Many people documented Psion file formats
before us, through Psion's own published notes, the EPOC SDK, and independent projects
such as psiconv, OpoLua and the Psionics files. We have used information from their work
throughout this repository: as starting points for layouts, to name fields, and to
cross-check our own findings. Where a fact came from someone else's work, it is credited
below. Our own contribution is the testing on emulators and real devices, the corrections
and additions that testing produced, the writing rules, the samples and the reference
tools. We copied facts, not text or code, except for the colour palettes from OpoLua, used
under its MIT licence ([NOTICE.md](NOTICE.md#opolua)).

### Where other people's work was used

| Format document | Prior work used |
| --- | --- |
| [EPOC16 container](docs/epoc16/container.md) | Psion's `DBF.FMT` notes (via doc.psion.info and the Psionics files): the database file header and record framing |
| [EPOC16 Agenda, Series 3a family](docs/epoc16/agenda.md) | Psion's `AGENDA3A.FMT`: the record types and layouts this document tests and extends. `WORD.FMT`: memo text, styles and the password structure. PsiConnect: cross-check of the memo layout and date base |
| [EPOC16 Agenda, original Series 3](docs/epoc16/agenda-series3.md) | Psion's `AGENDA.FMT` and the "Psion Agenda file format" page at doc.psion.info: the entry records and settings |
| [EPOC16 Data](docs/epoc16/data.md) | Psion's `DBF.FMT`: the container and record types |
| [EPOC16 Word](docs/epoc16/word.md) | Psion's `WORD.FMT` notes: the style and emphasis records. Psion Series 3c User Guide: outline levels |
| [EPOC16 Sheet](docs/epoc16/sheet.md) | Lotus 1-2-3's published conventions (format byte, functions, date numbers), which Psion's Sheet follows. Psion Series 3c User Guide: functions and number formats |
| [EPOC32 container](docs/epoc32/container.md) | OpoLua (`database.lua`, `crc.lua`): an independent implementation of the permanent file store and checksums. psiconv's notes: the file header and UID checksum. The ER5 SDK's headers and `ESTOR.DLL`: TOC selection and cardinality encoding |
| [EPOC32 Agenda](docs/epoc32/agenda.md) | No earlier description of the records was found. Field names and bit meanings come from the ER5 SDK's `AGM*.H` headers, record order from its `AGNMODEL.DLL`, and test files from its samples |
| [EPOC32 Data](docs/epoc32/data.md) | The Symbian DBMS headers in the SDK: column types and the database layout. psifiles: cross-check |
| [EPOC32 Word](docs/epoc32/word.md) | psiconv's Word notes and the SDK's format notes (`sysdoc/cpp/docform`): streams, formatting and styles, which this document corrects and extends. SDK headers `TXTETEXT.H`, `FLDDEF.H` and `FLDBLTIN.H`: control codes and fields |
| [EPOC32 Sheet](docs/epoc32/sheet.md) | psiconv's Sheet notes: the function table and the formula and name layouts (its date base proved a day out). Psion Series 5mx User Guide |
| [Embedded objects, Sketch, Record](docs/epoc32/objects.md) | The SDK's format notes and psiconv's notes: the object directory, Sketch bitmap and Record layouts. OpoLua: bitmap layout, colour palettes and a cross-check of the sound table. ITU-T G.711: A-law sound |

## Emulators

| Project | Used for | Licence |
| --- | --- | --- |
| Psion Web Emulator by Joe Haines — https://joehaines.com/psion ([source](https://github.com/joehaines/psionEmulators)) | The Series 3, 3a, 3c, 5, 5mx and 7 emulation used to create, open and check almost every test file; its Flash and CompactFlash card code to move files | Its own licence, with third-party parts under other licences (see its `NOTICE.md`) |
| [WindEmu](https://github.com/Treeki/WindEmu) by Ash Wolf, with ARM decoder code by Jeffrey Pfau | Part of the ARM emulation core inside the project above | MPL 2.0 |
| [MAME](https://github.com/mamedev/mame) contributors | Psion hardware details and device models inside the project above | See the project's notices |

The emulators run ROM software that belongs to its copyright owners. No emulator code and
no ROM images are included here. The headless driver `tools/emulator/drive.cpp` is built
against the emulator's own source, which you obtain from its repository.

## Format references

The layouts were partly documented before by others. The specifications here are written
afresh, with test results added; none of the sources' files are copied, except where noted.

| Source | Used for | Licence |
| --- | --- | --- |
| Psion / Symbian EPOC ER5 C++ SDK, as packaged in [psion_cpp_sdk_linux](https://github.com/static-void/psion_cpp_sdk_linux) | Headers, official file format notes (`sysdoc/cpp/docform`), sample documents and templates, the DBMS headers, and disassembly of the Agenda and store libraries | The SDK has its own licence; none of its files are included |
| [AGENDA3A.FMT](https://doc.psion.info/books/legacy-siboepoc16-documentation/page/agenda3afmt), [AGENDA.FMT](https://doc.psion.info/books/legacy-siboepoc16-documentation/page/agendafmt), [Psion Agenda file format](https://doc.psion.info/books/siboepoc16/page/psion-agenda-file-format), [WORD.FMT](https://doc.psion.info/books/legacy-siboepoc16-documentation/page/wordfmt) and DBF.FMT, Psion documentation hosted at doc.psion.info | EPOC16 Agenda, memo, Word and database container layouts | Psion's copyright; facts used |
| [The Psionics Files](https://www.davros.org/psion/psionics/), maintained by Clive D. W. Feather | Background on SIBO file formats, including DBF.FMT | Their own distribution terms; some of the material derives from the Psion SDK, which is Psion's copyright |
| [psiconv](https://github.com/kianryan/psiconv), by Frodo Looijaard and contributors | File header, checksum, Word, Sheet (including the function table), Sketch and Record format notes; sample documents | GPL 2; facts used, no code copied |
| [OpoLua](https://github.com/inseven/opolua), by Jason Morley and Tom Sutcliffe | Permanent file store, checksums and bitmap layout; cross-check of the sound table; the colour palettes in `tools/epoc32/psion_objects.py` | MIT ([notice](NOTICE.md#opolua)) |
| psifiles | Cross-check of the Data format | Facts only; no code copied |
| [PsiConnect](https://github.com/dlukinov/psiconnect) | Cross-check of the EPOC16 memo layout and date base. Its EPOC32 Agenda parser does not match real files and was not used | GPL 2; no code copied |
| [plptools](https://github.com/plptools/plptools) | Examined for background | GPL 2; no code copied |
| Psion Series 3c and Series 5mx User Guides | What each application lets a user do | Psion's copyright; not included |
| ITU-T G.711 | A-law sound encoding (Record) | Standard |
| Lotus 1-2-3 conventions | Recognising EPOC16 Sheet's format byte, functions and date numbers | Facts only |

## Tools

Python, [pefile](https://github.com/erocarrera/pefile) and
[Capstone](https://www.capstone-engine.org/) for disassembly, GCC, Node.js and
[Playwright](https://playwright.dev/) to drive the web emulator, Pillow for screenshots,
[WeasyPrint](https://weasyprint.org/) for PDF output and
[pypdfium2](https://github.com/pypdfium2-team/pypdfium2) to check pages.

## Test documents not included

Hundreds of genuine documents were used to test the readers: the ER5 SDK's samples and
templates, psiconv's test files, the emulator project's sample documents, the netBook's
example worksheets, Psion's example documents from the PsiWin CD, and third-party readmes,
worksheets and help files from software archives. They belong to their authors and are
**not** included. The files in `samples/` were made for this project; see
[samples/README.md](samples/README.md).

Thanks to everyone who has preserved Psion software, documentation and know-how over the
years, without which none of this would be possible.
