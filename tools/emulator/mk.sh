#!/bin/sh
# usage: mk.sh name "type:label type:label ..."   (type index: num=1 flt=2 dat=3 yn=4 memo=5 text=0)
name=$1; shift
D=""; for i in 1 2 3 4 5 6 7; do D="$D;key 22 68;run 1"; done
S="key 22 78;run 3;$(python3 k.py $name);key 3;run 8;key 22 76;run 3;key 17$D"
for spec in $1; do k=${spec%%:*}; n=${spec##*:}; S="$S;key 22 65;run 2;$(python3 k.py $n);key 17"; i=0; while [ $i -lt $k ]; do S="$S;key 15"; i=$((i+1)); done; S="$S;key 3;run 2"; done
S="$S;key 3;run 5"
echo "$S"
