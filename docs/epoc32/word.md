# EPOC32 Word file format

Word documents from EPOC32 machines (Series 5, 5mx, Revo, Series 7, netBook and licensees;
see [devices.md](../devices.md)). The EPOC16 Word format is unrelated:
[../epoc16/word.md](../epoc16/word.md).

A Word document is a **direct file store** ([container.md](container.md#direct-file-store))
with UID3 `0x1000007F`. The same layout is used for a Word object embedded in an Agenda
entry or another document ([objects.md](objects.md)), and the formatting layout below is the
one used for formatted text in Agenda entries. All integers are little-endian; lengths and
font sizes are in twips (1/20 point).

## How far to trust this

| Check | Result |
| --- | --- |
| Reading | 357 of 358 sample documents decode with `tools/epoc32/psion_objects.py` (the other is password protected) |
| Comparison with Word's own files | 19 documents saved by Word on a real netBook (ER5): stream order, style trailer and formatting layout match |
| Writing: Word on a real netBook | A file with one run per paragraph was called **Corrupt** (December 2026). The layout rules under [Writing](#writing) come from that result |
| Writing: Word on an emulated Series 5mx | Files written to these rules open; the old one-run-per-paragraph layout shows **Corrupt**, as on the netBook |
| Header and footer fields | Read from Psion's own templates in the ER5 SDK (page number, number of pages); date, time and file name from the SDK headers |

"Decode" means the reader finished and its structural checks passed. Nothing written to
these rules has yet been opened on a real Psion.

## Reading

| Stream | Content | Needed to view |
| --- | --- | --- |
| 0x10000106 | text: cardinality length, bytes | yes |
| 0x10000143 | formatting; absent means all Normal | yes |
| 0x10000104 | styles | yes |
| 0x10000105 | page setup, header and footer | for printing |
| 0x10000243 | editor state | no |

### Text

Paragraphs end with `0x06`. Text pasted from a PC can leave stray `0x0D` characters in
genuine files; drop them.

| Byte | Meaning | Byte | Meaning |
| --- | --- | --- | --- |
| 07 | line break | 0C | optional hyphen |
| 08 | page break | 0E | embedded object |
| 09, 0A | tab, non-breaking tab | 0F | visible space |
| 0B | non-breaking hyphen | 10 | non-breaking space |

### Formatting

This stream is the same in Word and in Agenda text.

1. u16 `styled`: 1 if records carry a style id.
2. Shared paragraph types: count byte; each u32 number, paragraph list, [u8 style id],
   character list.
3. Paragraphs: u32 count; each u32 length in characters (including the end mark), u8
   type. If type is 0: paragraph list, [u8 style id], u32 number of character runs.
   Otherwise the type supplies the format and there are no runs.
4. Character runs: u32 count, in paragraph order; each u8 kind (0 text, 1 object), u32
   length, character list. Kind 1 adds u32 `0x10000051`, u32 offset of the object
   directory, u32 width, u32 height.

Apply formats in this order, later ones winning: Normal style, the paragraph's style,
the paragraph or type lists, then the run.

Word's own files (19 netBook documents, over 900 type-0 records) never give a paragraph
with a single character format its own record: such a paragraph uses a shared type, and
a type-0 record always has two or more runs. Word on a real netBook calls a file that
breaks this **Corrupt**; see [Writing: Formatting](#formatting-1).

### Format lists

Each list is a u32 **byte** length followed by (u8 code, value) pairs. If you meet an
unknown code, keep what you have read, report it, and skip to the end of the list.
One sample document has such a code (0x00) in many paragraphs.

Paragraph codes:

| Code | Value | Meaning |
| --- | --- | --- |
| 01 | colour | background |
| 02, 03, 04 | i32 | left indent, right indent, first-line indent (relative to left) |
| 05 | u8 | align: 0 left, 1 centre, 2 right, 3 justify |
| 06 | u8 | vertical align: 0 top, 1 centre, 2 bottom |
| 07, 08 | i32, u8 | line spacing, exact flag |
| 09, 0A | i32 | space before, space after |
| 0B to 0F | u8 | keep together, keep with next, new page, widow control, wrap |
| 10 | i32 | border distance |
| 11 to 14 | u8 style, u32 width, colour, u8 | top, bottom, left, right border; style 0 none, 1 solid, 2 double, 3 dotted, 4 to 6 dashed |
| 15 | u8 length, u32 size, u8 character, u8 hanging, colour, font | bullet; Word draws one with size 0 or no font as nothing |
| 16 | i32 | default tab interval |
| 17 | i32, u8 | extra tab: position; 1 left, 2 centre, 3 right |

Character codes:

| Code | Value | Meaning |
| --- | --- | --- |
| 19 | colour | text colour |
| 1A | colour | background (seen, seems unused) |
| 1C | i32 | size |
| 1D, 1E | u8 | italic, bold |
| 1F | u8 | 1 superscript, 2 subscript |
| 20, 21 | u8 | underline, strikethrough |
| 22 | font | u8 `n`, `n - 1` name bytes, u8 screen font (1 sans, 2 monospace, 3 serif) |
| 18, 1B, 23, 24 | u8 | unknown; ignore |

### Styles

Normal: paragraph list, character list, u32 hotkey. Then a count byte and that many u32
hotkeys. Then a count byte of other styles, each: string name, u32 kind, u32 outline
level, **character list then paragraph list**. The first of these has id 0xFF, the next
0xFE, and so on; Normal is 0. Then **one byte per style**: its next style (`0xFF`, none).
This is not a fixed 4 bytes; that only fits files with four styles.

Hotkeys are character codes (`N` for Normal, `1`, `2`, `3`, `L` in the sample); 0 means
none. Kind is `0x1000004C` for Word's built-in styles and `0x1000004F` for added ones.
Outline level is 0 for body text and 1 to 8 for outline levels; netBook files store 1, 2,
3 for Heading 1 to 3, though some store 0 on headings, so fall back to the style name.

### Page setup

u32 first page number; u32 header distance, footer distance, left, right, top and
bottom margins; header; footer; u32 marker `0x100000FD`; u32 page width; u32 page height;
u8 landscape.

Header and footer: u8 has content, u8 hide on first page, 3 zero bytes. With content:
paragraph list, character list, then a rich text root written in place (`0x1000005C`,
pairs, `0x10000064`, text). Its `0x10000063` pair points to the field record (page
number, number of pages, date, time, file name) and its `0x10000066` pair to the
header's own formatting record, which holds its alignment and can hold objects such as a
logo. See [Fields](#fields).

## Writing

How to write a standalone Word document that Word accepts. The layout copies a document
Word saved on an emulated Series 5 (the Word object in `samples/epoc32/agenda/S5_OBJECTS`),
and the rules were confirmed by opening written files in Word (see [Testing](#testing)).

### File layout

| At | Content |
| --- | --- |
| 0 | UIDs `0x10000037` (direct file store), `0x1000006D` (application document), `0x1000007F` (Word) |
| 12 | UID checksum ([container.md](container.md#checksums)) |
| 16 | u32 offset of the stream dictionary |
| 20 | streams, one after another, in the order below |
| end | dictionary: cardinality count, then pairs (u32 stream id, u32 offset), in the order the streams were written (as Word does) |

Every offset counts from the start of the file.

| Order | Stream | Written as |
| --- | --- | --- |
| 1 | `0x10000243` editor state | Copied from the original Psion file when there is one; otherwise the 14 bytes Word wrote in the sample (`02 00 03 01 01 00 19 00 00 00 e8 03 00 00`) |
| 2 | `0x10000104` styles | Normal's paragraph and character lists, Normal's hotkey, a count byte and one u32 hotkey per other style, then a count byte and the styles; then one byte per style, its style for the next paragraph (`0xFF`, none). This is not a fixed i32 `-1`: that only matched files with four styles |
| — | header and footer records | For each: a field record (u32 1, u32 0: no fields) and a one-paragraph formatting record. Page setup points to them |
| 3 | `0x10000105` page setup | As [Page setup](#page-setup), with marker `0x100000FD` before the paper width, height and landscape byte |
| 4 | `0x10000106` text | Cardinality length, then Windows-1252 text with Psion's control codes; every paragraph ends in `0x06` |
| 5 | `0x10000143` formatting | Styled (u16 1), shared types, one record per paragraph, then the runs of type-0 records (see [Formatting](#formatting-1) below) |
| 6 | `0x10000089` application id | u32 `0x1000007F`, then the string `Word.app` |

### Style hotkeys and outline levels

Normal's hotkey and the list after it are the styles' shortcut keys, as character codes:
`N` for Normal, then one for each other style in stored order (`1`, `2`, `3`, `L` in the
sample). 0 means no key. Style kind is `0x1000004C` for Word's built-in styles and
`0x1000004F` for styles the user added.

The outline level is the u32 after the kind: 0 for body text, 1 to 8 for the outline
levels. Word's netBook files store 1, 2 and 3 for Heading 1 to 3, though some store 0 on
headings. Write each style's own level; when reading a 0 on a heading, fall back to the
style's name.

### Format lists

Write paragraph and character lists in full (every code), not as differences from the
style, so a file reads back the same whatever its styles hold. Write the tab interval (code
0x16) only when the paragraph has one.

Bullets (code 0x15): u8 length, u32 size (twips), the Windows-1252 character, u8 hanging
flag, colour, then the font (u8 `n`, `n - 1` name bytes, u8 screen font). **Always give a
size and a font.** Word draws a bullet of size 0 or with no font as nothing; its own files
always store both (Word's Bullet list style: 9 pt, `Swiss`). A bullet that follows the text
gets the text's size and font.

### Formatting

Word's own files follow two rules, and Word on a netBook rejects a file that breaks them:

- A paragraph whose text has one character format uses a **shared paragraph type**: the
  paragraph list, style id and character list are written once in the shared types (u32
  number from 1, in order of first use, then the lists) and the paragraph record is just
  its length and the type number. No two shared types are the same; at most 255.
- Only a paragraph with **two or more** different character formats gets a type-0 record
  with its own runs. Merge neighbouring runs that would be written the same first. In
  over 900 type-0 records in the netBook files, none had a single run.

### Text

A suggested mapping between Unicode text and Psion bytes:

| Unicode | Psion byte |
| --- | --- |
| line break U+2028 | 0x07 |
| page break U+000C | 0x08 |
| tab | 0x09 |
| non-breaking hyphen U+2011 | 0x0B |
| optional hyphen U+00AD | 0x0C |
| non-breaking space U+00A0 | 0x10 |
| visible space U+2423 (␣) | 0x0F |
| a character Windows-1252 lacks | `?` |

A non-breaking tab (0x0A) has no Unicode equivalent: read it as a tab.

### Fields

Headers and footers (and, in a separate stream `0x10000142`, the body text) can hold
fields. The layout was read from the header and footer of Psion's own Word templates in the
ER5 SDK (Fax: "Page 1 of 1"; Meeting and Memo: "Confidential	Page 1"); the field types and
what each keeps come from the SDK headers `FLDDEF.H` and `FLDBLTIN.H`.

The rich text root's `0x10000063` part points to the field record:

| Size | Content |
| --- | --- |
| u32 | entries, one more than the number of fields |
| per field | u32 characters of text before the field, u32 length of its shown value, u32 field type, u32 settings stream (0 for none) |
| u32 | characters of text after the last field |

| Field type | Field | Settings stream |
| --- | --- | --- |
| `0x1000005F` | date or time | a format string (8-bit descriptor) |
| `0x10000060` | page number | 1 byte: number style, 0 for 1, 2, 3 (seen in the templates) |
| `0x10000061` | number of pages | 1 byte, as above (seen in the templates) |
| `0x10000062` | file name | none (stream 0) |

The text holds each field's last shown value; Word recalculates it. The settings streams sit
just before the field record. With no fields the record is `01 00 00 00 00 00 00 00`.

Date and time fields have not been seen in a sample yet. Psion's locale formats
`%D%M%Y%/0%1%/1%2%/2%3%/3` (date) and `%-B%:0%J%:1%T%:3%+B` (time) are a reasonable choice
when writing; read a format using hours and minutes without a day as a time.

### Embedded objects

Objects read from a Psion file can be written back byte for byte. In Word's files each
object is one block between the text and formatting streams:

| Part | Content |
| --- | --- |
| `0x10000146` display | as [objects.md](objects.md#object-directory) |
| `0x1000012A` icon | program name and size |
| `0x10000144` store | the object's own document; its offsets count from its own start |
| directory | cardinality 3, then (uid, offset) pairs pointing to the three parts above |

Only the directory's offsets count from the file. Copy the block from the first part to the
end of the directory, provided the store ends (with its dictionary) before the directory;
when writing, put each block after the text, in document order, and move the directory's
offsets to match. The run is type 1: the character list, then `0x10000051`, the directory
offset, and the width and height from the original run. A paragraph ending in an object
gets a separate one-character run for its end mark, as in Word's files.

Checked: all 147 objects (Sheets and Sketches) in 10 netBook documents read back with the
same bytes, and Word on an emulated Series 5mx opened rewritten documents with 1, 2 and
53 objects, showing their Sketches.

### Unedited headers and footers

Word's headers can hold more than one line of text with fields: bold or other fonts,
several paragraphs, objects such as a logo, field number styles. When a header is
unchanged, copy the original's records instead of writing them anew:

- the page setup entry (has content, hide on first page, the paragraph and character
  lists, the rich text root and text), with the root's field and formatting offsets moved;
- the block holding the field settings streams, field record and formatting record, with
  each field's settings offset moved;
- each object in the header, copied as in [Embedded objects](#embedded-objects), with its
  run's directory offset in the formatting record moved.

Checked with Psion's example Report (a header with a logo object, a footer with page
fields) and CV from the PsiWin CD (not included here): the records come back unchanged, saving again gives the
same bytes, and Word on an emulated 5mx opens both.

### Not yet specified for writing

- **Fields in the body text** (stream `0x10000142`). Word on the Series 5mx has no command
  to insert one, so only other programs make them.
- Date and time field settings (not seen in a sample).

## Testing

5 December 2026, emulated Series 5mx at [joehaines.com/psion](https://joehaines.com/psion/)
(real ROMs in WebAssembly), driven by [`tools/emulator/open-in-word.js`](../../tools/emulator/open-in-word.js).
Files go in on an emulated CompactFlash card (drive D:), and Word opens them from the
System screen; the tool saves a screenshot of what Word shows for each file.

| File | Word on the 5mx |
| --- | --- |
| A written file with one run per paragraph (the file a real netBook called corrupt) | **Corrupt**, as on the real netBook |
| The same document written with shared paragraph types | Opens, with its headings and styles |
| `GTRIP_NP.wrd`, saved by Word on a netBook | Opens |
| Third-party netBook readmes rewritten with their objects copied back (1, 2 and 53 objects) | Open, Sketches showing |

The emulator reproduces the real netBook's verdict, so it can check written files before
they go to a Psion. The emulated Series 7 did not notice the card, so the tool uses the
5mx, which runs the same Word. Keys typed from the PC were unreliable headless; the tool
uses pen taps.

```sh
cd tools/emulator && npm install
node open-in-word.js /tmp/out file.wrd [more.wrd ...]
```

## Open questions

- Password-protected documents: Word decrypts through EPOC's `Security::NewL`; the cipher
  is inside EUSER, with no source or documentation found.
- Fields in body text; date and time field settings.
- The meaning of character codes 18, 1B, 23 and 24.
