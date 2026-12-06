# Reverse engineering approach

How the formats in this repository were worked out, how far each kind of evidence can be
trusted, and how to repeat or extend the work.

## Principles

1. **Evidence first.** Every fact in a format document carries a status. A layout that
   decodes the samples is not proof that the meaning is right; a Psion displaying a file
   written by script is much stronger evidence.
2. **One change at a time.** Most samples were made by changing one thing in a Psion
   application, saving, and comparing the file with the one before. Values typed are
   distinctive (`a`, `b`, `n001`, dates in a chosen month) so they can be found in hex.
3. **Read, then write, then let the Psion judge.** A reader is built first and run on
   every sample with no bytes left over. A writer comes second, and its files are opened
   on an emulated or real Psion, edited there, saved and read back.
4. **Keep what is not understood.** Readers report unknown records and keep their bytes;
   writers start from a blank file made on the target machine, so settings that are not
   decoded keep Psion's own values.
5. **No Psion code or ROMs in the repository.** The SDK, ROMs and emulator are used, not
   copied. Genuine third-party documents were used for testing but are not included.

## Status labels

The documents were written at different times and use two sets of labels. They mean the
same things:

| EPOC32 documents | EPOC16 documents | Meaning |
| --- | --- | --- |
| Verified | V | Matched bytes written by the Psion application, or the application displayed script-written bytes correctly, on an emulator or a real device |
| Code | | Read from disassembly of the ER5 SDK's libraries, or what a working reader or writer does consistently with every sample, not separately tested |
| Header | P | From Psion's or Symbian's own headers or published format notes, not exercised here |
| Open | O | Unknown, inferred or untested. Do not rely on it |

## Sources of evidence

| Source | Used for | Generation |
| --- | --- | --- |
| Psion's published format notes (`AGENDA3A.FMT`, `AGENDA.FMT`, `WORD.FMT`, `DBF.FMT`), via doc.psion.info and the Psionics files | Starting layouts for EPOC16 Agenda, Word and the DBF container | EPOC16 |
| The EPOC ER5 C++ SDK: C++ headers (`AGM*.H`, `TXTETEXT.H`, `FLDDEF.H`, `FLDBLTIN.H`, the DBMS headers), the `sysdoc` format notes and sample documents | Names of fields and bits, store layout, DBMS column types, Word fields | EPOC32 |
| Disassembly of the SDK's `AGNMODEL.DLL` and `ESTOR.DLL` (with pefile and Capstone) | Agenda record order, TOC selection, cardinality encoding | EPOC32 |
| psiconv's format notes | Starting points for Word, Sheet, Sketch and Record; some of its details proved wrong (Sheet's date base, the frozen-pane layout) | EPOC32 |
| OpoLua | An independent implementation of the permanent file store and checksums; colour palettes | EPOC32 |
| Files made in Psion applications on emulators | Controlled samples for every format | Both |
| Files made on a real Series 5 | Data samples, confirming the emulator's results | EPOC32 |
| Files from a real netBook | Word documents for comparison, and the first "Corrupt" verdict on a written file | EPOC32 |
| Genuine third-party documents (readmes, worksheets, help files) | Breadth: hundreds of files read with structural checks | Both |
| Psion's user guides (Series 3c, Series 5mx) | What each application lets a user do, so samples cover it | Both |

## Methods

### Controlled samples on an emulator

Psion applications were driven in Joe Haines' Psion emulator, which runs real Psion ROMs:

- **Headless driver** (EPOC32): `tools/emulator/drive.cpp` is a small command-line front end
  for the emulator's C++ core. It accepts commands such as `run 5`, `key 22 78` (Ctrl+N),
  `tap x y`, `shot f.pgm`, `newcard 8`, `savecard card.img` and `ram ram.bin` from a command
  file, so an experiment can be scripted from boot to file. `tools/emulator/c.sh` sends
  commands and waits for a sync marker; `k.py` turns text into key codes; `fat2.py` extracts
  files from a saved CompactFlash image; `rec.py` finds Data files in a RAM dump. Set
  `PSION_WORK` to the working folder.
- **Web emulator with Playwright** (both generations): `tools/emulator/psion-emulator.js` boots
  the browser emulator at joehaines.com/psion, puts files on an emulated CompactFlash card
  or Flash SSD, and takes screenshots. The `make-*.js` scripts type known content into an
  application and download what it saves; the `open-in-*.js` scripts open written files
  and record what the application shows, including a *Corrupt* message.

Lessons from doing this:

- The emulator process stops when an agent's turn ends, so each experiment must run from a
  fresh boot to the saved file in one go.
- The user interface desynchronises easily (a shortcut landing in the Find box, a dialog
  left open). Take screenshots after each step and restart rather than continue.
- Pick the drive deliberately: files on C: survive only in a RAM dump.
- The emulator cannot type some characters (the minus key in number fields, accented
  letters through Paste on the 3a); use a real device for those.

### Real devices

Where the emulator could not answer a question, or to confirm it, a real machine was used:
precise "make these files" lists (labels, entries and values to type) were followed on a
Series 5, and the files compared byte for byte with the emulator's. Word files written to
these rules were opened on a real netBook.

### Disassembly

Where no sample showed a case (a dirty store, the TOC choice, the extended data block), the
answer was read from the ER5 SDK's libraries. Such facts are marked **Code** until a sample
exercises them.

### Round trips and fuzzing

- Every reader is run on every sample, with checks for bytes left over.
- Store rewriters rebuild each sample and read it back to the same streams.
- Writers re-encode samples and compare bytes: Sheet formulas re-encode to exactly the
  bytes the Psion wrote; Data records do the same.
- The EPOC16 Agenda reader was run on 60,000 randomly corrupted files with no unexpected
  exceptions.

### Acceptance by the Psion

The final test for any written file: it opens in the Psion application, displays what was
written, can be edited and saved there, and reads back. The results are in
[testing.md](testing.md). Agenda and Word both showed that a Psion rejects the **whole file**
for one bad value (*Corrupt*), so writers must follow the rules in each document exactly.

## How the work was done

The research, reverse engineering, reference code, tests and documentation were produced
by **Claude**, Anthropic's AI model, used directly and through coding-agent tools, working at
the direction of the repository owner, who also made the real-device samples and ran the
real netBook test. The work has not been independently reviewed. Credits for every source
and tool are in [ACKNOWLEDGEMENTS.md](../ACKNOWLEDGEMENTS.md).

## Extending the work

1. Pick an **Open** item from a format document.
2. Design the smallest sample that answers it, with values you can find in hex.
3. Make it on an emulator (or a real device), decode it with the reference reader, and
   compare with the expected values.
4. Record the result, with the sample, and change the status of the fact.
5. Update the reference reader so it still decodes every sample, and run `tests/run_all.sh`.
