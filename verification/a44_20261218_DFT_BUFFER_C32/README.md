# Verification of A44_A_DFT_BUFFER_C32

The [submission stream](../../gds/A44_A.gds), [circuit](A44_A_DFT_BUFFER_C32.spice)
and [LVS settings](../../lvs_config.json) form one Block A revision.
The submission GDS has SHA-256 `1051adb7a197fd90ef643d7a04fd53361bf1b68ab5d9d07ebc11018f85bab06c`.
See the [status](STATUS.json), [release hashes](SHA256SUMS), [layout catalog](../../layout/README.md),
[hierarchy checks](HIERARCHY.md) and [electrical limitations](ELECTRICAL.md).

## What changed

The measured stream contains the I24 input buffer with VDD resistor wells,
the K10 comparator and the C32 top-plate routing. C32 places the VIA4
landings next to the K10 inputs and connects them on M5. It retains the
0.60 µm GLN1 shift that clears LN. The CDAC moves selected GN segments to
M1, trims the M5 plate coverage and preserves the MIM electrodes and both
grounded XC8 devices. The DFT R3 interface remains unchanged.

The C32 stream uses 34 layer/datatype pairs. The previous A6/W9 stream used 35.
Layer 5/0 was already absent from the measured C32 input.
Only the library master names and redundant definitions changed between the
measured C32 stream and this publication. [Native master comparison](results/native.json)
and [normalization](results/normalization.json) document that step. The earlier
A6/W9 stream differs physically. Its historical results belong to
[commit 1694365](https://github.com/tritone4801/chipathon-2026-A44-SAR-ADC/tree/169436559fe7e755a64b5d5c14a7b16f364ad6fe).

## Local results

| Check | Evidence and scope |
| --- | --- |
| Block A | [22 pads, 124 ordered formals and 162 Metal2 shapes](results/interface.json). The original [archive](organizer/A44.def.tgz), [info.yaml](../../info.yaml) and export document are unchanged. |
| KLayout | [No slot findings](results/drc/summary.json) in 722 and 763 category selections with density excluded. The separately flattened slot also has zero findings in the 763 category run. |
| Magic | [Full Euclidean DRC](results/lvs/magic.log.gz) returned 0. The [raw extraction](results/lvs/layout.spice.gz) contains 15 ppolyf_u devices. All their wells connect to VDD. The [inventory](results/lvs/devices.json) contains neither ppolyf_s nor nfet_06v0_nvt. |
| Netgen | [Flat](results/lvs/result.json) unique match on 124 pins and 11,041 nets. Both [hierarchical profiles](HIERARCHY.md) exit 0 with no net, element, pin or property discrepancies. |
| OpenDB | [Reopened database](results/exchange_readback.json) with 158 placements, 177 physical nets and 3,778 route boxes and vias. Reconstructing with the registered hard masters and fixed planes gives zero polygon XOR on every layer. |
| I/O assembly | [552 ring instances, 162 connected seams](results/ring/ring_readback.json) and [209 nets](results/ring/ring_network.json) with no splits or shorts. Checks cover 2,380 I/O terminal probes, 124 slot ports and 88 outer pads. |
| Conversion screen | [Nominal interconnect](ELECTRICAL.md) gave 236/236 on time, 33/156 incorrect targets and 325/336 hold passes. The separate high-R/high-C SS test missed the deadline. |

An initial reconstruction with the prior fixed planes exposed a 2.852 µm² M4 difference.
The exchange generator rebuilt the fixed geometry and DEF from C32. The LEF
pin abstract still matches the earlier bytes. The final reconstruction uses
the [new registration](../../layout/a44_20261218_DFT_BUFFER_C32/registration.json).

### Density and ring limits

The 722 category selection uses `all,-density,-dummy,-cup`. The 763 category
selection uses `all,-density` and includes dummy and CUP rules. Both cover antenna.
The isolated [density report](results/drc/density.lyrdb.gz) has **56 markers**.
DCF.1a contributes 50 local dummy-COMP locations. DCF.1b, PL.8, M1.4, M2.4,
M3.4 and M4.4 each contribute one global marker. M5 coverage is 30.0583%.
The earlier six-item density summary used a different deck. With the pinned Ciel
deck the [measured input](results/drc/source_density.lyrdb.gz) and published slot
produce byte-identical density reports. No fill was added.

The [assembled](results/drc/ringfull.lyrdb.gz) and [empty](results/drc/emptyfull.lyrdb.gz)
hierarchical ring reports have 928 and 522 CUP.3 records respectively.
The grouping depends on cell hierarchy. In absolute
coordinates the two [assembled](results/drc/ringcup.lyrdb.gz) and
[empty](results/drc/emptycup.lyrdb.gz) flat CUP reports have 7,656 markers each
and identical SHA-256. No additional flat CUP marker was observed.
The ring is a temporary assembly for connectivity and DRC. Its vendor devices
are outside the slot transistor-level LVS. The open density and CUP findings
have no assumed waiver. Full-chip sign-off, post-fill checks, performance
qualification and organizer acceptance remain open.

## Reproduce

Run the saved evidence check at the repository root using Python 3.10 or newer.
It uses the standard library and launches no EDA jobs.

```sh
python3 verification/a44_20261218_DFT_BUFFER_C32/verify_release.py
```

For physical replay use the [pinned Ciel release](https://github.com/fossi-foundation/ciel-releases/releases/tag/gf180mcu-2fdf40d5736413bb321c31418462aefc17b919b8)
with common, 7t5v0 and I/O libraries, and [this checker revision](https://github.com/d-m-bailey/extra_be_checks/tree/22e8ccf9368b89c30d5f017784e3ce9b478bf884).
Set `PDK_ROOT` to the parent of `gf180mcuD` and `LVS_ROOT` to the checker
checkout. The local runs used Linux, Python 3.12, PyYAML, Matplotlib,
KLayout Python 0.30.6, KLayout CLI 0.30.8, Magic 8.3.693, Netgen 1.5.318
and OpenROAD 26Q2-254-g61932e897. Use paths without spaces and a fresh output directory.

```sh
set -eu
r="$PWD/verification/a44_20261218_DFT_BUFFER_C32"
out=$(mktemp -d)
export PDK=gf180mcuD
pdk="$PDK_ROOT/$PDK"
python3 "$r/verify_interface.py"
python3 "$r/verify_native.py"
python3 "$r/export_views.py" --verify
python3 "$r/verify_hierarchy.py" "$out/wafer"
python3 "$r/verify_hierarchy.py" "$out/ciel" --ciel
python3 "$r/verify_slot.py" "$out/lvs" --check-xc8
bash "$r/replay_odb.sh" "$out/odb"
python3 "$r/verify_ring.py" "$pdk/libs.ref/gf180mcu_fd_io" "$out/ring"
assembly="$out/ring/A44_A_IN_PADRING.gds"
python3 "$r/drc_inputs.py" "$assembly" "$out/inputs"
for job in drc full flatdrc density ringfull emptyfull ringcup emptycup
do
    bash "$r/run_drc.sh" "$assembly" "$out/inputs" "$job" "$out/$job"
done
cmp "$out/ringcup/slot.lyrdb" "$out/emptycup/slot.lyrdb"
```

Inspect marker counts in each output database regardless of process exit.
The flat slot is checked for zero polygon difference before running the deep
deck on that single-cell stream. The CUP-only controls use the direct flat mode.

### Optional source regeneration

The archived pre-publication C32 pair is an external input for [normalize.py](normalize.py).
Its two hashes are pinned in the script. The published files, PDK and checker
are sufficient for the physical replays above. With the measured files available
as `$MEASURED/A44_A.gds` and `$MEASURED/A44_A.spice`, regenerate in a separate directory.

```sh
python3 "$r/normalize.py" "$MEASURED" "$pdk/libs.ref/gf180mcu_fd_sc_mcu7t5v0" "$out/normalized"
cmp "$out/normalized/A44_A.gds" gds/A44_A.gds
cmp "$out/normalized/A44_A_DFT_BUFFER_C32.spice" "$r/A44_A_DFT_BUFFER_C32.spice"
python3 "$r/export_views.py" --out "$out/catalog"
```
