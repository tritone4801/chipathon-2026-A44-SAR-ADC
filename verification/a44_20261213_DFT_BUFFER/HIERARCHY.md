# A44_A_DFT_BUFFER hierarchical LVS · December 15, 2026

[The latest report on issue #192](https://github.com/sscs-ose/sscs-chipathon-2026/issues/192#issuecomment-7757743370) identifies conflicting standard-cell text inside the flattened `A44_PROGRAM` macro. Use the [slot GDS](../../gds/A44_A.gds), [project source](A44_A_DFT_BUFFER.spice) and [configuration](../../lvs_config.json) from the same revision. The top remains `A44_A`. Both slot filenames have SHA-256 `6d5390e008e0ee4fed77df1d3fb5a22894ba5869b58b013dd397a1a5bae5cc1d`.

## Why the prior check passed

The [previous stream](https://github.com/tritone4801/chipathon-2026-A44-SAR-ADC/commit/32d31dec811c52e46336a2f8dc37e15a413157de) placed 5,290 text objects directly in PROGRAM. Names such as `ZN`, `A1` and `D` occurred on different nets. The flat slot test discards inherited labels and assigns the 124 verified slot pins. The December 14 hierarchical configuration also flattened PROGRAM on import and expanded seven logic classes in Netgen. Neither run compared PROGRAM as an independent nine-port circuit.

A [similar integration report](https://github.com/sscs-ose/sscs-chipathon-2026/issues/156#issuecomment-6676734182) describes the same text conflict. We used the checker branch [recommended for another integration group](https://github.com/sscs-ose/sscs-chipathon-2026/issues/200#issuecomment-7674194573). The exact organizer invocation for A44 is unconfirmed.

The [controlled runs](program/controls.json) use the same SPICE and stock wafer checker. The last two rows also use the same project configuration. Only the slot GDS changes between them.

| Slot | Import and comparison settings | Extracted PROGRAM pins | Zero-ohm cards in PROGRAM | Top nets, layout / source | Netgen and runner |
| --- | --- | ---: | ---: | --- | --- |
| `32d31de` | Prior configuration | No separate cell | — | 589 / 589 | [Unique, warning 5](program/prior.log.gz) |
| `32d31de` | Remove only the PROGRAM import override | 40 | 22 | 559 / 563 | [Pin mismatch, exit 4](program/remove_import_exception.log.gz) |
| `32d31de` | Current configuration | 40 | 22 | 592 / 589 | [Pin mismatch, exit 4](program/same_settings_before.log.gz) |
| Restored | Current configuration | 9 | 0 | 532 / 532 | [Unique, warning 5](results/hierarchy/wafer/comparison.log.gz) |

The [old Magic log](program/before.ext.log.gz) contains 1,356 repeated port-short warnings in the PROGRAM extraction, with 21 distinct messages. For example, an internal A1 label overlaps the REF_ENABLE net. Multiple warnings can describe the same conflicting pair of labels. The [new extraction](program/after.ext.log.gz) reports none. The checks below also reject an injected fault.

## Restoring PROGRAM

The [builder](program/restore_program.py) uses the [original routed macro](program/A44_PROGRAM.routed.gds.gz). It checks shared master shapes and labels before reuse and preserves the two slot supply labels. The macro now contains 12 logic instances, 653 endcap, filler and tap instances, and 211 vias. All 5,290 labels have the same layer, string and transformed position when expanded. Only the nine interface labels are direct children of PROGRAM. [Polygon XOR](program/rebuild.json) is empty on all 35 layers for PROGRAM and for the slot. No device connection, pad assignment or SPICE card changed.

The project leaves `EXTRACT_FLATGLOB` empty and no longer forces expansion of the seven logic classes. The two checker profiles retain different numbers of empty fillers during extraction. Both match the same 12 active instances and compare all seven cell types. The enclosing CORE routing boundary, single limiter and previously selected empty physical views retain their existing rules. There are no project additions to `LVS_IGNORE` or `EXTRACT_ABSTRACT`.

## WEST source mapping retained from December 14

[Issue #192](https://github.com/sscs-ose/sscs-chipathon-2026/issues/192#issuecomment-7690426709) reported missing `R3P_` source cells. The name in the submitted GDS and SPICE is `A44_R3_SAR_WEST`. The [project reference](A44_A_DFT_BUFFER.spice) now uses the GDS names in both subcircuit declarations and instance calls. Use [lvs_config.json](../../lvs_config.json) from the same revision.

The physical importer reserved private names for colliding library cells. The original source kept the canonical library names. A flat LVS removed these cell boundaries and passed. A hierarchical run could expand a private layout cell while retaining the corresponding source cell elsewhere, leaving different comparison levels. For example, WEST calls `R3P_nand2_1` 48 times. These are the same 48 calls previously made to `gf180mcu_fd_sc_mcu7t5v0__nand2_1`.

- [The mapping](lvs_aliases.csv) covers 85 non-via `R3P_` masters. All 80 with electrical content have source definitions. The other five are empty 7t5v0 endcap, filler and tap views. The nine `R3P_VIA_*` masters describe interconnect. WEST has 1,733 direct non-via instances, including two `R3P_A44_R3_RAIL_RX` receivers. The checker compares per-master counts to the GDS.
- [The builder](build_lvs_source.py) preserves the formal order and device cards of each renamed library definition. It wraps each receiver's original limiter transistor, includes the two existing receiver tap placements, and aligns east filler and clock-driver references. It renames the VREF clamp's PAD and CORE formals to ASIG5V and to_gate in place. The integrated circuit still needs the standard 7t5v0 library once for unchanged cells. The renamed models retain the [GlobalFoundries Apache 2.0 license](LICENSE.GF180-2.0.txt).

## Observed results

Magic 8.3.693, Netgen 1.5.318, KLayout Python 0.30.6 and [Ciel GF180MCU-D 2fdf40d](https://github.com/fossi-foundation/ciel-releases/releases/tag/gf180mcu-2fdf40d5736413bb321c31418462aefc17b919b8) were used. Counts reflect the comparison boundary and Netgen's device reductions.

| Compared circuit | Ports | Nets per side | Devices per side | Result |
| --- | ---: | ---: | ---: | --- |
| WEST with named logic cells | 58 | 871 | 1,345 | Match |
| PROGRAM with named logic cells | 9 | 18 | 12 | Match |
| Hierarchical slot | 124 | 532 | 1,099 | Unique match |
| [Independent flat slot](results/lvs/result.json) | 124 | 11,043 | 18,333 | Unique match |

| Public checker revision and setup | Netgen | Wrapper exit | Evidence |
| --- | --- | --- | --- |
| [4957b99](https://github.com/d-m-bailey/extra_be_checks/tree/4957b9911777b6720ca1130e258e3d8fd9b24179) with matching Ciel Magic and Netgen files | Unique match | 0 | [Summary](results/hierarchy/ciel/result.json) · [All cells](results/hierarchy/ciel/comparison.json) · [Log](results/hierarchy/ciel/comparison.log.gz) |
| [088d07b](https://github.com/d-m-bailey/extra_be_checks/tree/088d07b5e374b9b1e7e5c5463b6a7c9c6be4cb2a) from `wafer.space-run1`, unmodified | Unique match | 5, warning | [Summary](results/hierarchy/wafer/result.json) · [All cells](results/hierarchy/wafer/comparison.json) · [Log](results/hierarchy/wafer/comparison.log.gz) |

Both hierarchical runs compare 79 named `R3P_` cells and expand the remaining active single-MOS limiter. No unmatched `R3P_` subcell messages, net, device, pin or property errors remain. Repeating each Netgen check without `-blackbox` gives the same comparison records. The stock wafer branch's [primitive filter](https://github.com/d-m-bailey/extra_be_checks/blob/088d07b5e374b9b1e7e5c5463b6a7c9c6be4cb2a/tech/gf180mcuD/known_abstract_filter.awk) lists `ppolyf_u` and omits `ppolyf_s`. Its log flags `ppolyf_s` and two empty fill views already in the base abstract set. The wrapper warning is retained.

**Sensitivity checks.** With the extracted netlist fixed, doubling one `R3P_nand2_1` NFET width from 0.82 to 1.64 µm causes a width mismatch. Increasing one buffer `ppolyf_s` length from 7.365 to 12 µm causes a length mismatch against 7.37 µm extracted. Changing the D input of `XstateA` from `da` to `db` produces a net mismatch in PROGRAM. Both profiles reject all three faults. The flat [XC8 control](results/lvs/negative_control.json) rejects two capacitor dimensions. The verifier checks every comparison record, since Netgen can report a unique topology with property errors.

**Tool selection matters.** In the December 14 investigation, running the legacy `4957b99` package with its bundled Magic technology and the current Ciel source library failed. It extracts thick-oxide `06v0` device names where this library uses `05v0`. The Ciel profile uses the matching PDK files in a fresh private checker copy. No primitive names or extracted device cards are edited. These are local replays. Organizer acceptance, full-chip sign-off and electrical performance after the physical edits remain open.

## Reproduce from the repository root

Use the tools and PDK above, PyYAML, Python 3.11+, and the normal CLI dependencies of `extra_be_checks`. Put Magic, Netgen and KLayout on `PATH`. Set `PDK_ROOT` to the directory containing `gf180mcuD`. Choose paths without spaces for the upstream shell scripts. The following runs the Ciel profile and the separate flat check.

```bash
set -euo pipefail
r=verification/a44_20261213_DFT_BUFFER
out=$(mktemp -d)
git clone https://github.com/d-m-bailey/extra_be_checks.git "$out/tools"
git -C "$out/tools" checkout --detach 4957b9911777b6720ca1130e258e3d8fd9b24179
LVS_ROOT="$out/tools" python3 "$r/verify_hierarchy.py" "$out/ciel"
python3 "$r/verify_slot.py" "$out/flat" --check-xc8
python3 "$r/verify_release.py"
```

To inspect the independent wafer branch result, use the same variables and a fresh output directory. The script propagates the upstream exit status. Inspect `wafer/evidence/result.json` and `wafer/run.log` when it returns 5.

```bash
git -C "$out/tools" checkout --detach 088d07b5e374b9b1e7e5c5463b6a7c9c6be4cb2a
LVS_ROOT="$out/tools" python3 "$r/verify_hierarchy.py" "$out/wafer" --profile wafer
```

To regenerate the source from a checkout with parent history, run the following in a separate shell with `r` and `out` set as above. The active source is already included.

```bash
base=f62b560071ad1844e0c2377dd64348303c360e9f
git show "$base:$r/A44_A_DFT_BUFFER.spice" > "$out/parent.spice"
python3 "$r/build_lvs_source.py" "$out/parent.spice" "$out/rebuilt"
cmp "$out/rebuilt/A44_A_DFT_BUFFER.spice" "$r/A44_A_DFT_BUFFER.spice"
cmp "$out/rebuilt/lvs_aliases.csv" "$r/lvs_aliases.csv"
```

## Investigate wafer status 5

[The paired replay](WAFER_LVS.md) shows why only `ppolyf_s` triggers the
warning. The stock result above remains the baseline. The supplementary
test uses a private checker copy and leaves the project configuration intact.

## Rebuild the hierarchy and check the mask comparison

Use a checkout with the previous commit available and KLayout Python 0.30.6. Run in a new directory under `out`. The builder checks the previous slot and routed macro hashes. It reads the new GDS back before comparing geometry and labels.

```bash
r=verification/a44_20261213_DFT_BUFFER
out=$(mktemp -d)
git show 32d31dec811c52e46336a2f8dc37e15a413157de:gds/A44_A.gds > "$out/previous.gds"
gzip -dc "$r/program/A44_PROGRAM.routed.gds.gz" > "$out/routed.gds"
python3 "$r/program/restore_program.py" "$out/previous.gds" "$out/routed.gds" "$out/A44_A.gds" > "$out/rebuild.json"
cmp "$out/A44_A.gds" gds/A44_A.gds
cmp "$out/rebuild.json" "$r/program/rebuild.json"
```
