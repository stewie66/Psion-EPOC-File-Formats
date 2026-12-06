#!/bin/sh
# usage: c.sh "cmd;cmd;..."  -> sends commands, waits, converts screen to png
W=${PSION_WORK:-/tmp/psion-work}; cd "$W"
n=$(date +%s%N)
echo "$1" | tr ';' '\n' >> cmds
printf 'shot s.pgm\nsync %s\n' $n >> cmds
i=0; while ! grep -q "SYNC $n" log; do sleep 0.3; i=$((i+1)); [ $i -gt 1800 ] && echo TIMEOUT && break; done
grep -E "SYNC $n|attach|saved" log | tail -3
python3 -I -c "from PIL import Image; Image.open('s.pgm').save('s.png')"
