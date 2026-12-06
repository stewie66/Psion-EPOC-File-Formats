# EPOC16 Sheet file format (`.SPR`)

Sheet files from the Series 3, 3a, 3c and 3mx (EPOC16; see [devices.md](../devices.md)). The
EPOC32 Sheet format is unrelated: [../epoc32/sheet.md](../epoc32/sheet.md). The
translations to EPOC32 Sheet below were checked by recalculation.

All integers are little-endian. Text is IBM code page 850, as in EPOC16 Word.

## Sources

| Source | Used for |
| --- | --- |
| 72 genuine `.SPR` worksheets (third-party "Pocket Info" and other collections from a software archive; not included) | The record structure, cell kinds, formats, names. All 72 read |
| Worksheets typed into Sheet on an emulated Series 3a ([`tools/emulator/make-series3-sheet.js`](../../tools/emulator/make-series3-sheet.js); in `samples/epoc16/sheet/`) | Exact meanings: values, formula tokens |
| Psion Series 3c User Guide, Sheet chapter | Entry rules, function list, number formats |

The Series 3 Sheet is close to Lotus 1-2-3: Lotus's format byte, Lotus's functions
(AVG, STD, LENGTH, REPEAT, D-functions), Lotus's date numbers, and a Lotus-like record
stream. AND and OR are written without Lotus's `#` signs.

## File

| At | Content |
| --- | --- |
| 0 | `SPREADSHEET` and zeros to 16 bytes |
| 16 | three u16 0 |
| 22 | records to the end: u16 type, u16 length, the body |

| Type | Content |
| --- | --- |
| 1 | a formula: u16 (cells using it?), u8 length, tokens ending `15` |
| 2 | a cell (below) |
| 3 | a column width: u8 column, u8 width in characters |
| 4 | the default column width, u16 characters (8 or 9) |
| 5 | 4 bytes: u16, the default format (`71`), the default width |
| 6 | 26 bytes: window and cursor state |
| 7 | a name: 16 bytes of name (0-terminated, garbage after), u16 column, u16 row, u16 column, u16 row, u16 (often 25) |
| 8, 10 | window or print ranges (`FF FF` for none) |
| 13 | a graph, starting with its name ("Graph1"); not decoded |
| 14 | 2 bytes |
| 15 | 24 bytes: print settings |
| 16 | 58 bytes: page setup, as Series 3 Word's type 2 |
| 17 | the printer driver, such as `ROM::BJ.WDR` |
| 18, 19 | header and footer, such as `%F` and `%P` |
| 20 | 2 bytes (`00 00` or `02 00`) |
| 21 | 4 bytes |

Records come in any order: some files start with a formula. Every file has one each of
types 4, 5, 6, 15 to 20.

## Cells (type 2)

u16 column, u16 row (both from 0), u8 kind and flags, u8 format, the value, u8 emphasis.

| Kind (low 3 bits) | Value |
| --- | --- |
| 0 | none (a formatted blank) |
| 1 | 8-byte IEEE double |
| 2 | text: u8 length, bytes |
| 3 | i16 |
| 5 | formula with a number result: u16 formula number (from 0, in file order), double |
| 6 | formula with a text result: u16 formula number, u8 length, bytes |

Flags, set with Psion-L (Align) on an emulated 3a and saved (`samples/epoc16/sheet/S3ALIGN.SPR`,
`S3NUMALN.SPR`). The dialog sets text and numbers separately, and the cell keeps both:

| Bits | Meaning |
| --- | --- |
| 3–4 (`18`) | text alignment: 1 left (the default, `08`), 2 right (`10`), 3 centred (`18`), 0 repeat to fill the cell (`00`) |
| 5 (`20`) | numbers aligned left; clear, they're right-aligned. Numbers can't be centred |
| 6 (`40`) | unknown; common on blank and formula cells |
| 7 (`80`) | unknown; set on most formula cells |

The last byte is emphasis: bit 0 bold, bit 1 italic (checked on the 3a; bit 2 shows
underlined there, but no genuine file uses it).

A formula result that isn't a number is Lotus's ERR, stored as +∞ (`00…F07F`), or NA, −∞
(`00…F0FF`). Formulas calling ERR (`1B`) and NA (`1D`) in the genuine files store exactly
these, and Sheet on the 3a shows a written +∞ as ERR and −∞ as NA. NaN shows as `#####`.

### Format byte

As Lotus 1-2-3: bit 7 protection; bits 4 to 6 the kind (0 fixed, 1 scientific, 2 currency,
3 percent, 4 comma, 7 special); bits 0 to 3 the decimal places, or for special formats:
1 general, 2 D1 (DD-MMM-YY), 3 D2 (DD-MMM), 4 D3 (MMM-YY), 5 text, 6 hidden, 7 D6
(HH:MM:SS AM/PM), 8 D7 (HH:MM AM/PM), 9 D4 (long international date), 10 D5 (short
international date), 11 D8 (long international time), 12 D9 (short international time),
15 the sheet's default. `7F` is the default; `71` general.

## Formulas (type 1)

Postfix tokens, ending `15`. A cell refers to a formula by its number among the type 1
records, from 0. Every code below was seen in a formula typed into Sheet on the emulated
Series 3a (`samples/epoc16/sheet/S3OPS.SPR` and `S3FUNCS.SPR`).

| Token | Then | Meaning |
| --- | --- | --- |
| `16` | 8-byte double | a number |
| `17` | i16 | a whole number |
| `18` | u8 length, bytes | text |
| `19` | u16 column, u16 row | a cell. Bit 15 marks a relative part. The column is the low 8 bits and the row the low 13 bits (Lotus's 256 columns and 8,192 rows): signed offsets from the formula's cell when relative, otherwise the column or row itself. The bits between vary: `FF BF` and `FF 9F` are both −1, `EB 80` is −21 |
| `1A` | two references | a range given to a function with fixed arguments |

| Code | Operator | Code | Operator |
| --- | --- | --- | --- |
| `01` | `<` | `0A` | `/` |
| `02` | `<=` | `0B` | `^` (not typed: the emulator's paste can't send `^`) |
| `03` | `>` | `0C` | unary `+` |
| `04` | `>=` | `0D` | unary `−` |
| `05` | `<>` | `0E` | NOT |
| `06` | `=` | `0F` | AND |
| `07` | `+` | `10` | OR |
| `08` | `−` | `12` | brackets |
| `09` | `*` | | |

Comparisons give 1 or 0, as in Lotus.

| Code | Function | Code | Function | Code | Function |
| --- | --- | --- | --- | --- | --- |
| `1B` | ERR | `38` | LOWER | `55` | DATE |
| `1C` | FALSE | `39` | MINUTE | `58`, `5B` | DMAX, DSUM (and other D-functions), after `8D` |
| `1D` | NA | `3A` | MONTH | `5D` | FIND |
| `1E` | PI | `3C` | PROPER | `5E` | FV |
| `1F` | RAND | `3D` | ROWS | `5F` | HLOOKUP |
| `20` | NOW | `3F` | SECOND | `60` | IF |
| `21` | TRUE | `40` | SIN | `61` | INDEX |
| `22` | ABS | `41` | SQRT | `62` | MID |
| `23` | ACOS | `42` | TAN | `63` | PMT |
| `24` | ASIN | `43` | TIMEVALUE | `64` | PV |
| `25` | AT | `44` | TRIM | `65` | RATE |
| `26` | ATAN | `45` | UPPER | `66` | SLN |
| `27` | CELLPOINTER | `46` | VALUE | `67` | TERM |
| `28` | CHAR | `47` | YEAR | `68` | TIME |
| `29` | CODE | `48` | ATAN2 | `69` | VLOOKUP |
| `2A` | COLS | `49` | CELL | `6A` | DDB |
| `2B` | COS | `4A` | EXACT | `6B` | REPLACE |
| `2C` | DATEVALUE | `4B` | IRR | `6C` | SYD |
| `2D` | DAY | `4C` | LEFT | `6D` | AVG (list) |
| `2E` | EXP | `4D` | MOD | `6E` | CHOOSE (list) |
| `2F` | HOUR | `4E` | NPV | `6F` | COUNT (list) |
| `30` | INT | `50` | REPEAT | `70` | MAX (list) |
| `31` | ISERR | `51` | RIGHT | `71` | MIN (list) |
| `32` | ISNA | `52` | ROUND | `72` | STD (list) |
| `33` | ISNUMBER | `53` | STRING | `73` | SUM (list) |
| `34` | ISSTRING | `54` | CTERM | `74` | VAR (list) |
| `35` | LENGTH | | | | |
| `36` | LN | | | | |
| `37` | LOG | | | | |

A **list function** *F* (AVG to VAR above) is written as *F*+8, then its arguments, then *F*
and a u8 argument count. A range argument is *F*+`10` and the two references; any other
argument is its tokens followed by *F*+`18`. So `=SUM(A1:A2,A4)` in D13 is
`7B 83 <A1:A2> 19 <A4> 8B 73 02`, and `=CHOOSE(1,5,6,7)` is
`76 17 01 00 86 17 05 00 86 17 06 00 86 17 07 00 86 6E 04`.

### Translating to EPOC32 Sheet

Each translation was checked by recalculating the emulator's formulas and comparing the
results with those the 3a stored.

| EPOC16 | EPOC32 |
| --- | --- |
| comparisons give 1 or 0 | TRUE or FALSE |
| AVG, LENGTH, REPEAT, COLS, ISSTRING, LOG, AT | AVERAGE, LEN, REPT, COLUMNS, ISTEXT, LOG10, INDIRECT |
| COUNT (every cell that isn't blank) | COUNTA |
| STD, VAR (whole population: 0.75 and 0.5625 for 2 and 3.5) | STDEVP, VARP |
| YEAR (years since 1900: 98) | YEAR(x)−1900 |
| DATE(year, month, day), year from 1900 (98 is 1998, 105 is 2005) | DATE(year+1900, month, day) |
| CHOOSE(x, …), positions in FIND, MID, REPLACE, offsets in VLOOKUP and HLOOKUP: from 0 | from 1 |
| INDEX(range, column, row) from 0 | INDEX(range, row+1, column+1) |
| ERR, NA, CELL, CELLPOINTER, the D-functions | no equivalent: the cell keeps the value the Series 3 stored |

FV, PV and PMT take (amount, rate, periods) and give a positive result on the Series 3:
they become −FV(rate, periods, amount) and so on. The other financial functions take the
same arguments in the same order on both.

### Writing

A writer can apply the reverse of each translation, so a formula read from an EPOC16 file
writes back as its own tokens and a modern formula becomes the Lotus formula giving the
same result. Checked by recalculating such files in Sheet on the emulated 3a:

- Lotus's `&` takes only text and gives ERR for a number. A number literal is written as
  text, and a function whose result is a whole number (YEAR, MONTH, DAY, LEN, FIND, INT
  and the like) is wrapped in STRING(x,0), which reads back without it. A cell holding a
  number, joined with `&`, still gives ERR on the Series 3.
- VLOOKUP and HLOOKUP with a number looked up among text keys differ: Series 5 gives
  #N/A, Lotus treats the text as 0 and finds a row.
- A formula using a function the Series 3 lacks (SUMIF, IFERROR and others) can't be written; report the cell.

An unchanged file writes back byte for byte (all 72 genuine files and the emulator's) when
records that aren't modelled (window, page, printer, graphs) are kept in place, and a
formula no cell uses (the 3a leaves some) stays with its count.

## Dates

Lotus 1-2-3's day numbers, which equal Excel's: from 1 March 1900, the same as EPOC32 Sheet.

## Open questions

- Flag bits 6 and 7, and type 5, 14, 21 records.
- Graphs.
