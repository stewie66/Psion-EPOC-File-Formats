# Psion EPOC file formats

Specifications, samples and reference tools for the files made by Psion's built-in
applications (**Agenda, Data, Word, Sheet, Sketch and Record**) on both generations of
Psion's EPOC operating system, worked out by reverse engineering and checked on emulated
and real machines.

Use it to import Psion documents into modern applications, or to write files that a Psion
opens.

## Organised by EPOC version

| Generation | Devices | Formats |
| --- | --- | --- |
| [**EPOC16** (SIBO)](docs/epoc16/README.md) | Series 3, 3a, 3c, 3mx, Siena, Workabout | [Container](docs/epoc16/container.md) · [Agenda (3a family)](docs/epoc16/agenda.md) · [Agenda (original Series 3)](docs/epoc16/agenda-series3.md) · [Data](docs/epoc16/data.md) · [Word](docs/epoc16/word.md) · [Sheet](docs/epoc16/sheet.md) |
| [**EPOC32** (ER1 to ER5)](docs/epoc32/README.md) | Series 5, 5mx, Revo, Series 7, netBook, netPad; Ericsson MC218, Geofox One, Osaris | [Container](docs/epoc32/container.md) · [Agenda](docs/epoc32/agenda.md) · [Data](docs/epoc32/data.md) · [Word](docs/epoc32/word.md) · [Sheet](docs/epoc32/sheet.md) · [Embedded objects, Sketch, Record](docs/epoc32/objects.md) |

The two generations share nothing at the file level: a Series 3 Agenda and a Series 5
Agenda are unrelated formats. [docs/devices.md](docs/devices.md) lists every device, its EPOC
version, which formats apply, and how far each was checked, with a table for identifying a
file from its first bytes.

## Status

| Format | EPOC16 | EPOC32 |
| --- | --- | --- |
| Agenda | Read and write; checked on emulated Series 3, 3a, 3c and 3mx | Read and write; checked on emulated Series 5, 5mx and Series 7 |
| Data | Read and write; checked on an emulated 3a | Read and write; checked on an emulated 5mx and with files from a real Series 5 |
| Word | Read and write; checked on an emulated 3a | Read and write; checked on an emulated 5mx and a real netBook |
| Sheet | Read and write, including formulas; checked on an emulated 3a | Read and write, including formulas; graphs read only; checked on an emulated 5mx |
| Sketch, Record | | Read |

Every fact is marked **Verified**, **Code**, **Header** or **Open** (EPOC16 documents use
**V**, **P** and **O**); see [docs/approach.md](docs/approach.md). Open items are listed at the
end of each format document. **Most testing used emulators**: work on copies of your data.

## Contents

| Path | What it is |
| --- | --- |
| [docs/devices.md](docs/devices.md) | EPOC versions and devices, and which document applies |
| [docs/approach.md](docs/approach.md) | How the formats were reverse engineered, the evidence used, and how to extend the work |
| [docs/testing.md](docs/testing.md) | Every test, the machine it ran on, and the result |
| [docs/epoc16/](docs/epoc16/README.md), [docs/epoc32/](docs/epoc32/README.md) | The format specifications |
| [samples/](samples/README.md) | Files made on emulators and a real Series 5, with their expected contents |
| [tools/epoc16/](tools/epoc16), [tools/epoc32/](tools/epoc32) | Reference readers and writers in Python 3 (standard library) |
| [tools/emulator/](tools/emulator) | Scripts that drive the Psion emulator to make samples and check written files |
| [tests/](tests) | `run_all.sh` runs every tool on every sample; `check_samples.py` checks Data values; `check_agenda_write.py` checks the EPOC32 Agenda writer |
| [AGENTS.md](AGENTS.md) | Rules for coding agents building importers and exporters |

## Quick start

Python 3, standard library only. From the repository root:

```sh
sh tests/run_all.sh                                                # decode every sample
python3 tools/epoc32/psion_agenda.py samples/epoc32/agenda/S5_TYPED
python3 tools/epoc32/psion_view.py samples/epoc32/agenda/S5_OBJECTS -o /tmp/objects
python3 tools/epoc32/s5data.py samples/epoc32/data/real-device/types.dat
python3 tools/epoc16/psion3_agenda.py dump samples/epoc16/agenda/S3A_TYPED.AGN
python3 tools/epoc16/s3data.py samples/epoc16/data/S3DATA.DBF
```

## Credits, copyright and licences

This work builds on information from other people's documentation of Psion file formats,
including Psion's own published notes and SDK, psiconv, OpoLua and the Psionics files.
[ACKNOWLEDGEMENTS.md](ACKNOWLEDGEMENTS.md#where-other-peoples-work-was-used) lists, format by
format, where their work was used.

The research, reverse engineering, code and documentation were produced with **Claude**,
Anthropic's AI model, at the direction of the repository owner. Emulator testing used the
Psion Web Emulator by Joe Haines (https://joehaines.com/psion). Every source and tool is
credited in [ACKNOWLEDGEMENTS.md](ACKNOWLEDGEMENTS.md).

Copyright © 2026 Stewart Dunn. Documentation and samples: [CC BY 4.0](LICENSE). Code:
[MIT](LICENSE-CODE). Third-party copyrights and trademarks are listed in
[NOTICE.md](NOTICE.md). No Psion ROMs, SDK files, emulator code or third-party documents are
included. Psion, EPOC and Symbian are trademarks of their owners; this project is not
affiliated with them.

Corrections and samples from real machines, especially the untested ones listed in
[docs/devices.md](docs/devices.md), are welcome.
