#!/bin/sh
# Run every suite for every variant; results go to out-final/<variant>/.
set -e
PY=${PY:-../venv/bin/python}
HERE=$(pwd)
variant_args() {
  case $1 in
    base)     echo "--sty sty-base" ;;
    qinglee)  echo "--sty sty-base --set preamble=\"\\\\input{$HERE/patches/qinglee.tex}\"" ;;
    reporter) echo "--sty sty-base --set preamble=\"\\\\input{$HERE/patches/reporter.tex}\"" ;;
    v3)       echo "--sty sty-v3" ;;
    v3grid)   echo "--sty sty-v3" ;;
  esac
}
for v in base qinglee reporter v3 v3grid; do
  g=""; [ $v = v3grid ] && g="grid=true,"
  eval "set -- $(variant_args $v)"
  o=out-final/$v
  $PY jzlab.py sweep "$@" --out $o --name half --set "options=\"${g}\"" 2>/dev/null
  $PY jzlab.py sweep "$@" --out $o --name twothirds --set 'ratio="2/3"' --set maxn=20 --set "options=\"${g}\"" 2>/dev/null
  $PY jzlab.py brackets "$@" --out $o --name brackets --set "options=\"${g}opening=（,closing=）\"" --set 'bracket_chars="（）"' 2>/dev/null
  $PY jzlab.py kinsoku "$@" --out $o --name kinsoku --set "options=\"${g}\"" 2>/dev/null
  $PY jzlab.py sweep "$@" --out $o --name wide --set cells=24 --set maxn=30 --set "options=\"${g}\"" 2>/dev/null
done
