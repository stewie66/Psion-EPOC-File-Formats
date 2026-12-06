# Copyright, licences and trademarks

## This repository

Copyright © 2026 Stewart Dunn.

| Part | Licence | File |
| --- | --- | --- |
| Documentation (`README.md`, `docs/`, `samples/README.md` and the other Markdown files), screenshots in `docs/images/`, and the sample files in `samples/` | [Creative Commons Attribution 4.0 International](https://creativecommons.org/licenses/by/4.0/) (CC BY 4.0) | [LICENSE](LICENSE) |
| Code (`tools/`, `tests/`) | MIT | [LICENSE-CODE](LICENSE-CODE) |

To credit this work under CC BY 4.0, a line such as this is enough:

> Psion EPOC file formats, by Stewart Dunn, https://github.com/stewie66/Psion-EPOC-File-Formats-, CC BY 4.0.

The licences cover only what was made for this project. They do not grant rights to
anything owned by others, listed below.

## What belongs to others

- **Facts about file formats** are not owned by anyone here; the descriptions of them are.
- **Psion software.** The sample files were made with Psion's applications and contain the
  default settings those applications write into every new file (for example blank
  template streams, default labels and style names). Screenshots in `docs/images/` show
  Psion's applications running on an emulator. Psion software and ROMs remain the property
  of their copyright owners. No ROM image, SDK file or Psion program is included.
- **Psion and Symbian documentation**, the EPOC SDK, the Psionics files and the user guides
  were used as references and are not included. Some details in the format documents were
  first published there; see [ACKNOWLEDGEMENTS.md](ACKNOWLEDGEMENTS.md).
- **Third-party documents** used for testing (netBook examples, PsiWin examples, archive
  readmes and worksheets, help files) are not included.
- **The Psion emulator** by Joe Haines is used, not included. `tools/emulator/drive.cpp` is
  built against its source, under that project's own licence.

## OpoLua

The 16- and 256-colour palettes in `tools/epoc32/psion_objects.py` are taken from OpoLua's
`core/src/mbm.lua`, under this licence:

```text
Copyright (c) 2021-2026 Jason Morley, Tom Sutcliffe

Permission is hereby granted, free of charge, to any person obtaining a copy
of this software and associated documentation files (the "Software"), to deal
in the Software without restriction, including without limitation the rights
to use, copy, modify, merge, publish, distribute, sublicense, and/or sell
copies of the Software, and to permit persons to whom the Software is
furnished to do so, subject to the following conditions:

The above copyright notice and this permission notice shall be included in all
copies or substantial portions of the Software.

THE SOFTWARE IS PROVIDED "AS IS", WITHOUT WARRANTY OF ANY KIND, EXPRESS OR
IMPLIED, INCLUDING BUT NOT LIMITED TO THE WARRANTIES OF MERCHANTABILITY,
FITNESS FOR A PARTICULAR PURPOSE AND NONINFRINGEMENT. IN NO EVENT SHALL THE
AUTHORS OR COPYRIGHT HOLDERS BE LIABLE FOR ANY CLAIM, DAMAGES OR OTHER
LIABILITY, WHETHER IN AN ACTION OF CONTRACT, TORT OR OTHERWISE, ARISING FROM,
OUT OF OR IN CONNECTION WITH THE SOFTWARE OR THE USE OR OTHER DEALINGS IN THE
SOFTWARE.
```

## Trademarks

Psion, Series 3, Series 5, Series 7, Siena, Workabout, Revo, netBook and netPad are, or
were, trademarks of Psion and its successors. EPOC and Symbian are trademarks of their
owners. Ericsson, Geofox, Oregon Scientific, Osaris, Diamond, Lotus 1-2-3 and Excel are
trademarks of their respective owners. Names are used only to identify the products the
formats belong to.

This project is not affiliated with, or endorsed by, any of these companies or by any
project listed in the acknowledgements.

## No warranty

The formats were reverse engineered and the work has not been tested on every machine.
Work on **copies** of your data. The documentation is provided as is, under the terms of
CC BY 4.0, and the code under the terms of the MIT licence, both without warranty.
