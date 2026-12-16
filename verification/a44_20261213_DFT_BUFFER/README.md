# A44_A_DFT_BUFFER verification record

This record applies to the A6/W9 DFT R3 user block selected by
[info.yaml](../../info.yaml) and [lvs_config.json](../../lvs_config.json).
The GDS SHA-256 is `6d5390e008e0ee4fed77df1d3fb5a22894ba5869b58b013dd397a1a5bae5cc1d`.
[Provenance](results/provenance.json) records parent and input hashes.

The configured circuit is [A44_A_DFT_BUFFER.spice](A44_A_DFT_BUFFER.spice).
The [December 15 update](HIERARCHY.md) restores the PROGRAM standard cells
and removes the import exception that obscured their internal labels.
The December 14 [WEST mapping](lvs_aliases.csv) and source remain in use.
See the [controlled comparison](program/controls.json) for the prior failure,
new result and checker return codes.
The [fixed stream](../../gds/A44_A.gds) and [versioned stream](../../gds/A44_A_DFT_BUFFER.gds)
share this hash. Both use `A44_A` as the top. The suffix identifies files
and leaves the organizer's design name unchanged.

## Inputs and outcome

The [December Block A archive](https://github.com/sscs-ose/sscs-chipathon-2026/issues/192#issuecomment-7633916900)
contains the [original DEF](organizer/A44_A.def), interface, pad map and
pad-ring Verilog. The committed `info.yaml` matches the organizer's build
hash. The original DEF uses 200 units/µm. The [implementation DEF](../../layout/def/A44_A.def)
uses finer units and includes the placed masters and routing.

| Check | Observed result | Evidence |
| --- | --- | --- |
| Interface | 22 assigned pads, 124 ordered formals, 162 Metal2 shapes, 1110 × 1110 µm | [Interface check](verify_interface.py) |
| KLayout 0.30.8 | 0 items in each of the 722 and 763 category configurations | [Reports](results/drc/summary.json) |
| Magic 8.3.693 | `drc(full)` with Euclidean checking, 0 errors | [Import and DRC](results/lvs/magic.log) |
| Flat Netgen 1.5.318 | Unique match, 124 pins, 11,043 matched nets, 0 device, net or property differences | [Comparison](results/lvs/comparison.log) and [counts](results/lvs/result.json) |
| Hierarchical Netgen 1.5.318 | PROGRAM 9 ports and 18 nets, WEST 58 ports and 871 nets, slot 124 ports and 532 nets. All match uniquely. | [Ciel exit 0](results/hierarchy/ciel/result.json) and [wafer branch warning 5](results/hierarchy/wafer/result.json) |
| OpenROAD 26Q2-254-g61932e897 | Reopened database, zero mask XOR on 35 layers | [Reconstruction](results/exchange_readback.json) |
| Ring assembly | 552 I/O instances plus slot at (350, 1475) µm R0, 162 full-width seams | [Readback](results/ring/ring_readback.json) and [table](results/ring/seams.csv) |
| Ring interconnect | 2,380 I/O terminals, 124 slot pins, 88 outer pads, 209 expected nets with zero splits or shorts | [Net check](results/ring/ring_network.json) |

### Versioned views

The [catalog](../../layout/README.md) includes the input buffer, separate
SAR and DFT blocks, controls and analog components. The [view manifest](../../layout/images/a44_20261213_DFT_BUFFER/IMAGE_BINDING.json)
records source and image hashes. KLayout compares the exported hierarchies
including labels, properties and placements at zero coordinate tolerance.

The [OpenDB readback](results/exchange_readback.json) records the technology
LEF SHA-256. The nominal LEF from the organizer's Ciel revision changes
four ANTENNAGATEPLUSDIFF values from 2 to 15 relative to the earlier local
database. The replacement database reconstructs the same GDS masks.
The slot checks were repeated through the published configuration. The
ring, DRC and OpenDB checks use the new hierarchical slot GDS.

### Repair history and controls

The [reported NW.2b_LV pair](https://github.com/sscs-ose/sscs-chipathon-2026/issues/192#issuecomment-7576542909)
reproduced with identical coordinates on the main-branch GDS at `85ae288`
and the local A6/W9 input. An older deck missed both markers. The selected
Ciel deck reproduces them. Trimming two mirrored N-well edges by 0.40 µm
increased the gaps from 1.20 to 1.60 µm against a 1.40 µm minimum.
Only layer 21/0 changed in [that edit](results/eco/nwell.json).

Magic then identified [two MIMTM.8a edges](results/eco/magic_before_cap.txt).
Both grounded XC8 plates changed from 12.64 × 2.05 to 5.330 × 5.055 µm.
Each retains 32 Via4 cuts. The switched array units are unchanged.
The [nominal calculation](results/eco/grounded_cap.json) gives 58.566134
to 58.5663595 fF per device (+3.85 ppm). The geometry can affect leakage
and extracted parasitics. Restoring the previous source dimensions in a
[negative control](results/lvs/negative_control.json) gave two property
mismatches even though topology matched.

### Reading the DRC reports

The `native` and `nativeExtended` runs used the unmodified Linux Ciel deck.
The other local runs used a Windows path separator fix for the rule directory
and an assertion that all 41 Ruby rule files loaded. The rules are unchanged.
The archived report provides a 722-category control. The extended selection
also covers dummy and CUP checks. Both selections exclude density.
The independent flat slot check used a pre-flattened, [XOR-checked GDS](results/drc/flat_xor.json)
with the deep runner because the complete deck's direct flat mode failed in NAT.4.
The CUP-only deck supports flat mode directly.

In the 763-category deep context runs the only markers were CUP.3, with
928 hierarchical records for the assembly and 522 for the empty ring.
Hierarchical reports group markers under different cells. The two flat
CUP reports in absolute coordinates are byte-identical. Each has 7,656
items across 5,104 distinct marker records. The nearest marker bounding
box is 288 µm from the slot. No marker was added or removed.
This comparison does not establish a clean full ring or a waiver.

### Reading the LVS reports

The project SPICE contains the integrated digital and analog circuit.
The GF180 7t5v0 library is loaded once. No external RTL model is required.
The interface check compares the GDS text, pin shapes and metal coverage
with the official files. [Hierarchical replay](HIERARCHY.md) retains PROGRAM and WEST.
For the independent flat control, Magic flattens without inherited labels and assigns
one ordered port per verified signal at its DEF landing. Netgen reads the raw
Magic SPICE without device-card edits. The comparison checks all nine
sections, including device properties. Both sides have the same ten unused
receiver returns, `DOUT_IN[7:0]`, `DFT_SDO_IN` and `DFT_MON_IN`. Their
output drivers are used. Netgen reports placeholders for primitive device
classes. No project subcircuit is added to an ignore list.

[Wafer status 5](WAFER_LVS.md) describes the primitive classification,
the risk for a strict exit-code gate and a separate checker proposal.
The [paired tests](results/wafer_filter/result.json) retain the upstream
status and the eight failure cases for both runners.

The ring check traces metal and vias between vendor hard-macro terminals
against the organizer Verilog. The transistor-level comparison covers the
user block. Vendor I/O device internals, full-chip fill, density, post-fill
PEX, and performance after these edits remain unqualified. The 2 MS/s
figure is a design target. Earlier TT/SS results belong to the earlier GDS.

## Reproduction from the repository root

Run the saved-file check with Python 3.10 or newer. It verifies hashes,
reports and controls without starting layout tools.

```sh
python3 verification/a44_20261213_DFT_BUFFER/verify_release.py
```

For live replay use the [Ciel release pinned by the organizer](https://github.com/fossi-foundation/ciel-releases/releases/tag/gf180mcu-2fdf40d5736413bb321c31418462aefc17b919b8)
with common, `gf180mcu_fd_sc_mcu7t5v0` and `gf180mcu_fd_io` installed.
`PDK_ROOT` points to the directory containing `gf180mcuD`. Use the tool
versions above, Python 3.11 or later, the KLayout Python module, PyYAML and a Python-enabled
OpenROAD build. Keep Python assertions enabled. Use fresh output directories.

```bash
set -euo pipefail
r=verification/a44_20261213_DFT_BUFFER
out=$(mktemp -d)
pdk="$PDK_ROOT/gf180mcuD"
python3 "$r/verify_interface.py"
python3 "$r/verify_slot.py" "$out/lvs" --check-xc8
bash "$r/replay_odb.sh" "$out/odb"
python3 "$r/verify_ring.py" "$pdk/libs.ref/gf180mcu_fd_io" "$out/ring"
deck="$pdk/libs.tech/klayout/tech/drc/gf180mcu.drc"
for checks in all,-density,-dummy,-cup all,-density
do
  klayout -b -r "$deck" -rd input="$PWD/gds/A44_A.gds" -rd topcell=A44_A \
    -rd report="$out/$checks.lyrdb" -rd variant=gf180mcuD -rd run_mode=deep \
    -rd workers=1 -rd threads=2 -rd decks="$checks"
done
python3 - "$out" <<'PY'
import sys
from pathlib import Path
from xml.etree import ElementTree as ET
for name, count in [('all,-density,-dummy,-cup', 722), ('all,-density', 763)]:
    report = ET.parse(Path(sys.argv[1]) / (name + '.lyrdb'))
    assert report.findtext('top-cell') == 'A44_A'
    assert len(report.findall('categories/category')) == count
    assert not report.findall('items/item')
PY
```

To check the 14 exported hierarchies, install Matplotlib alongside the
KLayout Python module. The original export used klayout.db 0.30.6 and
Matplotlib 3.10.8. The second command writes a fresh copy for inspection.

```bash
python3 verification/a44_20261213_DFT_BUFFER/export_views.py --verify
python3 verification/a44_20261213_DFT_BUFFER/export_views.py --out "$(mktemp -d)/views"
```

The slot GDS is the submission file. The assembled GDS is produced only
in the replay directory. The saved comparison controls and the two original
flat CUP reports are available in [results/drc](results/drc).
