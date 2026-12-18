#!/usr/bin/env bash
set -eu
here=$(cd "$(dirname "$0")" && pwd)
slot=$(realpath "$here/../../gds/A44_A.gds")
assembly=$(realpath "$1")
inputs=$(realpath "$2")
job=$3
out=$(realpath -m "$4")
mkdir "$out"
cd "$out"
export KLAYOUT_HOME=$PWD/home KLAYOUT_SALT_MINE=$PWD/salt
deck="$PDK_ROOT/gf180mcuD/libs.tech/klayout/tech/drc/gf180mcu.drc"
checks=all,-density
mode=deep
top=A44_A
file=$slot
case "$job" in
  drc) checks=all,-density,-dummy,-cup ;;
  full) ;;
  density) checks=density ;;
  flatdrc) file=$inputs/flat.gds ;;
  ringfull|emptyfull|ringcup|emptycup)
    top=A44_A_IN_PADRING
    if [[ $job == ring* ]]; then file=$assembly; else file=$inputs/empty.gds; fi
    if [[ $job == *cup ]]; then checks=cup; mode=flat; fi
    ;;
  *) exit 2 ;;
esac
klayout -b -r "$deck" -rd input="$file" -rd topcell="$top" -rd report="$PWD/slot.lyrdb" \
    -rd variant=gf180mcuD -rd run_mode="$mode" -rd workers=1 -rd threads=2 -rd decks="$checks"
