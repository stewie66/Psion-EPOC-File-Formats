# Instructions for coding agents

This repository documents Psion file formats for importing and exporting. Start with
[docs/devices.md](docs/devices.md) to pick the generation (EPOC16 or EPOC32) and the format
document, then read that generation's container document before the application's.

## Rules

- Identify a file from its content (signature or UIDs), never its name or extension.
- Build the importer first, then the exporter.
- Records are packed with no padding or tags in most formats. If a record cannot be
  decoded, report where (stream, cluster, offset) and skip what cannot be bounded. Never drop
  data silently.
- Keep every field you do not map (ids, attributes, symbols, styles, settings streams and
  records), so a re-export is faithful.
- Dates and times are local, with no time zone.
- Text is Windows-1252 on EPOC32 and code page 850 on EPOC16. Replace characters outside the
  code page visibly, and warn.
- Export by starting from a blank file made on the target machine (the `*_BLANK` samples
  for Agenda). Never carry old entries along with a template.
- Follow the writing rules exactly: Psion applications reject a **whole file** as *Corrupt*
  for one bad value (Agenda repeat masks and week starts; Word paragraph runs; Sheet
  formula and name order).
- EPOC32 Agenda: store text over 128 bytes in its own stream; day-note alarms use base
  0xFFFF; replace the euro sign for an early Series 5;
  never write an alarm on a crossed-out entry; divide lines with 0x07, never a second
  paragraph; order exception dates by low byte.
- EPOC16 Agenda: a repeat record points at its entry by file offset; recalculate if records
  move. Limit Series 3a titles to 254 characters.
- Password-protected documents and memos: detect, report and preserve byte for byte. Do not
  attempt to decrypt them.
- Treat **Open** (or **O**) as unknown and **Header** (or **P**) as unconfirmed. Do not guess.

## Checks

Run `sh tests/run_all.sh` after any change to the tools; every sample must decode. For your
own code, compare its output with the reference tools on every sample, then follow the
acceptance tests in the format document (export, open in the Psion application on an
emulator or a device, edit and save there, import again).
