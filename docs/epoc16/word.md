# EPOC16 Word file format (`.WRD`)

Word files from the Series 3, 3a, 3c and 3mx (EPOC16; see [devices.md](../devices.md)). The
EPOC32 Word format is unrelated: [../epoc32/word.md](../epoc32/word.md).

A reader and writer built to this layout read all 21 genuine third-party files and both
samples, and wrote files back keeping their file settings, page settings, printer driver
and style fonts.

Checked in Word on an emulated Series 3a (December 2026): the outline sample written back,
a netBook travel diary (`GTRIP_NP.wrd`) converted from EPOC32 Word, and Psion's example
Report converted from EPOC32 Word all open with their styles, bold, italic, underline and
indents.

What an EPOC16 Word file can't hold, so converting from EPOC32 Word leaves it out: objects and pictures, colours,
borders, backgrounds, bullets, page breaks, font names (styles use the original's font
number, or the built-in proportional font), and sizes or fonts that change within a
paragraph. Headers and footers are one line with %P, %M, %D, %T and %F. Styles need two-letter shortcodes (made from their names when converting); Normal maps to
Body text (BT). Text is limited to
65,535 characters.

The layout below began as a **first look** from two files made in the web emulator and was
then checked against the 21 genuine files; fields marked with a question mark are still
unconfirmed.

## Samples

| File | Made with | Contents |
| --- | --- | --- |
| `S3BASIC.WRD` | Emulated Series 3a, [`tools/emulator/make-series3-samples.js`](../../tools/emulator/make-series3-samples.js) | Heading A title, Heading B, body text, a bulleted paragraph, bold and italic emphases, a tab |
| `S3OUTLN.WRD` | Same | Styles Level1 (LA, outline level 1) and Level2 (LB, outline level 2) on a travel-diary layout |

Both are in `samples/epoc16/word/`; [word-S3BASIC.png](../images/epoc16/word-S3BASIC.png) and
[word-S3OUTLN.png](../images/epoc16/word-S3OUTLN.png) show how the 3a displayed them. The
tool makes the same bytes on every run.

Genuine EPOC16 Word files used for checking: 21 third-party readmes and documents from a
software archive (not included, as they belong to their authors).

## Layout seen so far

All integers little-endian.

| At | Content |
| --- | --- |
| 0 | `PSIONWPDATAFILE` and a 0 byte |
| 16 | u16 1 (version?), u16 0, 20 bytes `0xEA` (password area?), u16 0 |
| 40 | records to the end: u16 type, u16 length, then the body |

| Type | Seen as |
| --- | --- |
| 1 | 10 bytes, file settings |
| 2 | 58 bytes, page setup (paper 11906 × 16838 twips, margins) |
| 3 | printer driver name, `ROM::BJ.WDR` |
| 4, 5 | 1 and 3 bytes; header and footer? |
| 6 | one per style, 80 bytes: 2-letter shortcode, name (15 bytes, 0-terminated, space padded), then font, indents, alignment, spacing, **outline level** (u16: 1 for Level1, 2 for Level2, 9 for Body text) and tab stops |
| 7 | one per emphasis, 28 bytes: shortcode, name, then flags (bold 2, italic 4, underline 1, superscript 8, subscript 16) |
| 8 | the text in IBM code page 850: paragraphs separated by a 0 byte; tab 0x09; line break 0x0A (0x0D 0x0A in text pasted from a PC); 0x0F and 0x07 where a hard space and hard hyphen fit (inferred, not documented) |
| 9 | the formatting: runs of u16 length (including the paragraph end), 2-letter style code, 2-letter emphasis code |

So outline levels run 1 to 9, with 9 meaning body text, as the Series 3c User Guide says
(pages 158–160). A new style is named "ZA" until renamed, which is where the ZA style in
`GTRIP_NP.wrd` came from.

## Emulator notes

- The 3a's Psion key is Alt in the emulator; Ctrl and two letters applies a style or emphasis.
- Style shortcodes must be two letters ("L1" is refused silently).
- Files are saved to a Flash SSD in slot A and downloaded with "Convert on download" off.
