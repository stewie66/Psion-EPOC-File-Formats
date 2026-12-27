# EPOC16 (SIBO) file containers and shared encodings

Applies to the EPOC16 formats in this repository (Agenda, Data, Word, Sheet) on the Series 3
family, Siena and Workabout; see [devices.md](../devices.md). None of it is shared with EPOC32.

All integers are little-endian. `byte` is 8 bits, `word` 16, `long` 32. Status marks:
**V** verified on an emulator, **P** from Psion's published notes only, **O** open. See
[approach.md](../approach.md).

## One framing, several signatures

Every EPOC16 file in this repository is a 16-byte signature, a short header, then a list
of records. Each record is a word `type << 12 | length` (length 0 to 4094 for most
applications), then `length` bytes of data. **V**

| Signature (16 bytes) | Header | Application | Format doc |
| --- | --- | --- | --- |
| `OPLDatabaseFile` + `00` | 22 bytes | Data, OPL databases, original Series 3 Agenda | [data.md](data.md), [agenda-series3.md](agenda-series3.md) |
| `AgendaFileType*` + `00` | 32 bytes (variable) | Series 3a, 3c, 3mx, Siena Agenda | [agenda.md](agenda.md) |
| `PSIONWPDATAFILE` + `00` | 40 bytes | Word | [word.md](word.md) |
| `SPREADSHEET` + zeros | 22 bytes | Sheet | [sheet.md](sheet.md) |

Word and Sheet records use a u16 type and a separate u16 length instead of the packed
word; see their documents. Identify a file by its content, not its name or extension.

## Database files (`OPLDatabaseFile`)

The DBF container, documented in Psion's `DBF.FMT` notes, is used by OPL databases, the
Data application and the original Series 3 Agenda.

| Offset | Type | Content | Observed |
| --- | --- | --- | --- |
| 0 | 16 bytes | `OPLDatabaseFile` + `00` | V |
| 16 | word | Version that made the file | `100F` V |
| 18 | word | Header size | 22 V |
| 20 | word | Version needed to read it | `100F` V |

| Record type | Content |
| --- | --- |
| 0 | Deleted record: skip its data **V** |
| 1 | Data record (one entry) **V** |
| 2 | Field information **V** |
| 3 | Descriptive record: subrecords framed exactly like records **V** |
| 4 to 15 | Application-specific (OPL programs); skip when reading, keep when writing **P** |

On Flash media, unwritten space reads `FF`: stop at a type/length word of `FFFF`. **V** If
anything but `FF` follows, the file is damaged rather than finished: say so, and don't save over it.

### Editing in place

Psion applications do not rewrite records in place when their length changes. They mark
the old record deleted (top four bits of its word set to 0) and append a new one; *Save
as* writes a compacted copy. **V** A writer can do the same: start from a blank file made
on the target machine, append records, and delete by clearing the type bits.

## Text

Text is IBM **code page 850**, one byte per character. Accented letters, `£`, `½`, `°` and
`ß` were checked in Agenda. **V** The euro sign is not in code page 850: replace it when
writing. Strings are usually a length byte followed by the characters (*qstr*).

## Dates

Each application keeps its own date base:

| Format | Date | Base |
| --- | --- | --- |
| Series 3a family Agenda | word, days | 1 January 1970 |
| Original Series 3 Agenda | word, days | 1 January 1900 |
| Sheet | double, days | Lotus 1-2-3 serial numbers (as Excel from 1 March 1900) |

## Reference code

`tools/epoc16/sibo_dbf.py` reads and writes the record container (both Agenda signatures
and `OPLDatabaseFile`), keeping unchanged bytes as they were.
