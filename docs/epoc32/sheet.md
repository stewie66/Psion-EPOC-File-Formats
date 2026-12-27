# EPOC32 Sheet file format

Sheet files from EPOC32 machines (Series 5, 5mx, Revo, Series 7, netBook and licensees; see
[devices.md](../devices.md)). The EPOC16 Sheet format is unrelated:
[../epoc16/sheet.md](../epoc16/sheet.md).

All integers are little-endian. Sizes are in twips (1/20 point). *Cardinality* and *string*
are the encodings in [container.md](container.md#primitive-encodings). Text is Windows-1252.
The reference reader is `tools/epoc32/psion_sheet.py` (cells and values; formulas are not
decoded by it).

## How far to trust this

| Checked against | Result |
| --- | --- |
| The netBook's 11 example Sheet files (Home budget, Bank account, Fuel usage and others; Psion's files, not included) | Every file reads; every formula decodes and **re-encodes to the exact bytes the Psion wrote**; recalculating every formula gives the result the Psion saved, apart from cells that depend on NOW or TODAY |
| 11 more real worksheets from a netBook backup (third-party: Running Log, Flightplan, Trip Calculation, centiles and others; not included) | The same |
| psiconv's format notes (GPL; facts used, no code copied) | Function numbers and the formula and name layouts agree with the files above |
| Series 5mx User Guide, Sheet chapter | Entry rules, references, names and number formats |
| A writer built to this document | All 11 example files and the 7 other files without graphs save **byte for byte identical** to the originals. In the emulated Series 5mx (web emulator, December 2026), Sheet opened a new worksheet written to these rules, and Home budgets edited with a changed value, an inserted row, new text and bold cells, and new formulas (see "File layout" for the one rule this needed) |

Not yet checked: number-typed names, graphs after edits.
Nothing was tested on real hardware.


## File

A direct file store with UIDs `10000037`, `1000006D`, `10000088` (Sheet), the UID checksum,
and the stream dictionary offset at byte 16 ([container.md](container.md#direct-file-store)). A dictionary entry `0x100000CD`
means the file is password protected.

| Stream | Content |
| --- | --- |
| `0x10000089` | application id `0x10000088`, then "Sheet.app" |
| `0x1000011D` | workbook (below) |
| `0x1000011F` | Sheet's [view state](#view-state) |
| `0x10000121` | [graphs](#graphs) |
| `0x10000105` | page setup, as in Word ([word.md](word.md#page-setup)) |


## View state (stream `0x1000011F`)

| Field | Content |
| --- | --- |
| u8 | 2 |
| u32, u32 | the cursor's row and column, from 0 |
| u8 | 1 if the file was left in Graph view, 0 if it was left showing the cells |
| rest | not decoded (zoom and scroll position are likely here) |

The Graph view byte is 1 in the three samples in `samples/epoc32/sheet/`, saved from Graph
view, and 0 in worksheets left showing their cells, including one that has a graph. Which graph
is on show when a file has several is not known.


## Workbook (stream `0x1000011D`)

u8 version (2, or 4 with a name section), then u32 offsets of: info, formula list, worksheet
list, name list, and if version 4 the sheet name section.

| Section | Layout |
| --- | --- |
| Info | u8 2, cardinality *n*, u8 flags: 1 auto recalculation, 2 always set. *n* equals the number of formula cells in 12 of 14 files and is larger in the other two (160 for 11, 256 for 18). A writer can use the larger of the stored *n* and the number of formula cells; a new file with one formula cell and *n* 0 also opened |
| Formula list | u8 2, cardinality count, each formula as below |
| Worksheet list | u8 2, cardinality count, each u8 (0), u32 worksheet offset. Every sample had one worksheet |
| Name list | u8 2, cardinality count, each name as below |
| Sheet name | u8 2, string ("Sheet1" in every sample) |

### Names (Insert ▸ Name)

| Field | Content |
| --- | --- |
| string | the name, such as `TravelUnits` |
| u8 | type: 0 integer, 1 number, 2 text, 3 cell, 4 range |
| value | 0: i32 (not seen); 1: 8-byte IEEE double (not seen); 2: string (not seen); 3: u8 worksheet (0), u32 row, u32 column; 4: u8 worksheet, u32 row, u32 column, u32 last row, u32 last column (not seen) |
| u32 | the name's id, which formulas use |

Rows and columns count from 0. Fuel usage's `TravelUnits` is type 3, row 6, column 11 (L7),
id 7, and `=IF(…,TravelUnits,1)` stores token `25 07 00 00 00`.

### Worksheet

u8 (4 in every sample), u8 show zero values, the default cell layout, then u32 offsets of row
formats, column formats, cells and grid, and **in version 4 workbooks only** a fifth section
(4 zero bytes in the blank file). Version 2 workbooks have four offsets.

The grid's tail, after its size lists, holds page breaks and frozen panes (psiconv) and then
bytes no source describes (`00 00 00 00 FF FF FF` in the blank file); keep it whole.

### Cell formatting

The paragraph list in a cell layout uses `01` shading colour, `05` horizontal alignment (0 left,
1 centre, 2 right; absent means General), `06` vertical alignment (0 top, 1 centre, 2 bottom;
2 on almost every cell), `0F` wrap, and `11` to `14` borders (top, bottom, left, right: u8
style, u32 width in twips, colour, u8 1), written in that order. The character list puts
`20` underline and `19` colour before `1C` size, `1D` italic, `1E` bold and `22` font.

### File layout

Every sample is laid out the same way: header, view state (`0x1000011F`), page setup, then the
workbook sections in this order: info, formula list, row formats, column formats, the fifth
section, cells, grid, worksheet record, worksheet list, sheet name, names, workbook header;
then the graph stream, the application id stream and the dictionary. The formula list keeps
entries no cell uses any more.

**The formula list is sorted by its bytes, in descending order** (a shorter entry that is a
prefix of a longer one comes after it). Every sample's list is sorted this way, and when
Sheet on the emulated 5mx was made to type `=SUM(B2:M2)*2` into Home budget's O2 and save, it
inserted the new entry second, where that order puts it. A file with an entry out of order
is reported **Corrupt**. Cells refer to entries by number counted from the end, so adding an
entry changes the numbers of the cells that use entries before it. Unused entries may stay.
A writer following these rules produced the same file Sheet saved for that edit, apart from
Sheet's cursor and scroll position (view state stream, and one byte of the grid).

Graph data lies outside the graph stream and is found by offset, so to change a file with
graphs, keep the old bytes and add the new workbook after the old one.

### Cells and formulas

As [Cell records](#cell-records). A cell with flag `0x08` ends with a cardinality *n*: its formula is entry
`count − 1 − n` of the formula list. **Cells filled from one formula share one entry**,
because references are stored relative to the cell (below): Home budget's twelve monthly
totals B10 to M10 all use one formula.

Cells are stored in row order. The position's low two bits were 0 in every sample. Flag
`0x04` marks cells that stay **unlocked** under Tools ▸ Protection (inferred: the example
templates set it on their input cells, mostly blank cells that exist only to carry it).
Whole numbers may be stored as integers (type 1) or doubles (type 4), and Sheet does both
for typed values, so a writer must keep each cell's choice to reproduce a file.

The cell list's second byte was 0 or 1; its meaning is unknown.

A formula cell also stores its last result as its value, with the type of that result.
`=IF(B11<>"",…,"")` on an empty month stores an empty string (type 5, length 0).


### Cell records

u8 2, u8 0, cardinality count, then each cell:

| Field | Meaning |
| --- | --- |
| 3 bytes, as a number `p` | column = `(p >> 2) & 0xFF`, row = `(p >> 10) & 0x3FFF`, both from 0 |
| u8 flags | 0x08 has formula, 0x10 has layout, bits 5 to 7 type |
| value | by type, below |
| layout | if flag 0x10 |
| cardinality | if flag 0x08: formula number, counted back from the end of the formula list |

| Type | Value |
| --- | --- |
| 0 | blank |
| 1 | i32 |
| 2 | u8 boolean |
| 3 | u16 error: 1 #NULL!, 2 #DIV/0!, 3 #VALUE!, 4 #REF!, 5 #NAME?, 6 #NUM!, 7 #N/A |
| 4 | 8-byte IEEE double |
| 5 | string |


### Cell layout

u8 2, u8 flags; then, if flag 1, a paragraph list; if flag 2, a character list; if
flag 4, a number format: u8 2, u8 code, u8 `decimals * 2`.

A cell takes the sheet default, overridden by its column, then its row, then its own
layout. (The order between row and column is a choice of the reference viewer.)

The layout's paragraph list carries the cell's **shading** (code 01) and **borders**
(codes 11 to 14), and its character list the font, bold and italic, as in Word (see
[Cell formatting](#cell-formatting)). The reference viewer does not draw them.

Row and column format lists: u8 2, cardinality count, each cardinality number, layout.

| Code | Format | Code | Format |
| --- | --- | --- | --- |
| 00 | general | 08 | percent |
| 02 | fixed | 0A | thousands separators |
| 04 | scientific | 0C | true/false |
| 06 | currency (symbol not stored in the sheet) | 0E | text |
| 10 to 34 (even) | dates and date-times | 36 to 3C (even) | times |

`DATE_FORMATS` in `tools/epoc32/psion_view.py` lists each date code. Dates are days since
30 December 1899 ([Dates](#dates)). The format patterns come from psiconv and were **not**
checked on a Psion.


### Grid

u8 flags (1 column titles, 2 row titles, 4 vertical lines, 8 horizontal lines), 3
bytes, four u32 (first row, first column, last row, last column), then for rows and
then columns: u32 default size, cardinality count, each u32 number and u32 size. The
rest (page breaks, frozen panes) is not read.


## Formulas

A formula entry is a length, encoded like a string's (cardinality `length × 2 + 1`), then that
many bytes of tokens in **postfix order**, ending with `0x15`.

`=IF(B11<>"",B11-B10,"")` in B12 is:

```
27 01 80 00 00 00   B11 (row −1, column +0)
26 00               ""
05                  <>
27 01 80 00 00 00   B11
27 02 80 00 00 00   B10 (row −2)
08                  −
26 00               ""
34                  IF, 3 values
15                  end
```

### Values

| Token | Then | Meaning |
| --- | --- | --- |
| `1F` | 8-byte IEEE double | number |
| `20` | i32 | whole number; Sheet uses it for every whole number in a formula |
| `25` | u32 | a name, by its id in the name list |
| `26` | u8 length, bytes | text, at most 255 characters |
| `27` | reference | a cell |
| `28` | reference, reference | a range, as a value or a fixed-argument function's argument (VLOOKUP's table) |
| `29` | reference, reference | a range given as one argument of a list function (SUM's) |

A **reference** is 5 bytes: u16 row, u16 column, u8 0. In each u16, bit 14 (`0x4000`) means
absolute (`$`) and the low 14 bits are the row or column, from 0. Otherwise the value is an
offset from the formula's own cell: the low 14 bits are the distance and bit 15 (`0x8000`)
makes it negative. So `02 40 05 40` is `$F$3`, `00 00 01 80` is one column to the left in
the same row, and `0F 00 04 00` is 15 rows down and 4 columns right. Mixed references set the
bit on one part only.

### Operators

Each takes its operands from the values before it.

| Token | Operator | Token | Operator |
| --- | --- | --- | --- |
| `01` | `<` | `0A` | `/` |
| `02` | `<=` | `0B` | `^` |
| `03` | `>` | `0C` | unary `+` |
| `04` | `>=` | `0D` | unary `−` |
| `05` | `<>` | `0E` | NOT |
| `06` | `=` | `0F` | AND |
| `07` | `+` | `10` | OR |
| `08` | `−` | `11` | `&` (join text) |
| `09` | `*` | `12` | brackets the person typed; no effect on the value |

`13`, `14`, `16` to `1E`, `21` to `24` and `2C` to `32` were not seen. AND, OR and NOT can be
shown as functions, `AND(a,b)`, which Excel and Numbers also read.

### Functions

Functions with a fixed number of arguments take them from the values before them, like
operators. Functions with a list of arguments are framed:

```
F  argument  2A  argument  …  2B  F  u16 count
```

where each argument is its own token sequence. `=SUM(B2:B8)` in B10 is
`98 29 08 80 00 00 00 02 80 00 00 00 2B 98 01 00`.

Codes run from `33` in this order (psiconv's table; ✓ marks those seen in the samples).

| Code | Function | Arguments | Code | Function | Arguments |
| --- | --- | --- | --- | --- | --- |
| 33 | FALSE | 0 | 68 | TIMEVALUE | 1 |
| 34 | IF ✓ | 3 | 69 | YEAR ✓ | 1 |
| 35 | TRUE | 0 | 6A | ABS | 1 |
| 36 | CELL | 2 | 6B | ACOS | 1 |
| 37 | ERRORTYPE | 0 | 6C | ASIN | 1 |
| 38 | ISBLANK ✓ | 1 | 6D | ATAN | 1 |
| 39 | ISERR ✓ | 1 | 6E | ATAN2 | 2 |
| 3A | ISERROR | 1 | 6F | COS | 1 |
| 3B | ISLOGICAL | 1 | 70 | DEGREES | 1 (psiconv says 0) |
| 3C | ISNA | 1 | 71 | EXP | 1 |
| 3D | ISNONTEXT | 1 | 72 | FACT | 1 |
| 3E | ISNUMBER | 1 | 73 | INT | 1 |
| 3F | ISTEXT ✓ | 1 | 74 | LN | 1 |
| 40 | N | 1 | 75 | LOG10 | 1 |
| 41 | TYPE | 1 | 76 | MOD | 2 |
| 42 | ADDRESS | 2 | 77 | PI | 0 |
| 43 | COLUMN | 1 | 78 | RADIANS | 1 |
| 44 | COLUMNS | 1 | 79 | RAND | 0 |
| 45 | HLOOKUP | 3 | 7A | ROUND | 2 |
| 46 | INDEX ✓ | 3 | 7B | SIGN | 1 |
| 47 | INDIRECT | 1 | 7C | SIN | 1 |
| 48 | LOOKUP | 3 | 7D | SQRT | 1 |
| 49 | OFFSET | 3 | 7E | SUMPRODUCT | 2 |
| 4A | ROW | 1 | 7F | TAN | 1 |
| 4B | ROWS | 1 | 80 | TRUNC ✓ | 1 |
| 4C | VLOOKUP ✓ | 3 | 81 | CTERM | 3 |
| 4D | CHAR | 1 | 82 | DDB | 4 |
| 4E | CODE | 1 | 83 | FV | 3 |
| 4F | EXACT | 2 | 84 | IRR | 2 |
| 50 | FIND | 3 | 85 | NPV | 2 |
| 51 | LEFT | 2 | 86 | PMT | 3 |
| 52 | LEN | 1 | 87 | PV | 3 |
| 53 | LOWER | 1 | 88 | RATE | 3 |
| 54 | MID | 3 | 89 | SLN | 3 |
| 55 | PROPER | 1 | 8A | SYD | 4 |
| 56 | REPLACE | 4 | 8B | TERM | 3 |
| 57 | REPT | 2 | 8C | COMBIN | 2 |
| 58 | RIGHT | 2 | 8D | PERMUT | 2 |
| 59 | STRING | 2 | 8E | AVERAGE | list |
| 5A | T | 1 | 8F | CHOOSE | list |
| 5B | TRIM | 1 | 90 | COUNT | list |
| 5C | UPPER | 1 | 91 | COUNTA | list |
| 5D | VALUE | 1 | 92 | COUNTBLANK | list |
| 5E | DATE ✓ | 3 | 93 | MAX ✓ | list |
| 5F | DATEVALUE | 1 | 94 | MIN ✓ | list |
| 60 | DAY ✓ | 1 | 95 | PRODUCT | list |
| 61 | HOUR | 1 | 96 | STDEVP | list |
| 62 | MINUTE | 1 | 97 | STDEV | list |
| 63 | MONTH ✓ | 1 | 98 | SUM ✓ | list |
| 64 | NOW ✓ | 0 | 99 | SUMSQ | list |
| 65 | SECOND | 1 | 9A | VARP | list |
| 66 | TODAY ✓ | 0 | 9B | VAR | list |
| 67 | TIME | 3 | | | |

FV, PV and PMT take Excel's order, `PMT(rate, periods, principal)`, and give money paid out as
a negative number: Sheet on the emulated 5mx calculated `PMT(300,0.085,5)` as −3902.52,
`PV(80,0.1,5)` as −0.0222 and `FV(50,0.06,5)` as −0.0266, Excel's results for those
arguments. RATE, CTERM, SLN, SYD, DDB, NPV and IRR gave the results of the order the
function list shows, such as `RATE(future value, present value, periods)`.


## Graphs

Decoded from graphs made in Sheet on an emulated 5mx with known data (A1:C5: Fruit, Qty,
Cost; four rows), each saved with a different type and title (Graph view's Menu key opens
Graph settings), and checked against the genuine files' graphs (Running Log, WB-150,
WB-172, and centiles with five). The samples are
`samples/epoc32/sheet/Fruit_graph`, `Fruit_pie` and `Fruit_line`. Making a new graph is not
specified: keep a file's graph bytes and add a new workbook after the old one.

**A graph refers to cells by fixed row and column numbers.** If a writer inserts or deletes rows
or columns, it must change the graph's ranges too, or the graph shows the wrong cells. Ranges are
a fixed size, so they can be changed where they are: the x axis's category labels, both copies of
each series' range (keep the second one row later if it was) and an XY graph's x values. The
ranges are verified for reading; a file changed this way has not been opened in Sheet, and no
sample has an XY graph.

Graph stream `0x10000121`: u8 2, cardinality (the number of graphs), u8 0, then a u32
offset for each graph. A graph:

| Field | |
| --- | --- |
| u8 | 2 |
| u32 | offset of the axes part |
| u32 | number of series |
| u32 | type: 0 line, 1 column, 2 stacked column, 3 bar, 4 stacked bar, 5 XY, 6 pie (the order of Graph settings' Type list) |
| u32 × series | offset of each series |
| fonts | variable (a typeface name appears in some); then `00 00 00 0A 00 00` |
| string | the graph's name ("Graph 1") |

Axes part: u8 2, u8, ten u32 (layout rectangles), the title, then the x axis and the y
axis. Each axis: u32, 5 bytes, its title ("Age"), four doubles (the scale: for the y axis
of 0–7 in steps of 1, 1, 0, 7, 1), `02 01 00`, a range (the x axis's category labels,
A2:A5 here; zeros for none) and u8.

A range is four u32: first row, first column, last row, last column, from 0 (so A1:A1 is
all zeros).

Series: u8 2, u8 1, the range twice (Sheet's own copy sometimes starts a row later), 11
bytes (the series' number among them), the colour as RGB and a 0 byte (`AAAAAA`, `555555`,
`000000` by default), the name ("Qty", from the heading above the range, or "Range 1").
An XY graph's series add a range (the x values); a pie's add a byte.

Made from a selection with a heading row and label column, as Ctrl+Q makes it, Sheet takes
the first column as categories, each other column as a series and the headings as names.


## Dates

A date is a number of days, with the time of day as the fraction. **Day 0 is 30 December
1899**, in the ordinary calendar. Sheet on the emulated 5mx stored:

| Entered | Stored |
| --- | --- |
| 1 Jan 1900 | 2 |
| 28 Feb 1900 | 60 |
| 1 Mar 1900 | 61 |
| 1 Jan 2000 | 36526 |
| `=DATE(1900,3,1)-DATE(1900,2,28)` | 1 |

This corrects psiconv's 31 December 1899, which shows every date a day early. Excel numbers dates the same way from 1 March 1900, but
counts a 29 February 1900 that never was, so its numbers for January and February 1900 are
one lower than Sheet's.


## Number formats

As [Cell layout](#cell-layout): u8 2, u8 code, u8 `decimals × 2`. The codes `10` to `3C` are
the date and time formats; their patterns are listed in
`DATE_FORMATS` in `tools/epoc32/psion_view.py` (from psiconv, not checked on a Psion).


## Checked in the emulated Series 5mx

A generated test workbook (475 cells using every format, four names and most functions)
opens in Sheet, and after re-entering one input Sheet's recalculated values match an
independent recalculation in every cell. Making it showed:

- **Names are listed newest first**, by descending id, as Fuel usage's are. With two or more
  names in ascending order, Sheet reports the file **Corrupt**.
- A cell's character formatting (bold, italic, size, colour) without a font name draws in a
  serif font, so set the font, normally Arial, with it.
- A range name written as type 4 above opened, but `AVERAGE(name)` on it gave #VALUE!, so that
  layout is still unconfirmed.
- `STRING(1756.625,2)` gives `1756.63` in Sheet; plain binary rounding gives `1756.62`.


## Open questions

- Graphs: what's known is above. The rest of the view state (`0x1000011F`), page breaks and frozen
  panes in the grid section, and the worksheet's last section are not decoded. psiconv's
  layout for frozen panes doesn't match the files; none of the 22 had panes frozen.
- Integer, number, text and range names were not in any sample.
- More than one worksheet was never seen.
- What the info number counts when it's larger than the number of formula cells. Sheet set
  it to 48 after the formula above was added to Home budget's 47.
