# EPOC32 embedded objects, Sketch and Record

How to find the objects embedded in EPOC32 documents (Agenda entries, Word documents,
Data entries) and show them: view, print and save as PDF. Also the Sketch and Record
formats, which are used both as standalone files and as embedded objects. Word and Sheet
have their own documents: [word.md](word.md), [sheet.md](sheet.md).

All integers are little-endian. Lengths and font sizes are in twips (1/20 point).
Read [container.md](container.md) first for the file stores and encodings, and
[agenda.md](agenda.md) for Agenda entry records.

## Reference code

| File | Purpose |
| --- | --- |
| [psion_objects.py](../../tools/epoc32/psion_objects.py) | Text, embedded objects, Word, Sketch, Record |
| [psion_sheet.py](../../tools/epoc32/psion_sheet.py) | Sheet |
| [psion_view.py](../../tools/epoc32/psion_view.py) | Command-line viewer: HTML for viewing and printing, WAV for sound, PDF |

```sh
python3 tools/epoc32/psion_view.py samples/epoc32/agenda/S5_OBJECTS -o out          # HTML and WAV
python3 tools/epoc32/psion_view.py samples/epoc32/agenda/S5_OBJECTS -o out --pdf    # also PDF
```

`--pdf` needs `pip install weasyprint`. Everything else is standard library. The
viewer also accepts a standalone Word, Sheet, Sketch or Record file.

## How far to trust this

| Area | Checked against |
| --- | --- |
| Embedding in an Agenda entry | One file made on an emulated Series 5 (all four types, plus a day sketch) and the Word object in the SDK sample `AGNTEST` |
| Word | 357 of 358 sample documents decode (the other is password protected) |
| Sheet | 17 of 19 decode (one protected, one without sheet data); objects inside 357 Word files included 32 sheets |
| Sketch | 43 of 43 decode; 312 sketches inside Word files also decode |
| Record | 522 of 523 decode (one has an unrecognised layout) |

"Decode" means the reader finished and its structural checks passed. It does **not**
mean every page was compared with a Psion. Visual comparison with the emulator screen
covered only the small test objects; a few sample documents were also inspected as PDF.
Nothing was tested on real hardware.

Sources: the format notes in Psion's ER5 SDK (`sysdoc/cpp/docform`), the format notes
of [psiconv](https://github.com/kianryan/psiconv) (GPL; facts used, no code copied),
the colour palettes and a sound table cross-check from [OpoLua](https://github.com/inseven/opolua) (MIT),
and the sample files above.

## Where the objects are

An entry holding an object stores its text in an external text stream. In the text,
each object is one `0x0E` character. Detect objects from the text and its formatting,
**not** from the entry attributes: Agenda's own Sketch button on the Series 5 made an
entry with attribute 0, whose whole text is one embedded Sketch.

The text stream is a small store of its own. **Every offset in it counts from the
start of the stream.**

| At | Content |
| --- | --- |
| 0 | u32 `R`, offset of the rich text root |
| `R` | u32 `0x1000005C`, then pairs (u32 id, u32 offset), then u32 `0x10000064` and the text (cardinality length, then bytes) |

| Pair id | Points to |
| --- | --- |
| 0x10000063 | text fields (dates, page numbers); the text holds their last value. Layout in [word.md](word.md#fields) |
| 0x10000065 | unknown, 0 in samples |
| 0x10000066 | formatting (below); 0 or absent means plain text |

The formatting's character runs give each `0x0E` its object.

### Object directory

A run of type 1 points to a directory: cardinality count, then pairs
(u32 id, u32 offset). Offsets count from the same base as the run. It usually has the
three entries below, but **the icon entry can be missing**: 32 of 305 objects in
genuine Data files (Psion help files) had only display and store. Look entries up by id.

| Id | Content |
| --- | --- |
| 0x10000146 | display: u8 0 icon, 1 contents; u32 width; u32 height |
| 0x1000012A | icon: program name (string), u32 width, u32 height |
| 0x10000144 | the object's store |

### Object store

A complete document without the 16-byte file header. **Its offsets count from the
start of the object store**, so keep the base when reading.

1. At the base: u32 offset of the stream dictionary.
2. Dictionary: cardinality count, then pairs (u32 stream id, u32 offset).
3. Stream `0x10000089`: u32 application id, then the program name.

| Application id | Type |
| --- | --- |
| 0x1000007F | Word |
| 0x10000088 | Sheet |
| 0x1000007D | Sketch |
| 0x1000007E | Record |
| 0x10000085 | TextEd (not handled) |

A standalone document file is the same thing with UIDs `10000037`, `1000006D`,
application id, checksum, then the dictionary offset at byte 16; its offsets count
from the start of the file.

A Word object can contain further objects, using the same rules with its own store as
the base. Limit the nesting depth. An object inside an object inside an Agenda entry
has not been tested.

A dictionary containing `0x100000CD` means the document is password protected. Say so;
the contents are encrypted.

### Large objects

A recording or picture makes the text stream larger than one 16 KiB frame. See
"Cells" in [container.md](container.md#cells): inside such a stream, frame word `0xC000`
means the whole next frame belongs to it, and the first non-zero length ends it.

## Common encodings

| Name | Layout |
| --- | --- |
| cardinality | 1, 2 or 4 bytes; see [container.md](container.md#cardinality-variable-length-count) |
| string | descriptor: cardinality `length * 2 + 1`, then bytes |
| colour | 3 bytes: red, green, blue |
| count byte | a plain u8 count, used in the formatting and style lists |

Text is read as Windows-1252.

## Word

See [word.md](word.md). The formatting layout described there is also the one used for
formatted text inside Agenda entries.

## Sheet

See [sheet.md](sheet.md). Viewing an embedded Sheet needs only the stored cell values:
each formula cell also stores its result.

A Sheet can be embedded while showing its graph. Check the Graph view byte in its
[view state](sheet.md#view-state), and draw the graph rather than the cells when it is 1. Psion's
example report (not included) has two embedded Sheets with graphs: the one with 1 has a space the
shape of a graph (381 × 142.9 points), and the one with 0 has the size of its cells. How Word
itself draws them has not been compared.

## Sketch

Stream `0x1000007D`: eight u16 and a zero u16, a bitmap, then u16 horizontal and
vertical scale (1000 = 100%) and four u32 cuts (left, right, top, bottom).

The eight u16: displayed width and height, picture x and y within that area, then x, y,
width and height of the drawing area. In the test objects the bitmap alone, at its
pixel size, was what Agenda showed.

Bitmap (the same layout as one image in an MBM file):

| Field | Meaning |
| --- | --- |
| u32 | total length, including this field |
| u32 | offset of the pixel data from the start of the bitmap (40) |
| u32, u32 | width and height in pixels |
| u32, u32 | size in twips, may be 0 |
| u32 | bits per pixel |
| u32 | 1 colour, 0 grey |
| u32 | palette size, 0 |
| u32 | compression: 0 none, 1 8-bit RLE, 2 12-bit RLE, 3 16-bit RLE, 4 24-bit RLE |

Rows are padded to 4 bytes. Within a byte the lowest bits are the leftmost pixel. Grey
levels run from 0 (black) to white. RLE: a marker 0 to 127 repeats the next pixel
`marker + 1` times; 128 to 255 copies `256 - marker` pixels. 12-bit: each u16 holds a
repeat count minus 1 in the top 4 bits.

The samples used 2-bit grey (35 files) and 8-bit colour (8 files). The 4-bit and
8-bit palettes in `psion_objects.py` follow
[OpoLua](https://github.com/inseven/opolua) (MIT). Its 256-colour table matches the one
derived from psiconv. In the 16-colour table OpoLua has yellow at 6 and green at 7;
psiconv has the reverse. Neither was compared with a colour machine. The Series 5 screen
is greyscale, so checking this needs a colour model such as the Series 7. The other
depths are untested.

The viewer ignores the cuts, and sizes the picture from its pixels and the scale.

## Record

Stream `0x10000052`:

| Field | Meaning |
| --- | --- |
| u32 | number of samples |
| u32 | compressor id; 0 = plain A-law |
| u16 | extra repeats |
| u16 | volume |
| u32 | silence after each play, microseconds |
| u32 | data length |
| bytes | G.711 A-law, mono, 8000 samples per second |

Decode A-law to 16-bit PCM and wrap it in WAV. All decodable samples used compressor 0.
Other compressors (psiconv mentions ADPCM, `0x100001A1`) are reported, not decoded.
The test recording was silent input from the emulator, so playback was not checked by
ear. There is nothing to print except the length.

## Viewing, printing and PDF in the app

The reference viewer produces one HTML page per entry, which gives viewing, browser
printing and PDF from a single renderer. In an iPad app the same approach would be to
render to HTML or attributed text, use the system print sheet for printing and PDF, and
play the WAV with the system audio player. Check pagination there; it was not tested.

Rules for the importer:

- Keep the original stream bytes with the entry, so nothing is lost on re-export.
- If an object cannot be decoded, show the entry text, name the object type and say
  why. Never drop it silently.

## What the reference viewer does not reproduce

| Type | Not reproduced |
| --- | --- |
| Word | exact line and page breaks; custom tab positions; headers and footers on every page (shown once); live page numbers and dates; icon view (contents are always shown) |
| Sheet | charts; formulas as text; cell shading and borders (decoded in [sheet.md](sheet.md), not drawn); page breaks and frozen panes; the Psion's currency symbol; extra worksheets |
| Sketch | cuts (cropping) |
| Record | compressed sound |
| All | password protected documents (Word decrypts through EPOC's `Security::NewL`; the cipher is inside EUSER, with no source or documentation found); TextEd objects |
