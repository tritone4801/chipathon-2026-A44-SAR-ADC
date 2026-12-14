# A44_A_DFT_BUFFER hierarchical LVS · December 14, 2026

[Issue #192](https://github.com/sscs-ose/sscs-chipathon-2026/issues/192#issuecomment-7690426709) reported missing `R3P_` source cells. The name in the submitted GDS and SPICE is `A44_R3_SAR_WEST`. The [project reference](A44_A_DFT_BUFFER.spice) now uses the GDS names in both subcircuit declarations and instance calls. Use [lvs_config.json](../../lvs_config.json) from the same revision.

The design is `A44_A`. The slot, component GDS files, pin contract and masks are unchanged from [f62b560](https://github.com/tritone4801/chipathon-2026-A44-SAR-ADC/commit/f62b560071ad1844e0c2377dd64348303c360e9f). Both slot files have SHA-256 `6da79a447c41cf2231ef758eda8a5cbfcb634e583695eb601a21baf437cd539c`.

## What changed

The physical importer reserved private names for colliding library cells. The original source kept the canonical library names. A flat LVS removed these cell boundaries and passed. A hierarchical run could expand a private layout cell while retaining the corresponding source cell elsewhere, leaving different comparison levels. For example, WEST calls `R3P_nand2_1` 48 times. These are the same 48 calls previously made to `gf180mcu_fd_sc_mcu7t5v0__nand2_1`.

- [The mapping](lvs_aliases.csv) covers 85 non-via `R3P_` masters. All 80 with electrical content have source definitions. The other five are empty 7t5v0 endcap, filler and tap views. The nine `R3P_VIA_*` masters describe interconnect. WEST has 1,733 direct non-via instances, including two `R3P_A44_R3_RAIL_RX` receivers. The checker compares per-master counts to the GDS.
- [The builder](build_lvs_source.py) preserves the formal order and device cards of each renamed library definition. It wraps each receiver's original limiter transistor, includes the two existing receiver tap placements, and aligns east filler and clock-driver references. It renames the VREF clamp's PAD and CORE formals to ASIG5V and to_gate in place. The integrated circuit still needs the standard 7t5v0 library once for unchanged cells. The renamed models retain the [GlobalFoundries Apache 2.0 license](LICENSE.GF180-2.0.txt).
- Magic imports `A44_PROGRAM` flat. This leaf contains drawn standard cells and their internal labels. Extracting those labels as external ports exposed 40 terminals for a nine-port circuit, leaving three extra nets. The selected import keeps the devices and removes that artificial boundary.
- Netgen expands the CORE routing boundary, where the physical parent completes internal routing and the source includes PROGRAM. It expands the seven library classes used by PROGRAM, the single unlabeled limiter MOS boundary and the listed empty filler views. WEST, EAST, the rail receiver, the input buffer, the equalizer and the slot remain separate named comparisons. The project adds no ignored cells, abstract cells or blanket `R3P_*` flatten rule.

## Observed results

Magic 8.3.693, Netgen 1.5.318, KLayout Python 0.30.6 and [Ciel GF180MCU-D 2fdf40d](https://github.com/fossi-foundation/ciel-releases/releases/tag/gf180mcu-2fdf40d5736413bb321c31418462aefc17b919b8) were used. Counts reflect the comparison boundary and Netgen's device reductions.

| Compared circuit | Ports | Nets per side | Devices per side | Result |
| --- | ---: | ---: | ---: | --- |
| WEST with named logic cells | 58 | 871 | 1,345 | Match |
| Hierarchical slot | 124 | 589 | 1,224 | Unique match |
| [Independent flat slot](results/lvs/result.json) | 124 | 11,043 | 18,333 | Unique match |

| Public checker revision and setup | Netgen | Wrapper exit | Evidence |
| --- | --- | --- | --- |
| [4957b99](https://github.com/d-m-bailey/extra_be_checks/tree/4957b9911777b6720ca1130e258e3d8fd9b24179) with matching Ciel Magic and Netgen files | Unique match | 0 | [Summary](results/hierarchy/ciel/result.json) · [All cells](results/hierarchy/ciel/comparison.json) · [Log](results/hierarchy/ciel/comparison.log.gz) |
| [63acfc2](https://github.com/d-m-bailey/extra_be_checks/tree/63acfc20de1b9d79c8b0fcf7c0763b2c4f342ca0) from `wafer.space-run1`, unmodified | Unique match | 5, warning | [Summary](results/hierarchy/wafer/result.json) · [All cells](results/hierarchy/wafer/comparison.json) · [Log](results/hierarchy/wafer/comparison.log.gz) |

Both hierarchical runs compare 79 named `R3P_` cells and expand the remaining active single-MOS limiter. No unmatched `R3P_` subcell messages, net, device, pin or property errors remain. Repeating each Netgen check without `-blackbox` gives the same comparison records. The stock wafer branch's [primitive filter](https://github.com/d-m-bailey/extra_be_checks/blob/63acfc20de1b9d79c8b0fcf7c0763b2c4f342ca0/tech/gf180mcuD/known_abstract_filter.awk) lists `ppolyf_u` and omits `ppolyf_s`. Its log flags `ppolyf_s` and two empty fill views already in the base abstract set. The wrapper warning is retained.

**Sensitivity checks.** With the extracted netlist fixed, doubling one `R3P_nand2_1` NFET width from 0.82 to 1.64 µm causes a width mismatch. Increasing one buffer `ppolyf_s` length from 7.365 to 12 µm causes a length mismatch against 7.37 µm extracted. Both profiles detect both changes. The flat [XC8 control](results/lvs/negative_control.json) rejects two capacitor dimensions. The verifier checks every comparison record, since Netgen can report a unique topology with property errors.

**Tool selection matters.** Running the legacy `4957b99` package with its bundled Magic technology and the current Ciel source library fails. It extracts thick-oxide `06v0` device names where this library uses `05v0`. The Ciel profile uses the matching PDK files in a fresh private checker copy. No primitive names or extracted device cards are edited. These are local replays. Organizer acceptance, full-chip sign-off and electrical performance after the physical edits remain open.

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
git -C "$out/tools" checkout --detach 63acfc20de1b9d79c8b0fcf7c0763b2c4f342ca0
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
