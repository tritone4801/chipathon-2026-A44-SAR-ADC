# Why A44 returns wafer LVS status 5

The unmodified [wafer.space-run1 checker at 088d07b](https://github.com/d-m-bailey/extra_be_checks/tree/088d07b5e374b9b1e7e5c5463b6a7c9c6be4cb2a) returns **5** for A44. Netgen matches the circuits uniquely. The proposed [GF180D filter change](gf180-ppolyf_s.patch) gives **0** in a separate checker copy. It changes no extraction or comparison setting. This repository keeps the stock result, GDS, SPICE and [project configuration](../../lvs_config.json) unchanged.

| Evidence | Stock | Private copy with proposed filter |
| --- | --- | --- |
| Raw extracted SPICE | Same SHA-256 | Same SHA-256 |
| [Netgen comparison records](results/hierarchy/wafer/comparison.json) | Unique match | Identical bytes |
| PROGRAM / WEST / top | 9 / 58 / 124 pins | Same |
| Kelvin resistors in A44_INPUT_BUFFER | 2 on each side | 2 on each side |
| [Runner status and fault results](results/wafer_filter/result.json) | [5, warning](results/hierarchy/wafer/comparison.log.gz) | [0, notice](results/wafer_filter/proposal.log.gz) |

## What triggers the warning

The [GF180 device table](https://gf180mcu-pdk.readthedocs.io/en/latest/physical_verification/design_manual/drm_15.html) identifies `ppolyf_s` as a three-terminal salicided P+ poly resistor. Magic extracts one inside `R82D05`, instantiated twice in `A44_INPUT_BUFFER`. The reference uses `XRkelvinP` and `XRkelvinN`. Width is 4 µm on each side. The 7.370 µm extracted length differs from 7.365 µm by about 0.068%, within the [Netgen setup's 1% length tolerance](https://github.com/d-m-bailey/extra_be_checks/blob/088d07b5e374b9b1e7e5c5463b6a7c9c6be4cb2a/tech/gf180mcuD/gf180mcuD_setup.tcl#L25-L68).

Netgen represents this primitive by a terminal list without an internal circuit. It reports pin matching and an empty device body. The [wafer report filter](https://github.com/d-m-bailey/extra_be_checks/blob/088d07b5e374b9b1e7e5c5463b6a7c9c6be4cb2a/tech/gf180mcuD/known_abstract_filter.awk#L1-L19) recognizes `ppolyf_u` but omits `ppolyf_s`. Both messages reach [the unclassified-cell check](https://github.com/d-m-bailey/extra_be_checks/blob/088d07b5e374b9b1e7e5c5463b6a7c9c6be4cb2a/run_full_lvs#L254-L287). The two reported fill sizes, `fill_32` and `fill_64`, are already covered by the [base abstract list](https://github.com/d-m-bailey/extra_be_checks/blob/088d07b5e374b9b1e7e5c5463b6a7c9c6be4cb2a/tech/gf180mcuD/lvs_config.base.json). They remain visible as notices after the change.

`ppolyf_s` is an extracted device type. It is absent from the GDS cell list used by [run_extract](https://github.com/d-m-bailey/extra_be_checks/blob/088d07b5e374b9b1e7e5c5463b6a7c9c6be4cb2a/run_extract). Adding its name to `EXTRACT_ABSTRACT` had no effect in an isolated test. Forcing or preventing its expansion and expanding its wrapper also left status 5. No project device is ignored or abstracted to clear the warning.

## Integration risk

A [Chipathon integration example for a different group](https://github.com/sscs-ose/sscs-chipathon-2026/issues/200#issuecomment-7674194573) uses this branch. [run_full_lvs](https://github.com/d-m-bailey/extra_be_checks/blob/088d07b5e374b9b1e7e5c5463b6a7c9c6be4cb2a/run_full_lvs#L301-L334) distinguishes mismatch (4), warning (5) and property failure (6). The aggregate [run_be_checks](https://github.com/d-m-bailey/extra_be_checks/blob/088d07b5e374b9b1e7e5c5463b6a7c9c6be4cb2a/run_be_checks#L191-L212) requires LVS status 0 to pass. A strict exit-code gate can therefore reject the stock run. The A44 organizer's exact gate and acceptance remain unconfirmed.

The aggregate check also needs a separate no-well technology file. At this revision the GF180D symlink points to a missing `gf180mcuD.nowell.572.tech`. A clean checkout returned SOFT 2 in both aggregate runs. The status 0 in the table applies only to `run_full_lvs` with the proposed filter. A maintainer would have to adopt the classification for it to affect an external run.

## Reproduce the comparison

Use the [pinned tools and environment](HIERARCHY.md#reproduce-from-the-repository-root), including Git, awk, Magic, KLayout Python and Netgen. Set `PDK_ROOT` to the directory containing the Ciel GF180MCU-D release. Run from the repository root with no spaces in the paths.

```bash
r=verification/a44_20261213_DFT_BUFFER
out=$(mktemp -d)
git clone --branch wafer.space-run1 https://github.com/d-m-bailey/extra_be_checks.git "$out/tools"
git -C "$out/tools" checkout --detach 088d07b5e374b9b1e7e5c5463b6a7c9c6be4cb2a
LVS_ROOT="$out/tools" python3 "$r/verify_wafer.py" "$out/pair"
```

[The script](verify_wafer.py) checks the pinned filter, patches only a new copy and runs both extractions. It compares the unedited raw SPICE, setup, selection lists, Netgen JSON and the report through the final result. The new rules recognize only two exact diagnostic lines. A similarly named cell remains visible. An asymmetric black box still follows the independent report check.

Each runner then reuses its own extraction for eight source faults. Length and width errors must produce 6. A wrong bulk, crossed sense wire, omitted resistor, different resistor type, unknown type and PROGRAM miswire must produce 4. [Fault records](results/wafer_filter/faults.json.gz) are stored once because each pair was byte-identical. The script validates the observed outcomes and records both raw exit codes. The regular `verify_hierarchy.py --profile wafer` command still returns the upstream status.
