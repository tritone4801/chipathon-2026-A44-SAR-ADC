#!/usr/bin/env bash
set -euo pipefail
r=$(cd "$(dirname "$0")" && pwd)
repo=$(cd "$r/../.." && pwd)
out=$(realpath -m "${1:?new output directory required}")
mkdir "$out"
export SC=gf180mcu_fd_sc_mcu7t5v0
export CELLS="$PDK_ROOT/gf180mcuD/libs.ref/$SC"
export A44_EXCHANGE_INPUT="$out/exchange"
export A44_EXCHANGE_READBACK="$out/db"
mkdir "$A44_EXCHANGE_INPUT"
cp "$repo/layout/def/A44_A.def" "$repo/layout/lef/A44_A.lef" "$repo/layout/a44_20261218_DFT_BUFFER_C32/"{registered_macros.lef,registration.json,fixed_parent_planes.gds} "$A44_EXCHANGE_INPUT/"
A44_EXCHANGE_MODE=build openroad -exit -python "$r/exchange_odb.py"
A44_EXCHANGE_MODE=read openroad -exit -python "$r/exchange_odb.py"
python3 "$r/verify_odb.py" "$repo/gds/A44_A.gds" "$A44_EXCHANGE_INPUT" "$A44_EXCHANGE_READBACK" "$out/result.json"
