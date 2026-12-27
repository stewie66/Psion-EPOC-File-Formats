# EPOC32 Data file format

How Data files from EPOC32 machines (Series 5, 5mx, Revo, Series 7, netBook and licensees;
see [devices.md](../devices.md)) are laid out. The EPOC16 Data format is unrelated:
[../epoc16/data.md](../epoc16/data.md). The file store is described in
[container.md](container.md); the evidence trail is in [data-notes.md](data-notes.md).
The reference reader is `tools/epoc32/s5data.py`; `tests/check_samples.py` checks every
sample. Each fact is marked:

- **Verified:** checked against files made on a real Series 5 or in the emulator, and, for writing, by opening files written to these rules in Data on an emulated Series 5mx.
- **Code:** what a writer built to this document does, consistent with every sample, not
  separately tested.
- **Open:** not known; a writer should keep the bytes unchanged.

All integers are little-endian. "Cardinality" is EPOC's TCardinality (1, 2 or 4 bytes,
[container.md](container.md#cardinality-variable-length-count)); a "descriptor" is a cardinality of `length × 2 + 1` then Windows-1252 bytes.

## Container

An EPOC **permanent file store** ([container.md](container.md#permanent-file-store)): UID1 `0x10000050`, UID2 `0x1000006D`,
UID3 `0x10000086` (Data). The same container as Agenda. **Verified.**

The root stream is a cardinality, then pairs of u32 UID and u32 stream id:

| UID | Stream (new file) | Holds | Status |
| --- | --- | --- | --- |
| `0x10000089` | 5 | Application id: `86 00 00 10` + descriptor `Data.app` | Verified |
| `0x1000012E` | 7 | Labels | Verified |
| `0x10000131` | 8 | View (list layout) | Verified for writing |
| `0x10000132` | 9 | Settings, 59 bytes | Partly open |
| `0x10000137` | 10 | Seen once (`yn_last.dat`), 6 bytes | Open; kept |

The Symbian DBMS database is reached from the label stream (below):

| Stream | Holds | Status |
| --- | --- | --- |
| 1 | 9 zero bytes in every sample | Open; kept |
| 2 | Table schema | Verified |
| 3 | First record cluster | Verified |
| 4 | Record manager: first cluster, next record id, count | Verified |

Every file the Data app saves numbers the streams this way (1 to 9, then out-of-line memos
and further clusters), and so should a writer. Data on the emulated 5mx kept this numbering
when it added an entry to a file written to these rules. **Verified.**

## Label stream (`0x1000012E`)

| Field | Type | Notes | Status |
| --- | --- | --- | --- |
| schema stream | u32 | 2 | Verified |
| listed count, ids | u32, u32 × n | Column numbers; 1 to 8 in files from the default template, empty in files whose labels were all made by hand. Meaning open | Open; kept, filtered to columns still used |
| sorted | u8 | 1 when sort columns follow, otherwise 0 | Verified for reading |
| sort count | u32 | How many columns the entries are sorted by; 0 in unsorted files | Verified for reading |
| sort columns | (u32, u8) × n | Column number, then a byte that was 0 in every file seen, perhaps the direction | Column number verified for reading; the byte is open |
| tag | u8 | `02` | Open |
| table name | descriptor | `Table1` | Verified |
| last column | u32 | Highest column number ever used; new labels take the next | Verified |
| label count | cardinality | | Verified |
| labels | | below | Verified |

**Sorted files.** The sort columns are first to last: `01 02000000 09000000 00 0A000000 00 02`
sorts by columns 9 and 10. None of the samples here is sorted. The layout comes from three of
the example files on a Series 7 (Gardening has one sort column, Books and Albums two; Psion's
files, not included), with Recipes, which isn't sorted, for comparison. A reader that takes
these fields as six fixed bytes looks for the table name in the wrong place and fails on a
sorted file.

Each label: descriptor name; u8 type (the DBMS column type below); u32 column number;
i32 maximum length (Text labels, 1 to 255; −1 otherwise); 16 bytes of settings.

The 16 settings bytes are `00 00 01 00 04 00 02 00 9C FF FF FF 64 00 00 00` for every
label made in the Labels dialog. Template labels differ in bytes 1, 2 and 4 (`Name:` has
`00 00 0A 00 01 00 …`, phone labels `00 02 0A 00 01 00 …`). `9C FF FF FF` is −100: the
Data app puts −100 in a new entry's Number and Floating Point fields (seen in its New
entry dialog), so this is most likely the default value, and `64 00 00 00` (100) perhaps
a limit. **Open**; keep each label's bytes and give new labels the common ones.

## Schema (stream 2)

`69 00 00 10 00 01 00 00 00 02`, descriptor table name, cardinality column count, the
columns, then cardinality clustering (16), u32 record manager stream (4), u8 index
count (0). **Verified.** No sample here has an index.

A sorted file has an index definition in place of that zero: in the Series 7 example files, one
named `Index1` over the sort columns (`ColA9` and `ColA10`), with the index itself in further
streams. The layout of both is **Open**. The entries can be read without them. A writer that
changes a sorted file must rebuild the index, or leave out the index, its definition and the
sort columns; neither has been tested. Never save changed entries with the old index.

Each column: descriptor name, u8 type, u8 attributes (0), and for Text8 a u8 maximum
length. Each label has a `ColA<n>` column holding its value. Text and Memo labels also
have a `ColB<n>` LongBinary column holding the field's **rich-text formatting** and any
embedded objects ([below](#formatting-and-embedded-objects-b-columns)). **Verified.**

Column types: 0 Bit, 1 Int8, 2 Uint8, 3 Int16, 4 Uint16, 5 Int32, 6 Uint32, 7 Int64,
8 Real32, 9 Real64, 10 DateTime, 11 Text8, 12 Text16, 13 Binary, 14 LongText8,
15 LongText16, 16 LongBinary. Data's label types use 11 (Text), 5 (Number), 9 (Floating
point), 10 (Date), 14 (Memo) and 0 (Yes/No). **Verified.**

## Record manager (stream 4)

u32 first cluster (3), u32 next record id, cardinality record count, 4 zero bytes.
A record id is `cluster stream << 4 | slot`, so a new file's next id is `0x30 + count`.
**Verified** (Data wrote `0x37` after adding a seventh entry to a written file holding six).

## Record clusters

u32 next cluster stream (0 for the last), u16 live-slot mask (bit n = slot n holds an
entry), one cardinality length per live entry, then the entries. A cluster holds up to
16 entries (the clustering). Deleted entries are removed, and their bit cleared.
**Verified**, including a written 40-entry file in three clusters
(`samples/epoc32/data/writer-generated/MANY`), read by Data.

## Records

A presence bitmap whose bytes are **interleaved** with the values: bitmap byte k is
stored at the point where the first bit at or after bit 8k is needed. **Verified** on
every sample.

Bits, in schema column order:

- **Bit** (Yes/No): two bits, present then value.
- **Long columns** (LongText8, LongText16, LongBinary): one bit when absent; two when
  present: present, then **inline** (1) or **out of line** (0). **Verified**: this rule
  decodes every sample with no guessing and replaces the earlier "object column takes
  two bits" reading and the inline/out-of-line length heuristic.
- Every other column: one bit.

Trailing empty columns are left out: the record ends after the last present column, and
bitmap bytes past the end read as zero. **Verified** (re-encoding every record of every
sample gives the bytes the Psion wrote).

Values:

| Type | Stored | Status |
| --- | --- | --- |
| Text8 | u8 length, Windows-1252 bytes | Verified |
| Int32 | 4 bytes | Verified, including negatives |
| Real64 | IEEE double | Verified |
| DateTime | i64 microseconds from 1 January year 0; Unix seconds = value / 10⁶ − 62,168,256,000 | Verified |
| Long, inline | u8 length, bytes | Verified up to 255 bytes |
| Long, out of line | u32 stream id, u32 length; the stream holds the bytes | Verified (408 and 600 characters) |

A memo's bytes are EPOC text: `06` ends each paragraph and ends every memo (an empty
memo is the single byte `06`, which the Data app always stores); `07` breaks a line,
`09` is a tab, `10` a non-breaking space. **Verified** for `06`; the others follow
EPOC rich text. Memos of up to 255 bytes written inline, and longer ones written to their
own stream, both show in Data on the emulated 5mx (**Verified**). Data itself stores a
200-character memo (201 bytes) inline, and a 408-character one out of line, so it moves
memos out of line somewhere between 202 and 409 bytes (**Verified**). In 201 genuine files
from a netBook the largest inline value is 255 bytes and the smallest out-of-line one 256,
as the u8 inline length suggests.

When an entry is saved with a blank Number or Floating Point field, the Data app stores
−100, and a blank Date as the day it was saved: it fills new entries with those values.
Treat them as values; an absent value is what Data shows as blank. **Verified.**

## Formatting and embedded objects (B columns)

Checked against every sample and against 201 genuine Data-format files from a netBook
backup (Data documents, Psion's example files, and third-party `.hlp` help files, which are
Data files with formatted memos; not included): **41,442 records, all decoded with no bytes
left over**, with the record count matching stream 4 in every file. Reference reader:
`tools/epoc32/data_records.py`. **Verified** for reading.

A `ColB<n>` value is present only when its field has formatting. It is stored inline or in
its own stream, like long text:

| Part | Content |
| --- | --- |
| u32 | offset of the formatting within this value: 4, or further on when embedded objects are stored first |
| formatting | the rich-text formatting layout of Word ([word.md](word.md#formatting)): u16 styled (0: Data has no styles), shared paragraph types, paragraph records, character runs |

The paragraph lengths add up to the A value's length (for a Text8 field, its length plus 1:
the paragraph end is implied). All 6,061 B values in the netBook files decode this way.
Codes seen: character 19 colour, 1A background, 1C size, 1D italic, 1E bold, 1F super- and
subscript, 20 underline, 21 strikethrough, 22 font; paragraph 02 left indent, 04 first-line
indent, 05 alignment, 07 line spacing, 09 and 0A space before and after, 11 border, 16 tab
interval.

**Embedded objects.** A `0x0E` in the text is an object; its character run has kind 1,
then u32 `0x10000051`, u32 directory offset (from the start of the B value), u32 width,
u32 height (twips). The directory and the object's store (a complete Sketch, Word or other
document without the file header; see [objects.md](objects.md)) sit before the formatting,
which is why its offset is then not 4. Of 305 objects in the netBook help files, 273 have
directories of three parts (`0x10000146` display, `0x1000012A` icon, `0x10000144` store)
and 32 have **only two** (no icon part), so look parts up by id.

Writing formatting or objects into a Data file has not been tested.

## View stream (`0x10000131`)

Two identical copies of: cardinality label count; `01 00`; for each label in order, u32
column number, u16 position, then `01`, the next position + 1 and `00` (the last label:
`01` and the count, no `00`); then for each label `02 4F 00 00 10` and 12 zero bytes;
then one `FF` per label. This reproduces the stream in 17 of the 18 samples; in the
other a label had been moved on the Psion, and one u16 differs. Keep the
original stream while the labels are unchanged; otherwise write this layout, which Data
accepts. **Verified for writing; meaning partly open.**

## Settings stream (`0x10000132`)

59 bytes. Bytes 16 to 19 are the label count − 1. Byte 2 varies between files (`22`,
`26`, `2A`, `2E`) and bytes 25 to 27 hold `CA 07` or `8F 06` values that may be dates.
Keep the original stream and set bytes 16 to 19; for new files, use the stream from a
real Series 5 file. **Open**, apart from bytes 16 to 19.

## Not yet known

- Writing formatting and embedded objects (reading is verified).
- The listed column ids in the label stream, and the label settings bytes.
- The byte after each sort column (a file sorted in descending order would show whether it is
  the direction), the index definition and the index streams.
- Fonts and the view settings (Data's View and Preferences dialogs).
- Whether Data on a Series 5 moves memos out of line at 256 bytes, as the netBook files suggest.
- Text16 and LongText16 columns (none of the samples have them).


## Sources

The samples were made on a real Series 5 and on Joe Haines' Psion emulator. The DBMS column types follow the Symbian DBMS
headers in the Symbian SDK. The store layout is in [container.md](container.md). No code from psiconv or psifiles is used.

## Samples

| Folder | Made |
| --- | --- |
| `samples/epoc32/data/real-device/` | On a real Series 5 |
| `samples/epoc32/data/emulator/` | In Data on an emulated Series 5mx |
| `samples/epoc32/data/writer-generated/` | Written to this document, then opened in Data on the emulated 5mx (screenshots in [`docs/images/epoc32/`](../images/epoc32)) |
| `samples/epoc32/data/data-resaved/` | Written files that Data edited and saved |

![A written book list open in Data on the emulated Series 5mx](../images/epoc32/data-BOOKS-data.png)
