# EPOC16 Data file format (`.DBF`)

Data files from the Series 3, 3a, 3c, 3mx and Siena. Reference reader: `tools/epoc16/s3data.py`;
samples in `samples/epoc16/data/`. Marked **Verified**, **Code** or **Open** as in
[../epoc32/data.md](../epoc32/data.md). The container is the database file in
[container.md](container.md), following Psion's `DBF.FMT`; the Data details come from
`S3DATA.DBF`, made with `tools/emulator/make-series3-data.js` in Data on an emulated
Series 3a (screenshot: [data-S3DATA.png](../images/epoc16/data-S3DATA.png)). The EPOC32 Data
format is unrelated.

## Header

| Offset | Size | Field | Status |
| --- | --- | --- | --- |
| 0 | 16 | `OPLDatabaseFile` and a zero byte | Verified |
| 16 | 2 | Version that made the file (`0x100F`) | Verified |
| 18 | 2 | Header size (22) | Verified |
| 20 | 2 | Version needed to read it (`0x100F`) | Verified |

## Records

From the header on: u16 word (low 12 bits length, high 4 bits type), then the data.
`FFFF` is unwritten Flash and ends the file. **Verified.** Everything after it should then be
`FF` too. If it isn't, or a record's length runs past the end, treat the file as damaged and say
so: there may be entries after that point, and saving would remove them.

| Type | Holds | Status |
| --- | --- | --- |
| 0 | A deleted record | Code (from DBF.FMT) |
| 1 | An entry | Verified |
| 2 | Field types, one byte each: 0 word, 1 long, 2 real, 3 string. Data writes 32 strings | Verified for strings |
| 3 | Descriptive record: subrecords framed like records | Verified |
| 4 to 15 | OPL programs' own | Code; skipped |

## Descriptive record (Data)

| Subrecord | Holds | Status |
| --- | --- | --- |
| 1 | `04 00` | Open |
| 4 | Labels: length-prefixed strings in field order | Verified |
| 5 | `14 00` | Open |
| 6 | 58 bytes: print setup | Open |
| 7 | Printer driver, `ROM::BJ.WDR` | Verified |
| 8, 9, 10, 11 | Header and footer, and other settings | Open |

Default labels: `Name:`, `\x05 Home:`, `\x05 Work:`, `\x05 Fax:`, `Address:`, an empty
label, `Notes:`. `\x05` is Data's telephone symbol. An empty label continues the label
above onto another line: Address takes two lines, each its own field. **Verified.**

## Entries

One value per field in order: strings as a length byte and code page 850 text; words,
longs and reals as 2, 4 and 8 bytes. Trailing empty fields are left out. **Verified** for
strings.

An importer can show each label with its continuation lines as one label, its value the
lines joined by line breaks.

## Writing

Write the header, the field-type record, the descriptive record and one record per entry,
in that order, as Data does. When changing a file, keep the header, field types and
descriptive record, replacing only subrecord 4 (the labels), and keep each label's own
bytes (with its telephone symbol) while the label isn't renamed. New files can take the
descriptive record Data wrote for `S3DATA.DBF`. Save every value as text; a multi-line
value gets one field per line. At most 32 label lines; entries up to 4,095 bytes.

These rules are for files made by Data, whose field types are all 3 (string). Databases made by
OPL programs need more care. No genuine one was available, so this follows from the layout and
is **Open**:

- **Number fields.** Keeping the field types while saving every value as text scrambles the file,
  because the types say how to read each value. Write each value as its own type, or write
  string types for every field; the program that made the file may not read the second.
- **Record types 4 to 15.** Keep them, or don't save over the file.
- **More values than labels.** An entry can hold them. Keep them, or don't save over the file.

Checks (**Verified**):

- `S3DATA.DBF` read and written back unchanged is byte for byte what Data wrote.
- In Data on the emulated Series 3a (`tools/emulator/open-in-data3.js`): the sample with an entry added by a writer (`S3EDIT.DBF`: Work, a two-line Address and Notes), the
EPOC32 book list converted ([data-S3BOOKS.png](../images/epoc16/data-S3BOOKS.png): numbers,
dates and Yes/No as text) and the EPOC32 contacts converted
([data-S3CONT.png](../images/epoc16/data-S3CONT.png)) all open, with every entry counted.
  (The note text in `S3EDIT.DBF` was changed afterwards, keeping its length.)

## Open

- Accented letters in Data (the emulator's Paste can't type them; code page 850 is
  verified in Agenda and assumed here).
- Labels changed in Data's Labels dialog (newly written label lists are accepted by Data),
  and the subrecords other than 4.
