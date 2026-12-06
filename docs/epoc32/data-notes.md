# EPOC32 Data: working notes and evidence

The working notes kept while the Data format was decoded, in the order the findings were
made. Superseded readings are kept as a record of the evidence; the clean specification is
[data.md](data.md). Sample names refer to `samples/epoc32/data/emulator/` and
`samples/epoc32/data/real-device/`.

- Container: EPOC permanent file store, UID1 0x10000050, UID2 0x1000006D, UID3 0x10000086, holding a Symbian DBMS database (same container as Agenda).
- Column types: 0 Bit, 1 Int8, 2 Uint8, 3 Int16, 4 Uint16, 5 Int32, 6 Uint32, 7 Int64, 8 Real32, 9 Real64, 10 DateTime, 11 Text8, 12 Text16, 13 Binary, 14 LongText8, 15 LongText16, 16 LongBinary.
- Schema in stream 2 (table name, then per column: name, type, attributes, Text8 max length). Labels in stream 7. Records in stream 3.
- Record: presence bitmap then values; each Bit column uses two bits (present flag + value).
- Open: one unexplained bitmap byte in the 22-column sample, streams 8 and 9, embedded objects, deleted records, multi-cluster files.

## Record stream (stream 3) - verified layout
`00000000` + u16 (cluster header), then one length byte per record (`len<<1`), then the records back to back.
Each record = presence bitmap + the values of the columns whose bit is set.
Bitmap bits go in schema column order, one bit per column, except a Bit (Yes/No) column which takes two bits: present flag, then the value.
Text8: length byte (`len<<1`) + bytes. Int32: 4 bytes LE (empty number is stored as -100 = `9c ff ff ff`). Long text (inline): length+1 byte then the bytes, so empty = `01`, "m" = `02 6d`, "mm" = `03 6d 6d`. B columns (embedded objects): `06` when present but empty.
Verified on samples/f_256000.bin (Name + 1 Yes/No: bitmap `0d` = name present, flag, Yes), f_257024.bin (three Yes/No: `dd`, `74`, `55`) and dt5.bin (Name, number, Yes/No, memo).

## Open anomaly: samples/dt_yn_name_url_notes.bin
Labels Name/Subject, URL, Notes (long), yn (Yes/No, last); records "a"=No, "b"=Yes: `b1 01 61 01 06 00` and `b1 01 62 01 06 01`.
The bitmap is identical for No and Yes and the last byte holds the value, which does not fit the rule above (expected flag+value bits). Possibly Bit columns after long-text columns are stored differently. Needs a controlled test: same labels with yn placed before Notes.

## Control test: Name, yn, memo (samples/dt_name_yn_memo.bin)
Records `3d 01 61 03 6d 6d 06` ("a", Yes, memo "mm") and `3d 01 62 01 06` ("b", Yes, empty memo). Bitmap `3d` = Name, Yes/No flag, Yes/No value, memo, B-column: the two-bit Yes/No rule holds when the Yes/No column comes before the long-text column.
The anomaly in dt_yn_name_url_notes.bin therefore appears only when Yes/No comes after a long-text column; a follow-up test with Yes/No last (several values, Notes filled) is still needed.

## Anomaly follow-up (samples/dt_yn_last_three_records.bin)
Name/URL/Notes/yn, three records: `b1 01 61 01 06 00` (a, No), `b1 01 62 01 06 01` (b, Yes), `b1 01 63 02 6e 06 00` (c, notes "n", No).
Confirms: the bitmap is `b1` for all three whatever the Yes/No value or Notes content, the Notes bit (4) is set even for empty notes, and the Yes/No value is a trailing byte after the long-text/object values. Bit 6 is 0 and bit 7 is 1 in every record, so for this schema the last two bitmap bits do not behave as flag+value.
Working theory to test: a Yes/No column stored after a variable-length column is written as a full trailing byte, with bit 7 acting as a marker. Test next: Yes/No as the second label with a text label after it, and a schema with two Yes/No columns after Notes.

## Real-device samples (real-device/)
Made on a real Series 5: yn_last.dat, yn_first.dat, deleted.dat. They decode with the same reader as the emulator files, so the format is identical.

### Cluster header u16 = live-record bitmask (confirmed)
The u16 after the 4 zero bytes is a bitmask of record slots in the cluster: bit n set = record n is live. 0x1f = 5 records, 0x07 = 3, 0x3f = 6, 0x0fff = 12 records.
deleted.dat (entries a-e, c deleted): header `1b 00` = `11011`, so slot 2 is gone; the length table then lists only the four live records (`06 06 06 06`) and the records `01 01 61`, `01 01 62`, `01 01 64`, `01 01 65` follow. Deleted records are removed from the cluster, not flagged inside it.

### Yes/No bits (confirmed on real files)
yn_first (Name, yn, Notes): records `35 01 61 01 06`, `3d 01 62 01 06`, `3d 01 63 02 6e 06`: Name bit0, B1 bit1, yn flag bit2, yn value bit3 (a = No, b and c = Yes), Notes bit4, object column bit5. Matches the two-bit rule.
yn_last (Name, Notes, yn): records `2d 01 61 01 06`, `6d 01 62 01 06`, `6d 01 63 02 6e 06`. Expected flag bit4 / value bit5, but the file has bit4 = 0, bit5 = 1 and the value in bit6 (a = No, b and c = Yes). So when the Yes/No column follows a present long-text pair, one extra zero bit sits before the flag. No trailing byte occurs here; the trailing byte in the 7-column emulator file is the value bit spilling past bit 7, so that bit seems to sit in an extra byte after the values.
Working rule: a present object (B) column occupies two bitmap bits (present, then 0); an absent one occupies one. To confirm with a file that has several Notes-then-Yes/No columns.

## More real-device results (two_yn, types, unicode, longtext)

### Bitmap rule, refined (two_yn.dat confirms)
Columns: A4 Text, B4, A5 Long text, B5, A6 Yes/No, A7 Yes/No. Records (lengths 6,6,7):
`ed 01 61 01 06 00`, `ad 01 62 01 06 01`, `ed 01 63 02 6e 06 01`.
- Bitmap bits in column order. A present object (B) column takes TWO bits (1 then 0); an absent one takes one bit. Yes/No takes two (flag, value).
- A bitmap longer than 8 bits continues in an extra byte placed AFTER the values at the end of the record. Here `ed` = Name, (B4 absent), A5, B5 present + pad bit, yn1 flag + value(1), yn2 flag; yn2's value is bit 0 of the trailing byte (`00` = No, `01` = Yes). Record `ad` has yn1 = No, and trailing `01` = yn2 Yes.
- This also explains the emulator file Name/URL/Notes/yn and yn_last.dat.

### Column value encodings (types.dat; Name, num, flt, dat, txt)
Records: `3d 01 61 07000000 <f64> <date> 05 68 65 6c 6c 6f` and `1d 01 62 fb ffffff <f64> <date>` (empty text = bit clear, no bytes).
- Text8: one length byte (raw character count) then single-byte characters.
- Int32: 4 bytes little-endian (-5 = `fb ff ff ff`).
- Real64: IEEE double little-endian (1.5 = `00 00 00 00 00 00 f8 3f`, -2.5 = `...04 c0`).
- DateTime: 8 bytes, signed 64-bit little-endian microseconds since 1 Jan 0 AD in Symbian's calendar; unix_seconds = value/1e6 - 62168256000. Verified: 1 Jan 2000 -> `00 60 67 4a b4 3a e0 00`, 31 Dec 1999 is exactly one day earlier. Time of day 00:00.

### Character set (unicode.dat)
"café" = `04 63 61 66 e9`, "£5" = `02 a3 35`: Text8 is Windows-1252 single bytes (Text16 columns would be UTF-16).

### Long text (longtext.dat; Name, Notes with 408 x)
Record: `05 01 61 09 00 00 00 99 01 00 00` (bitmap Name + Notes). Short memos are inline (length+1 then bytes); a long memo is stored in its own stream: record holds u32 stream id (9) and u32 stream length (0x199 = 409 = 408 characters + a trailing `06`). Inline/out-of-line threshold still to find.

## Resolution: bitmap bytes are interleaved with the data
The earlier "trailing byte" and the 22-column dt3 anomaly share one cause. The record bitmap is not stored as one block: bitmap byte k sits in the data stream at the moment the first of its bits is needed. Byte 0 is first; bytes for later columns appear just before the first column they cover (the last Yes/No value bit therefore appears after the values of the long-text columns).
dt3_C.bin (22 columns): `01 | 02 74 31 | c0 | 03 6e 31 06 | fe | 2a 00 00 00 ...` = byte0 (Name only), "t1", byte1 (long-text column and its object column present), "n1" + `06`, byte2 (number, float, date, Yes/No, ...), 42, ...
`tools/epoc32/s5data.py` implements this and decodes every sample in `emulator/` and `real-device/`. Remaining assumption: a present object (B) column takes two bits (1, 0), absent takes one; this fits all samples but the meaning of the second bit is unknown.
Unset values: an empty number is saved as -100, an empty float as -100.0, an empty date as the current date, an empty memo as an empty value (`01`).

## Superseded (6 December 2026)
The clean spec is now [data.md](data.md). In particular the "present object column takes two
bits" rule above is replaced by: long columns (LongText and LongBinary) take one bit when absent and two when
present (present, inline), and memo text ends with `06`. With that rule no length heuristic is needed.

## Record layout resolved against genuine files (5 December 2026)

Checked against every sample here and against 201 genuine Data-format files from a netBook backup (Data documents, Psion's example files, and third-party `.hlp` help files, which are Data files with formatted memos): **41,442 records, all decoded with no bytes left over**, and the record count matched stream 4 in every file. `tools/epoc32/data_records.py` is the reference reader. The genuine files are third-party, so they are not included.

This is the Symbian DBMS row encoding, which explains every anomaly in the earlier notes.

### Schema: every label is a pair of columns

Each Text or Memo label is two columns: `ColAn` holds the value and `ColBn` (type 16, LongBinary) holds its **rich-text formatting**. Number, Floating point, Date and Yes/No labels have only the A column.

### Table and clusters

- Stream 4 (table info): u32 first cluster stream id, u32 (not decoded), cardinality record count.
- Cluster: u32 **next cluster stream id** (0 = last), u16 live-slot mask, one cardinality length per live record, the records. Follow the chain from stream 4; the netBook files have up to hundreds of clusters.

### Record

Walk the columns in schema order, reading bits lowest-first:

| Column | Bits | Value bytes |
| --- | --- | --- |
| any | 1 = present, 0 = absent (no more bits, no value) | |
| Yes/No (Bit) | then 1 value bit | none |
| Long text or LongBinary | then 1 bit: 1 = inline, 0 = in its own stream | inline: u8 length, bytes. Own stream: u32 stream id (generation byte on top), u32 length |
| Text8 | | u8 character count, Windows-1252 bytes |
| Int32 / Real64 / DateTime | | 4 / 8 / 8 bytes |

**Bitmap bytes are taken lazily.** The first byte is the first byte of the record; each later bitmap byte is taken from the record at the point where its first bit is needed, so it sits **between the values**. In `e1_DT2`, record `05 07 "ann lee" 03 "123" c1 09 "1 high st" 01 06`: byte `05` covers columns A1 to B4, the values of A1 and A2 follow, then `c1` covers A5 to A8's inline bit. This is the "unexplained bitmap byte" in the 22-column sample, and the "trailing byte" of `two_yn.dat` and `dt_yn_name_url_notes.bin` (a Yes/No value bit that fell into a new byte after the last value).

**A record can end early:** columns after the last byte are absent (the final B column usually is).

The "extra zero bit" and "present B takes two bits" rules were this: the second bit after a present long column is the inline flag, and the B column after it is usually absent.

### Long text (Memo)

Memo text is EPOC rich text, as in Word and Agenda: **every paragraph ends in `0x06`**, so an empty memo is the one byte `06`, and `dt3_C.bin` holds `61 06 62 06` (two paragraphs, "a" and "b"). The other control codes are Word's: `07` line break, `08` page break, `09` tab, `0E` embedded object, `10` non-breaking space. The earlier "06 when a B column is present but empty" was this paragraph end.

Inline up to 255 bytes, in its own stream from 256 (the netBook files: largest inline 255, smallest out-of-line 256; the length byte is a u8).

### B columns: formatting

Present only when the field has formatting. Inline or in its own stream, like long text. Layout:

| Part | Content |
| --- | --- |
| u32 | offset of the formatting within this value: 4, or further on when embedded objects are stored first |
| formatting | the rich-text formatting stream of Psion Word (`0x10000143`) and Agenda text: u16 styled (0: Data has no styles), shared paragraph types, paragraph records, character runs |

The paragraph lengths add up to the A value's length (for a Text8 field, its length plus 1: the paragraph end is implied). All 6,061 B values in the netBook files decode this way with no bytes left over. Codes seen: character 19 colour, 1A background, 1C size, 1D italic, 1E bold, 1F super/subscript, 20 underline, 21 strikethrough, 22 font; paragraph 02 left indent, 04 first-line indent, 05 alignment, 07 line spacing, 09/0A space before/after, 11 border, 16 tab interval.

The full layout of the formatting and format lists is in [word.md](word.md#formatting).

### Embedded objects

A `0x0E` in the text is an object; its character run has kind 1, then u32 `0x10000051`, u32 directory offset (from the start of the B value), u32 width, u32 height (twips). The directory and the object's store (a complete Sketch, Word etc. document without the file header) sit before the formatting, which is why its offset is then not 4. 305 objects in the netBook help files: 273 directories of three parts (`0x10000146` display, `0x1000012A` icon, `0x10000144` store) and 32 with **only two** (no icon part), so do not assume three.

### Values

- Empty Number and Floating point fields are stored as present with the value -100 (Int32 `9c ff ff ff`, Real64 -100.0 `...59 c0`).
- DateTime: the formula below is right; it matches the Agenda anchor (1980-01-01 = day 723192 since year 0). A proleptic-Gregorian day count gives 723180, so a library that counts from year 0 that way is 12 days out.
