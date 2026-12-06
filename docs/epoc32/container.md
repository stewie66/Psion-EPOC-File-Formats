# EPOC32 file containers and shared encodings

Applies to every EPOC32 format in this repository (Agenda, Data, Word, Sheet, Sketch, Record):
EPOC Release 1 to 5 machines, listed in [devices.md](../devices.md).

EPOC32 documents use one of two **stores** from EPOC's `ESTOR` library:

| Store | UID1 | Used by | Section |
| --- | --- | --- | --- |
| Permanent file store | `0x10000050` | Agenda, Data (databases edited in place) | [Permanent file store](#permanent-file-store) |
| Direct file store | `0x10000037` | Word, Sheet, Sketch, Record (written once on save); also embedded objects | [Direct file store](#direct-file-store) |

Status labels used in this file: **Verified** (reproduced against real files), **Code** (read
from disassembly of the ER5 SDK's `ESTOR.DLL` or `AGNMODEL.DLL`, not yet exercised on data),
**Header** (from the SDK's C++ headers), **Open** (unknown or inferred). See
[approach.md](../approach.md).

## UIDs

Every EPOC32 file starts with three UIDs and a checksum.

| UID2 | Meaning |
| --- | --- |
| `0x1000006D` | application document |

| UID3 (application) | Application | Store | Format doc |
| --- | --- | --- | --- |
| `0x10000084` | Agenda | permanent | [agenda.md](agenda.md) |
| `0x10000086` | Data | permanent | [data.md](data.md) |
| `0x1000007F` | Word | direct | [word.md](word.md) |
| `0x10000088` | Sheet | direct | [sheet.md](sheet.md) |
| `0x1000007D` | Sketch | direct | [objects.md](objects.md#sketch) |
| `0x1000007E` | Record | direct | [objects.md](objects.md#record) |
| `0x10000085` | TextEd | direct | not covered |

## Permanent file store

A permanent file store is a small object database: numbered streams, a table of contents
(TOC) that locates them, and a root stream that names the important ones. All integers are
little-endian.

### File header (Agenda example)

| Offset | Size | Field | Value or meaning | Status |
| --- | --- | --- | --- | --- |
| 0x00 | 4 | UID1 | `0x10000050` permanent file store | Verified |
| 0x04 | 4 | UID2 | `0x1000006D` application document | Verified |
| 0x08 | 4 | UID3 | application, for example `0x10000084` Agenda | Verified |
| 0x0C | 4 | UID checksum | See below | Verified |
| 0x10 | 4 | `backup` | bit 0 = dirty flag; bits 1 to 31 = backup TOC reference | Verified, dirty case Code |
| 0x14 | 4 | `handle` | 0 in all samples | Verified |
| 0x18 | 4 | `ref` | TOC reference | Verified |
| 0x1C | 2 | header CRC | See below | Verified |
| 0x1E |  | cells | First cell header | Verified |

### Checksums

Both use CRC-16 with polynomial `0x1021`, initial value 0, no reflection, no final XOR.

- **UID checksum:** take bytes 0 to 11. `checksum = (crc16(bytes at odd positions) << 16) | crc16(bytes at even positions)`.
- **Header CRC:** CRC of 12 bytes packed as three u32: `b`, `handle`, `ref`. For a clean file with `handle == 0`, `b = tocRef << 1`, where `tocRef` is the value chosen below. This is not always the stored `backup` word.

Choosing the TOC reference (from `ESTOR.DLL`):

```python
if backup & 1:          # dirty: a commit did not finish
    toc_ref = backup >> 1
elif handle == 0:
    toc_ref = ref       # usual case, even when backup >> 1 differs
else:
    toc_ref = backup >> 1   # pending TOC deltas: not exercised, reject or warn
```

### Frames and logical addresses

From file offset 0x20, data comes in 0x4000-byte frames separated by a 2-byte word. Remove those words before using any reference: raw offsets 0x4020, 0x8022 and so on (step 0x4002). Everything below uses the de-framed (logical) buffer. A reference `r` points at logical offset `0x20 + r`.

```python
def deframe(raw):
    out, pos = bytearray(raw[:0x20]), 0x20
    while pos < len(raw):
        out += raw[pos:pos + 0x4000]
        pos += 0x4002
    return bytes(out)
```

### Cells

Each stream body is preceded by a u16 cell header at `0x1E + r`. The low 14 bits are the length; the top 2 bits are the type.

| Type bits | Meaning | Status |
| --- | --- | --- |
| 00 | Free space | Code, Verified |
| 01 | Stream data | Verified |
| 10 | Table of contents (and TOC delta records). The TOC itself sits in one of these cells | Verified for the TOC cell |
| 11 | Continuation; this is the 2-byte word between frames | Verified |

A stream that crosses a frame boundary has a data header with length 0. Its body runs to the end of that frame, then continues for the number of bytes in the low 14 bits of the next frame word. In `AGNTEST` the word is `0xC223`, so 547 more bytes follow. A stream spanning several frames has the word `0xC000` before each whole frame that belongs to it; the first word with a non-zero length ends it (Verified on one emulated Series 5 file, a stream of about 170 KB). How a stream ending exactly on a frame end is marked is Open.

### Table of contents

The 12-byte TOC header starts at logical `0x20 + toc_ref - 12`; the entries start at `0x20 + toc_ref`.

| Field | Type | Meaning |
| --- | --- | --- |
| root | u32 | Stream id of the root stream |
| free | u32 | Free-entry list head |
| count | u32 | Number of 5-byte entries |
| entry\[i\] | u8, u32 | Generation byte, then stream reference; index `i` starts at 1 |

A stream id is `(generation << 24) | index`. A reference with bit 31 set is a free slot that links to the next free index. Its generation byte has bit 7 set, and the `free` header field holds the first such id. The last free slot has reference 0 and generation bit 7 set. Otherwise **reference 0 is valid**: it is the first cell in the file, and both SDK Agenda samples store a real one-byte stream there.

### Root stream: the stream dictionary

The root stream is a count (TCardinality), then that many pairs of u32 `uid`, u32
`streamId`. Each application's format doc lists its root UIDs.

### Writing a permanent store

This procedure round-trips through the reference Agenda reader (`tools/epoc32/psion_agenda_rewrite.py`): all streams of both SDK sample files came back identical. A file with a stream spanning many frames also read back identically; a rewritten copy of that file has not been opened on a Psion.

1. Reserve logical offsets 0 to 0x1D for the header.
2. Append each stream as a type 01 cell. Its reference is the cell header offset minus 0x1E.
3. If a stream crosses a frame end, write a type 01 header with length 0, fill the frame, and put the remainder after a frame word `0xC000 | remainderLength`. For longer streams, write `0xC000` before each whole frame, then the final length word. Never split a cell header; reorder streams instead.
4. Append the TOC as a type 10 cell: root id, free head, count, then the entries. `tocRef` is that cell's reference plus 12. Keep the TOC inside one frame.
5. Write `backup = tocRef << 1`, `handle = 0`, `ref = tocRef`, then both checksums.
6. Re-insert the 2-byte word after every 0x4000 bytes past offset 0x20. The reference writer uses 0xC000 where nothing continues (Open: not seen in a sample).

Preserve the template's free-slot entries, or rebuild the free chain consistently.

## Direct file store

Word, Sheet, Sketch and Record documents, and objects embedded in other documents, are
direct file stores.

| At | Content |
| --- | --- |
| 0 | UID1 `0x10000037`, UID2 `0x1000006D`, UID3 the application |
| 12 | UID checksum (as above) |
| 16 | u32 offset of the stream dictionary |
| 20 | streams, one after another |
| dictionary | cardinality count, then pairs (u32 stream id, u32 offset) |

Every offset counts from the start of the file. There is no framing and no TOC: a stream
is found by its dictionary offset and runs until the next structure. Stream `0x10000089`
holds the application id (u32) and the program name as a descriptor (for example
`Word.app`). A dictionary entry `0x100000CD` means the document is **password protected**
and its contents are encrypted (see [objects.md](objects.md)).

An embedded object is the same structure **without** the 16-byte header, so its offsets
count from the start of the object; see [objects.md](objects.md#object-store).

## Primitive encodings

Records are packed with no padding and no field tags, so one wrong size desynchronises everything after it. All integers are little-endian.

### Cardinality (variable-length count)

Status: Code; the 1-byte form is Verified.

| Low bits of first byte | Bytes | Value | Use when writing |
| --- | --- | --- | --- |
| `...0` | 1 | `byte >> 1` | value ≤ 0x7F: write `v << 1` |
| `..01` | 2 | `u16 >> 2` | value ≤ 0x3FFF: write `v * 4 + 1` |
| `.011` | 4 | `u32 >> 3` | otherwise (max 0x1FFFFFFF): write `v * 8 + 3` |

### Strings and text

There are two string forms, and they use the count differently.

| Form | Layout | Used for | Status |
| --- | --- | --- | --- |
| Descriptor | cardinality `length * 2 + 1`, then `length` bytes | names, alarm sounds | Verified |
| Plain text | cardinality `length`, then `length` bytes | entry text | Verified |

Text is one byte per character. Windows-1252 is the working assumption (Open; confirm with accented characters and the euro sign).

Entry text uses these control codes (Header, from `TXTETEXT.H`; used by Agenda, Data memos and Word). It normally ends with a paragraph delimiter.

| Byte | Meaning | Suggested import |
| --- | --- | --- |
| 0x06 | paragraph end | newline; drop the final one |
| 0x07 | line break | newline |
| 0x08 | page break | newline |
| 0x09 | tab | tab |
| 0x0A | non-breaking tab | tab |
| 0x0B | non-breaking hyphen | `-` |
| 0x0C | optional hyphen | remove |
| 0x0E | picture or embedded object | show it: see [objects.md](objects.md) |
| 0x10 | non-breaking space | space |

### Dates and times

All values are local wall-clock time. The records carry no time zone.

| Name | Type | Meaning | Null | Status |
| --- | --- | --- | --- | --- |
| Date | u16 | days since 1980-01-01; maximum 44194 (2100-12-31) | 0xFFFF | Verified, limits Header |
| Time | u16 | minutes after midnight, 0 to 1439 | 0xFFFF | Verified |
| DateTime | Date, then Time | 4 bytes | each part | Verified |
| TTime | int64 | microseconds since year 0; 1980-01-01 is day 723192 | `00 00 00 00 00 00 00 80` | Code |

The only TTime you may meet is the last-synchronised date. Do not convert it with a standard proleptic Gregorian library without anchoring on the 1980 value above, because the calendars differ by 12 days at year 0.
