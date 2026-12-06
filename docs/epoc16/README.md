# EPOC16 (SIBO) formats

Psion Series 3, 3a, 3c, 3mx, Siena and Workabout. See [devices.md](../devices.md) for how far
each device was checked.

| Document | Covers | Reference code |
| --- | --- | --- |
| [container.md](container.md) | Signatures, record framing, the DBF database container, text and dates | `tools/epoc16/sibo_dbf.py` |
| [agenda.md](agenda.md) | Agenda on the Series 3a, 3c, 3mx and Siena (`AgendaFileType*`) | `psion3_agenda.py` |
| [agenda-series3.md](agenda-series3.md) | Agenda on the original Series 3 (a DBF file) | `psion3_original.py` |
| [data.md](data.md) | Data (`.DBF`) | `s3data.py` |
| [word.md](word.md) | Word (`.WRD`) | |
| [sheet.md](sheet.md) | Sheet (`.SPR`), including translation to and from EPOC32 Sheet formulas | |

All the tools are Python 3 with the standard library, run from the repository root:

```sh
python3 tools/epoc16/psion3_agenda.py dump samples/epoc16/agenda/S3A_TYPED.AGN
python3 tools/epoc16/psion3_agenda.py occurrences samples/epoc16/agenda/S3A_SCRIPT.AGN 1993-07-01 1993-07-31
python3 tools/epoc16/psion3_agenda.py add samples/epoc16/agenda/S3A_BLANK.AGN samples/epoc16/agenda/entries.json /tmp/new.agn
python3 tools/epoc16/psion3_agenda.py memos samples/epoc16/agenda/S3A_SCRIPT.AGN /tmp/memos.html
python3 tools/epoc16/psion3_original.py dump samples/epoc16/agenda/S3_TYPED.AGN
python3 -I tools/epoc16/s3data.py samples/epoc16/data/S3DATA.DBF
```

`records` (in `psion3_agenda.py`) prints the raw records of either Agenda format, and
`delete` removes one entry using the `offset` shown by `dump`.
