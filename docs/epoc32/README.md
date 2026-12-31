# EPOC32 formats

EPOC Release 1 to 5: Psion Series 5, 5mx, Revo, Series 7, netBook and netPad, and the
Ericsson MC218, Geofox One and Oregon Scientific Osaris. See [devices.md](../devices.md) for
the release of each device and how far each was checked.

Start with the container, then the application.

| Document | Covers | Reference code |
| --- | --- | --- |
| [container.md](container.md) | Permanent and direct file stores, UIDs, checksums, cardinality, text, dates | `tools/epoc32/psion_agenda.py`, `storecore.py` |
| [agenda.md](agenda.md) | Agenda: entries, repeats, alarms, to-do lists, import and export to calendars | `psion_agenda.py`, `psion_agenda_write.py`, `psion_agenda_rewrite.py` |
| [data.md](data.md) | Data: the DBMS database, labels, records, memos, field formatting and embedded objects | `s5data.py`, `data_records.py` |
| [data-notes.md](data-notes.md) | Data: the working notes and evidence behind data.md | |
| [word.md](word.md) | Word: text, formatting, styles, page setup, fields, writing rules | `psion_objects.py` (reading) |
| [sheet.md](sheet.md) | Sheet: workbook, cells, formats, formulas, names, graphs | `psion_sheet.py` (cells) |
| [objects.md](objects.md) | Objects embedded in other documents; Sketch and Record | `psion_objects.py`, `psion_view.py` |

All the tools are Python 3 with the standard library, run from the repository root:

```sh
python3 tools/epoc32/psion_agenda.py samples/epoc32/agenda/S5_TYPED
python3 tools/epoc32/psion_agenda_rewrite.py samples/epoc32/agenda/S5_TYPED /tmp/rewritten
python3 tools/epoc32/psion_view.py samples/epoc32/agenda/S5_OBJECTS -o /tmp/objects
python3 -I tools/epoc32/s5data.py samples/epoc32/data/real-device/*.dat
```

`psion_view.py --pdf` also needs `pip install weasyprint`.
