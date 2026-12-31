#!/bin/sh
# Runs every reference tool on every sample. Exits non-zero on the first failure.
# Usage, from the repository root:  sh tests/run_all.sh
set -e
cd "$(dirname "$0")/.."
out=$(mktemp -d)
trap 'rm -rf "$out"' EXIT

echo "EPOC32 Agenda"
for f in samples/epoc32/agenda/*; do
  python3 tools/epoc32/psion_agenda.py "$f" > /dev/null
  python3 tools/epoc32/psion_agenda_rewrite.py "$f" "$out/rewritten" > /dev/null
done
python3 tests/check_agenda_write.py
python3 tools/epoc32/psion_view.py samples/epoc32/agenda/S5_OBJECTS -o "$out/objects" > /dev/null

echo "EPOC32 Sheet"
for f in samples/epoc32/sheet/*; do
  python3 tools/epoc32/psion_view.py "$f" -o "$out/sheet" > /dev/null
done

echo "EPOC32 and EPOC16 Data"
python3 tests/check_samples.py
for f in samples/epoc32/data/*/*; do python3 tools/epoc32/data_records.py "$f" > /dev/null; done

echo "EPOC16 Agenda"
for f in samples/epoc16/agenda/S3A_*.AGN samples/epoc16/agenda/S3C_*.AGN; do
  python3 tools/epoc16/psion3_agenda.py dump "$f" > /dev/null
done
for f in samples/epoc16/agenda/S3_*.AGN; do
  python3 tools/epoc16/psion3_original.py dump "$f" > /dev/null
done
python3 tools/epoc16/psion3_agenda.py add samples/epoc16/agenda/S3A_BLANK.AGN samples/epoc16/agenda/entries.json "$out/new.agn" > /dev/null
python3 tools/epoc16/psion3_agenda.py dump "$out/new.agn" > /dev/null
python3 tools/epoc16/psion3_original.py add samples/epoc16/agenda/S3_BLANK.AGN samples/epoc16/agenda/entries-series3.json "$out/old.agn" > /dev/null
python3 tools/epoc16/psion3_original.py dump "$out/old.agn" > /dev/null
python3 tools/epoc16/psion3_agenda.py memos samples/epoc16/agenda/S3A_SCRIPT.AGN "$out/memos.html" > /dev/null

echo "all ok"
